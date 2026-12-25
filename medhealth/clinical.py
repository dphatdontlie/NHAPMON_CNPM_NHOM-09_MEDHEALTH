from datetime import date, datetime, time, timedelta, timezone

from flask import Blueprint, jsonify, request

from .access import audit, require_role
from .appointments import APPOINTMENT_SELECT, APPOINTMENT_STATUS, STATUSES, _has_started, _positive_query
from .auth import require_csrf
from .commands import DEMO_TZ
from .db import get_db, write_transaction
from .errors import APIError
from .reminders import appointment_changed
from .time_utils import utc_text
from .validation import body_fields, integer, invalid, text, version_conflict


clinical_bp = Blueprint('clinical', __name__, url_prefix='/api/v1')


def day_bounds(value):
    try:
        if len(value) != 10:
            raise ValueError
        start = datetime.combine(date.fromisoformat(value), time.min, DEMO_TZ)
        return utc_text(start), utc_text(start + timedelta(days=1))
    except (ValueError, OverflowError):
        raise invalid('date', 'Nhập ngày theo định dạng YYYY-MM-DD.') from None


def staff_appointments(doctor_id=None):
    where = []
    params = []
    day = request.args.get('date')
    if day is not None:
        where.append('s.start_at >= ? AND s.start_at < ?')
        params.extend(day_bounds(day))
    if doctor_id is not None:
        where.append('d.id = ?')
        params.append(doctor_id)
    status = request.args.get('status')
    if status is not None:
        if status not in STATUSES:
            raise invalid('status', 'Chọn trạng thái lịch hẹn hợp lệ.')
        where.append(f'({APPOINTMENT_STATUS}) = ?')
        params.append(status)
    page = _positive_query('page', 1, 2**31 - 1)
    size = _positive_query('page_size', 20, 50)
    query = APPOINTMENT_SELECT.replace('a.id,', 'a.id, u.full_name AS patient_name,', 1)
    query += ' JOIN users u ON u.id = a.user_id'
    if where:
        query += ' WHERE ' + ' AND '.join(where)
    rows = get_db().execute(query + ' ORDER BY s.start_at DESC, a.id DESC LIMIT ? OFFSET ?',
                            (*params, size + 1, (page - 1) * size)).fetchall()
    return jsonify(data={'items': [dict(row) for row in rows[:size]], 'page': page,
                         'page_size': size, 'has_more': len(rows) > size})


def staff_appointment(connection, appointment_id, doctor_id=None):
    where = ' WHERE a.id = ?'
    params = [appointment_id]
    if doctor_id is not None:
        where += ' AND d.id = ?'
        params.append(doctor_id)
    row = None
    if 0 < appointment_id <= 2**63 - 1:
        row = connection.execute(APPOINTMENT_SELECT + where, params).fetchone()
    if not row:
        raise APIError(404, 'APPOINTMENT_NOT_FOUND', 'Không tìm thấy lịch hẹn trong phạm vi được giao.')
    return dict(row)


def transition(appointment_id, action, role, source, target):
    actor_id, doctor_id = require_role(role)
    require_csrf()
    body = body_fields('version', 'reason')
    version = integer(body.get('version'), 'version')
    explanation = text(body.get('reason', ''), 'reason', 500) if action == 'reject' else None
    now = datetime.now(timezone.utc)
    with write_transaction() as connection:
        # Check again after acquiring the write lock in case access changed meanwhile.
        actor_id, doctor_id = require_role(role)
        current = staff_appointment(connection, appointment_id, doctor_id)
        if version != current['version']:
            raise version_conflict()
        if current['status'] != source:
            raise APIError(409, 'STATUS_CONFLICT', 'Không thể chuyển trạng thái của lịch này.')
        if action == 'start' and not _has_started(current['start_at'], now):
            raise APIError(409, 'VISIT_TOO_EARLY', 'Chưa đến thời gian khám.')
        cancelled_at = utc_text(now) if target == 'rejected' else None
        stored_status = 'cancelled' if cancelled_at else 'confirmed'
        connection.execute(
            '''UPDATE appointments SET workflow_status = ?, status = ?, cancelled_at = ?,
               decision_reason = ?, version = version + 1 WHERE id = ?''',
            (target, stored_status, cancelled_at, explanation, appointment_id),
        )
        appointment_changed(connection, appointment_id, target)
        audit(connection, actor_id, 'appointment.' + target, 'appointment', appointment_id)
        result = staff_appointment(connection, appointment_id, doctor_id)
    return jsonify(data={'appointment': result})


@clinical_bp.get('/reception/appointments')
def reception_queue():
    require_role('reception')
    doctor_id = request.args.get('doctor_id')
    selected = _positive_query('doctor_id', 1, 2**31 - 1) if doctor_id is not None else None
    return staff_appointments(selected)


@clinical_bp.post('/appointments/<int:appointment_id>/confirm')
def confirm(appointment_id):
    return transition(appointment_id, 'confirm', 'reception', 'pending', 'confirmed')


@clinical_bp.post('/appointments/<int:appointment_id>/reject')
def reject(appointment_id):
    return transition(appointment_id, 'reject', 'reception', 'pending', 'rejected')


@clinical_bp.post('/appointments/<int:appointment_id>/check-in')
def check_in(appointment_id):
    return transition(appointment_id, 'check-in', 'reception', 'confirmed', 'checked_in')


@clinical_bp.get('/doctor/appointments')
def doctor_queue():
    _, doctor_id = require_role('doctor')
    return staff_appointments(doctor_id)


@clinical_bp.post('/appointments/<int:appointment_id>/start')
def start(appointment_id):
    return transition(appointment_id, 'start', 'doctor', 'checked_in', 'in_progress')


@clinical_bp.post('/appointments/<int:appointment_id>/complete')
def complete(appointment_id):
    return transition(appointment_id, 'complete', 'doctor', 'in_progress', 'completed')
