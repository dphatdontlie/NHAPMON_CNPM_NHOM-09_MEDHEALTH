from datetime import datetime, timezone

from flask import Blueprint, jsonify

from .access import audit, require_role
from .auth import require_csrf
from .db import get_db, write_transaction
from .errors import APIError
from .time_utils import utc_text
from .validation import body_fields, integer, timestamp, invalid, version_conflict


schedule_bp = Blueprint('schedule', __name__, url_prefix='/api/v1')


@schedule_bp.get('/schedule/slots')
def managed_slots():
    require_role('reception', 'admin')
    rows = get_db().execute(
        '''SELECT s.id, s.doctor_id, s.start_at, s.end_at, s.capacity, s.is_active, s.version, d.full_name
           FROM slots s JOIN doctors d ON d.id = s.doctor_id
           WHERE s.end_at > ? ORDER BY s.start_at LIMIT 100''',
        (utc_text(datetime.now(timezone.utc)),),
    )
    return jsonify(data={'items': [dict(row) for row in rows]})


@schedule_bp.post('/schedule/slots', defaults={'slot_id': None})
@schedule_bp.patch('/schedule/slots/<int:slot_id>')
def save_slot(slot_id):
    require_role('reception', 'admin')
    require_csrf()
    data = body_fields('doctor_id', 'start_at', 'end_at', 'capacity', 'is_active', 'version')
    if slot_id is not None:
        integer(slot_id, 'slot_id')
    with write_transaction() as connection:
        actor, _ = require_role('reception', 'admin')
        current = None
        if slot_id is not None:
            current = connection.execute('SELECT * FROM slots WHERE id = ?', (slot_id,)).fetchone()
            if current is None:
                raise APIError(404, 'SLOT_NOT_FOUND', 'Không tìm thấy khung giờ.')
            if integer(data.get('version'), 'version') != current['version']:
                raise version_conflict()
        values = dict(current) if current else {'is_active': True}
        values.update(data)
        doctor_id = integer(values.get('doctor_id'), 'doctor_id')
        start = timestamp(values.get('start_at'), 'start_at')
        end = timestamp(values.get('end_at'), 'end_at')
        capacity = integer(values.get('capacity'), 'capacity', 100)
        if start <= datetime.now(timezone.utc) or end <= start:
            raise invalid('start_at', 'Khung giờ phải ở tương lai và kết thúc sau khi bắt đầu.')
        start_at, end_at = utc_text(start), utc_text(end)
        if 'is_active' in data and type(data['is_active']) is not bool:
            raise invalid('is_active', 'Chọn trạng thái mở hoặc đóng.')
        active = bool(values['is_active'])
        if not connection.execute('SELECT 1 FROM doctors WHERE id = ? AND is_active = 1', (doctor_id,)).fetchone():
            raise APIError(404, 'DOCTOR_NOT_FOUND', 'Không tìm thấy bác sĩ đang hoạt động.')
        if current:
            occupied = connection.execute(
                "SELECT count(*) FROM appointments WHERE slot_id = ? AND status = 'confirmed'", (slot_id,),
            ).fetchone()[0]
            changed_time = (doctor_id, start_at, end_at) != (current['doctor_id'], current['start_at'], current['end_at'])
            if occupied and (not active or changed_time or capacity < occupied):
                raise APIError(409, 'SLOT_HAS_BOOKINGS', 'Ca đang có lịch. Hãy xử lý các lịch đó trước.')
        existing = connection.execute(
            '''SELECT 1 FROM slots WHERE doctor_id = ? AND id <> coalesce(?, -1)
               AND (start_at = ? OR (? AND is_active = 1 AND start_at < ? AND end_at > ?))''',
            (doctor_id, slot_id, start_at, active, end_at, start_at),
        ).fetchone()
        if existing:
            raise APIError(409, 'SLOT_OVERLAP', 'Khung giờ trùng hoặc giao với một ca khác của bác sĩ.')
        columns = (doctor_id, start_at, end_at, capacity, active)
        if current is None:
            slot_id = connection.execute(
                'INSERT INTO slots (doctor_id, start_at, end_at, capacity, is_active) VALUES (?, ?, ?, ?, ?)', columns,
            ).lastrowid
        else:
            connection.execute(
                '''UPDATE slots SET doctor_id = ?, start_at = ?, end_at = ?, capacity = ?, is_active = ?,
                   version = version + 1 WHERE id = ?''', (*columns, slot_id),
            )
        audit(connection, actor, 'slot.saved', 'slot', slot_id)
        saved = connection.execute('SELECT * FROM slots WHERE id = ?', (slot_id,)).fetchone()
    return jsonify(data={'slot': dict(saved)}), 201 if current is None else 200
