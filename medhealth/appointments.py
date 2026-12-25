from datetime import datetime, timedelta, timezone
import hashlib
import json
import re
from uuid import uuid4

from flask import Blueprint, current_app, jsonify, request

from . import auth
from .access import audit, require_role
from .db import get_db, write_transaction
from .errors import APIError
from .reminders import appointment_changed
from .time_utils import utc_text
from .validation import body_fields, integer, text, version_conflict

appointments_bp = Blueprint('appointments', __name__, url_prefix='/api/v1/appointments')


APPOINTMENT_STATUS = "CASE WHEN a.workflow_status = 'rejected' THEN 'rejected' WHEN a.status = 'cancelled' THEN 'cancelled' ELSE coalesce(a.workflow_status, a.status) END"
STATUSES = ('pending', 'confirmed', 'checked_in', 'in_progress', 'completed', 'rejected', 'cancelled')

APPOINTMENT_SELECT = f'''
    SELECT a.id, a.code, d.id AS doctor_id, d.full_name AS doctor_name,
           sp.name AS specialty_name, d.facility, a.slot_id,
           s.start_at, s.end_at, {APPOINTMENT_STATUS} AS status, a.reason, a.created_at, a.cancelled_at,
           a.version, a.decision_reason
    FROM appointments AS a
    JOIN slots AS s ON s.id = a.slot_id
    JOIN doctors AS d ON d.id = s.doctor_id
    JOIN specialties AS sp ON sp.id = d.specialty_id
'''


def _appointment(connection, appointment_id, user_id):
    if appointment_id > 2**63 - 1:
        raise APIError(404, 'APPOINTMENT_NOT_FOUND', 'Không tìm thấy lịch hẹn.')
    row = connection.execute(
        APPOINTMENT_SELECT + ' WHERE a.id = ? AND a.user_id = ?',
        (appointment_id, user_id),
    ).fetchone()
    if row is None:
        raise APIError(404, 'APPOINTMENT_NOT_FOUND', 'Không tìm thấy lịch hẹn.')
    return dict(row)


def _has_started(start_at, now):
    try:
        value = datetime.fromisoformat(start_at)
        if value.tzinfo is None:
            raise ValueError('Timestamp without timezone')
    except (TypeError, ValueError) as error:
        raise APIError(500, 'DATABASE_ERROR', 'Thời gian khám chưa hợp lệ.') from error
    return value <= now


def _booking_input():
    body = request.get_json(silent=True)
    if not isinstance(body, dict):
        raise APIError(400, 'VALIDATION_ERROR', 'Yêu cầu phải là một JSON object.')
    fields = {}
    if set(body) - {'slot_id', 'reason'}:
        fields['body'] = 'Chỉ gửi slot_id và reason; tài khoản được xác định từ phiên đăng nhập.'
    slot_id = body.get('slot_id')
    if type(slot_id) is not int or not 1 <= slot_id <= 2**63 - 1:
        fields['slot_id'] = 'Vui lòng chọn một khung giờ hợp lệ.'
    reason = body.get('reason')
    if isinstance(reason, str):
        reason = reason.strip()
        try:
            reason.encode('utf-8')
        except UnicodeEncodeError:
            fields['reason'] = 'Nội dung chứa ký tự không hợp lệ.'
        if '\x00' in reason:
            fields['reason'] = 'Nội dung chứa ký tự không hợp lệ.'
    if not isinstance(reason, str) or not 1 <= len(reason) <= 500:
        fields['reason'] = 'Lý do khám cần từ 1 đến 500 ký tự.'
    key = request.headers.get('Idempotency-Key', '')
    if not re.fullmatch(r'[A-Za-z0-9._:-]{1,128}', key):
        fields['idempotency_key'] = 'Cần mã yêu cầu gồm 1–128 ký tự chữ, số, dấu chấm, gạch hoặc hai chấm.'
    if fields:
        raise APIError(400, 'VALIDATION_ERROR', 'Vui lòng kiểm tra thông tin đặt lịch.', fields)
    payload = json.dumps({'slot_id': slot_id, 'reason': reason}, sort_keys=True, ensure_ascii=False, separators=(',', ':'))
    return slot_id, reason, key, hashlib.sha256(payload.encode('utf-8')).hexdigest()


def _assert_available(connection, slot_id, user_id, now):
    slot = connection.execute('''
        SELECT s.*, d.is_active AS doctor_active FROM slots AS s
        JOIN doctors AS d ON d.id = s.doctor_id WHERE s.id = ?
    ''', (slot_id,)).fetchone()
    if slot is None:
        raise APIError(404, 'SLOT_NOT_FOUND', 'Không tìm thấy khung giờ.')
    if not slot['is_active'] or not slot['doctor_active'] or _has_started(slot['start_at'], now):
        raise APIError(409, 'SLOT_UNAVAILABLE', 'Khung giờ không còn nhận đặt khám.')
    duplicate = connection.execute(
        "SELECT id FROM appointments WHERE user_id = ? AND slot_id = ? AND status = 'confirmed'",
        (user_id, slot_id),
    ).fetchone()
    if duplicate is not None:
        raise APIError(409, 'ALREADY_BOOKED', 'Bạn đã có lịch ở khung giờ này. Hãy xem Lịch của tôi.')
    occupied = connection.execute(
        "SELECT count(*) FROM appointments WHERE slot_id = ? AND status = 'confirmed'", (slot_id,),
    ).fetchone()[0]
    if occupied >= slot['capacity']:
        raise APIError(409, 'SLOT_FULL', 'Khung giờ vừa hết chỗ. Vui lòng chọn khung khác.')



@appointments_bp.post('')
def create_appointment():
    user_id, _ = require_role('patient')
    auth.require_csrf()
    slot_id, reason, key, payload_hash = _booking_input()
    with write_transaction() as connection:
        user_id, _ = require_role('patient')
        auth.require_csrf()
        previous = connection.execute(
            'SELECT payload_hash, appointment_id FROM booking_requests WHERE user_id = ? AND request_key = ?',
            (user_id, key),
        ).fetchone()
        if previous is not None:
            if previous['payload_hash'] != payload_hash:
                raise APIError(409, 'IDEMPOTENCY_CONFLICT', 'Mã yêu cầu đã được dùng cho thông tin khác.')
            return jsonify(data={'appointment': _appointment(connection, previous['appointment_id'], user_id)}), 200

        now = datetime.now(timezone.utc)
        _assert_available(connection, slot_id, user_id, now)

        created_at = utc_text(now)
        cursor = connection.execute('''
            INSERT INTO appointments(code, user_id, slot_id, status, reason, created_at, workflow_status)
            VALUES (?, ?, ?, 'confirmed', ?, ?, 'pending')
        ''', ('MH-' + uuid4().hex.upper(), user_id, slot_id, reason, created_at))
        appointment_id = cursor.lastrowid
        connection.execute('''
            INSERT INTO booking_requests(user_id, request_key, payload_hash, appointment_id, created_at)
            VALUES (?, ?, ?, ?, ?)
        ''', (user_id, key, payload_hash, appointment_id, created_at))
        appointment_changed(connection, appointment_id, 'created')
        result = _appointment(connection, appointment_id, user_id)
    return jsonify(data={'appointment': result}), 201


def _positive_query(name, default, maximum):
    value = request.args.get(name, str(default))
    if not re.fullmatch(r'[0-9]{1,10}', value) or not 1 <= int(value) <= maximum:
        raise APIError(400, 'VALIDATION_ERROR', 'Bộ lọc hoặc phân trang không hợp lệ.',
                       {name: f'Cần số nguyên từ 1 đến {maximum}.'})
    return int(value)


@appointments_bp.get('/mine')
def my_appointments():
    user_id, _ = require_role('patient')
    page = _positive_query('page', 1, 2**31 - 1)
    page_size = _positive_query('page_size', 10, 50)
    status = request.args.get('status')
    if status is not None and status not in STATUSES:
        raise APIError(400, 'VALIDATION_ERROR', 'Trạng thái không hợp lệ.', {'status': 'Chọn một trạng thái lịch hẹn hợp lệ.'})
    clause = ' WHERE a.user_id = ?'
    params = [user_id]
    if status is not None:
        clause += f' AND ({APPOINTMENT_STATUS}) = ?'
        params.append(status)
    connection = get_db()
    # One read transaction keeps count and page consistent during concurrent writes.
    connection.execute('BEGIN')
    try:
        total = connection.execute('SELECT count(*) FROM appointments AS a' + clause, params).fetchone()[0]
        rows = connection.execute(
            APPOINTMENT_SELECT + clause + ' ORDER BY a.created_at DESC, a.id DESC LIMIT ? OFFSET ?',
            [*params, page_size, (page - 1) * page_size],
        ).fetchall()
        connection.commit()
    except BaseException:
        connection.rollback()
        raise
    return jsonify(data={'items': [dict(row) for row in rows], 'total': total, 'page': page, 'page_size': page_size})


@appointments_bp.post('/<int:appointment_id>/cancel')
def cancel_appointment(appointment_id):
    user_id, _ = require_role('patient')
    auth.require_csrf()
    body = body_fields('reason', 'version') if request.data else {}
    reason = text(body.get('reason', ''), 'reason', 500, required=False)
    if 'version' in body:
        integer(body['version'], 'version')
    if appointment_id > 2**63 - 1:
        raise APIError(404, 'APPOINTMENT_NOT_FOUND', 'Không tìm thấy lịch hẹn.')
    with write_transaction() as connection:
        user_id, _ = require_role('patient')
        result = _appointment(connection, appointment_id, user_id)
        if result['status'] == 'cancelled':
            return jsonify(data={'appointment': result})
        if result['status'] not in ('pending', 'confirmed'):
            raise APIError(409, 'STATUS_CONFLICT', 'Không thể hủy lịch ở trạng thái hiện tại.')
        if 'version' in body and result['version'] != body['version']:
            raise version_conflict()
        now = datetime.now(timezone.utc)
        if _past_change_deadline(result['start_at'], now):
            raise APIError(409, 'CANCEL_TOO_LATE', 'Đã hết hạn hủy lịch này.')
        connection.execute("UPDATE appointments SET status = 'cancelled', workflow_status = NULL, version = version + 1, cancelled_at = ? WHERE id = ? AND user_id = ?",
                           (utc_text(now), appointment_id, user_id))
        _record_change(connection, appointment_id, 'cancelled', result['slot_id'], None, reason, now)
        audit(connection, user_id, 'appointment.cancelled', 'appointment', appointment_id)
        appointment_changed(connection, appointment_id, 'cancelled')
        result = _appointment(connection, appointment_id, user_id)
    return jsonify(data={'appointment': result})


def _past_change_deadline(start_at, now):
    lead = timedelta(minutes=current_app.config['PATIENT_CHANGE_CUTOFF_MINUTES'])
    return _has_started(start_at, now + lead)


def _record_change(connection, appointment_id, action, old_slot, new_slot, reason, now):
    return connection.execute(
        '''INSERT INTO appointment_changes (appointment_id, action, old_slot_id, new_slot_id, reason, created_at)
           VALUES (?, ?, ?, ?, ?, ?)''',
        (appointment_id, action, old_slot, new_slot, reason, utc_text(now)),
    )


@appointments_bp.get('/<int:appointment_id>')
def appointment_detail(appointment_id):
    user_id, _ = require_role('patient')
    connection = get_db()
    appointment = _appointment(connection, appointment_id, user_id)
    history = connection.execute(
        '''SELECT action, old_slot_id, new_slot_id, reason, created_at FROM appointment_changes
           WHERE appointment_id = ? ORDER BY id DESC LIMIT 50''',
        (appointment_id,),
    )
    return jsonify(data={'appointment': appointment, 'changes': [dict(row) for row in history]})


@appointments_bp.post('/<int:appointment_id>/reschedule')
def reschedule(appointment_id):
    user_id, _ = require_role('patient')
    auth.require_csrf()
    body = body_fields('slot_id', 'version', 'reason')
    reason = text(body.get('reason', ''), 'reason', 500, required=False)
    slot_id = integer(body.get('slot_id'), 'slot_id')
    version = integer(body.get('version'), 'version')
    key = request.headers.get('Idempotency-Key', '')
    if not re.fullmatch(r'[A-Za-z0-9._:-]{1,128}', key):
        raise APIError(400, 'VALIDATION_ERROR', 'Cần mã yêu cầu đổi lịch hợp lệ.')
    with write_transaction() as connection:
        user_id, _ = require_role('patient')
        current = _appointment(connection, appointment_id, user_id)
        previous = connection.execute(
            'SELECT appointment_id, slot_id, version FROM reschedule_requests WHERE user_id = ? AND request_key = ?',
            (user_id, key),
        ).fetchone()
        if previous is not None:
            recorded = connection.execute(
                '''SELECT reason FROM appointment_changes WHERE appointment_id = ? AND action = 'rescheduled'
                   AND id = (SELECT history_id FROM reschedule_requests WHERE user_id = ? AND request_key = ?)''',
                (appointment_id, user_id, key),
            ).fetchone()
            if tuple(previous) != (appointment_id, slot_id, version) or (recorded and recorded['reason'] != reason):
                raise APIError(409, 'IDEMPOTENCY_CONFLICT', 'Mã yêu cầu đã dùng cho thông tin khác.')
            return jsonify(data={'appointment': current})
        if current['version'] != version:
            raise version_conflict()
        now = datetime.now(timezone.utc)
        if current['status'] not in ('pending', 'confirmed') or _past_change_deadline(current['start_at'], now):
            raise APIError(409, 'RESCHEDULE_NOT_ALLOWED', 'Lịch hiện tại không còn được phép đổi.')
        if current['slot_id'] == slot_id:
            raise APIError(409, 'SAME_SLOT', 'Chọn khung giờ khác với lịch hiện tại.')
        _assert_available(connection, slot_id, user_id, now)
        connection.execute(
            "UPDATE appointments SET slot_id = ?, workflow_status = 'pending', version = version + 1 WHERE id = ?",
            (slot_id, appointment_id),
        )
        change = _record_change(connection, appointment_id, 'rescheduled', current['slot_id'], slot_id, reason, now)
        connection.execute('INSERT INTO reschedule_requests VALUES (?, ?, ?, ?, ?, ?)',
                           (user_id, key, appointment_id, slot_id, version, change.lastrowid))
        appointment_changed(connection, appointment_id, 'rescheduled')
        audit(connection, user_id, 'appointment.rescheduled', 'appointment', appointment_id)
        result = _appointment(connection, appointment_id, user_id)
    return jsonify(data={'appointment': result})
