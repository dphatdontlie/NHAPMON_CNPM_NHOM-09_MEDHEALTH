from datetime import datetime, timezone

from flask import Blueprint, jsonify, request

from .access import audit, require_role, role_for
from .auth import require_csrf, require_user
from .clinical import staff_appointment
from .db import get_db, write_transaction
from .errors import APIError
from .time_utils import utc_text
from .validation import body_fields, integer, text, timestamp, version_conflict


records_bp = Blueprint('records', __name__, url_prefix='/api/v1')
CLINICAL_FIELDS = ('symptoms', 'findings', 'assessment', 'plan')


def encounter_missing():
    return APIError(404, 'ENCOUNTER_NOT_FOUND', 'Không tìm thấy bệnh án trong phạm vi được phép.')


@records_bp.route('/appointments/<int:appointment_id>/encounter', methods=['GET', 'PUT'])
def appointment_encounter(appointment_id):
    require_role('doctor')
    if request.method == 'PUT':
        require_csrf()
        fields = body_fields(*CLINICAL_FIELDS, 'follow_up_at', 'version')
        content = [text(fields.get(field, ''), field, 1500, required=field == 'assessment')
                   for field in CLINICAL_FIELDS]
        follow_up = fields.get('follow_up_at')
        follow_up = utc_text(timestamp(follow_up, 'follow_up_at')) if follow_up else None
        version = integer(fields['version'], 'version') if 'version' in fields else None

    with write_transaction() as connection:
        actor, doctor_id = require_role('doctor')
        appointment = staff_appointment(connection, appointment_id, doctor_id)
        current = connection.execute('SELECT * FROM encounters WHERE appointment_id = ?', (appointment_id,)).fetchone()
        if request.method == 'GET':
            if current is None:
                raise encounter_missing()
            audit(connection, actor, 'encounter.read', 'encounter', current['id'])
            return jsonify(data={'encounter': dict(current)})
        if appointment['status'] not in ('in_progress', 'completed'):
            raise APIError(409, 'VISIT_NOT_STARTED', 'Chỉ ghi bệnh án cho lượt khám đã bắt đầu.')
        if current and current['published_at'] is not None:
            raise APIError(409, 'ENCOUNTER_PUBLISHED', 'Bệnh án đã công bố.')
        if (current['version'] if current else None) != version:
            raise version_conflict()

        now = utc_text(datetime.now(timezone.utc))
        if current:
            record_id = current['id']
            connection.execute(
                '''UPDATE encounters SET symptoms = ?, findings = ?, assessment = ?, plan = ?, follow_up_at = ?,
                   updated_at = ?, version = version + 1 WHERE id = ?''',
                (*content, follow_up, now, record_id),
            )
        else:
            record_id = connection.execute(
                '''INSERT INTO encounters (appointment_id, symptoms, findings, assessment, plan, follow_up_at, updated_at, version)
                   VALUES (?, ?, ?, ?, ?, ?, ?, 1)''',
                (appointment_id, *content, follow_up, now),
            ).lastrowid
        audit(connection, actor, 'encounter.saved', 'encounter', record_id)
        record = connection.execute('SELECT * FROM encounters WHERE id = ?', (record_id,)).fetchone()
    return jsonify(data={'encounter': dict(record)}), 200 if current else 201


@records_bp.post('/encounters/<int:record_id>/publish')
def publish(record_id):
    require_role('doctor')
    require_csrf()
    version = integer(body_fields('version').get('version'), 'version')
    with write_transaction() as connection:
        actor, doctor_id = require_role('doctor')
        row = None
        if record_id <= 2**63 - 1:
            row = connection.execute('SELECT * FROM encounters WHERE id = ?', (record_id,)).fetchone()
        if not row:
            raise encounter_missing()
        appointment = staff_appointment(connection, row['appointment_id'], doctor_id)
        if row['published_at']:
            return jsonify(data={'encounter': dict(row)})
        if row['version'] != version:
            raise version_conflict()
        if appointment['status'] != 'completed':
            raise APIError(409, 'VISIT_NOT_COMPLETED', 'Hoàn tất lượt khám trước khi công bố bệnh án.')
        now = utc_text(datetime.now(timezone.utc))
        connection.execute(
            'UPDATE encounters SET published_at = ?, updated_at = ?, version = version + 1 WHERE id = ?',
            (now, now, record_id),
        )
        audit(connection, actor, 'encounter.published', 'encounter', record_id)
        row = connection.execute('SELECT * FROM encounters WHERE id = ?', (record_id,)).fetchone()
    return jsonify(data={'encounter': dict(row)})
