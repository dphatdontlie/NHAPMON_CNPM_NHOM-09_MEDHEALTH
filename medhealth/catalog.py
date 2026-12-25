from datetime import datetime, timezone

from flask import Blueprint, jsonify

from .access import audit, require_role
from .auth import require_csrf
from .db import get_db, write_transaction
from .directory import DOCTOR_QUERY
from .errors import APIError
from .time_utils import normalize_search, utc_text
from .validation import body_fields, integer, invalid, text


catalog_bp = Blueprint('catalog', __name__, url_prefix='/api/v1/admin')


@catalog_bp.get('/doctors')
def managed_doctors():
    require_role('admin')
    rows = get_db().execute(DOCTOR_QUERY.replace('d.id,', 'd.id, d.is_active,', 1) + ' ORDER BY d.id')
    return jsonify(data={'items': [dict(row) for row in rows]})


@catalog_bp.post('/specialties', defaults={'specialty_id': None})
@catalog_bp.patch('/specialties/<int:specialty_id>')
def save_specialty(specialty_id):
    require_role('admin')
    require_csrf()
    name = text(body_fields('name').get('name'), 'name', 100)
    normalized = normalize_search(name)
    if not normalized:
        raise invalid('name', 'Nhập tên chuyên khoa hợp lệ.')
    creating = specialty_id is None
    if not creating:
        integer(specialty_id, 'specialty_id')
    with write_transaction() as connection:
        actor, _ = require_role('admin')
        if connection.execute(
            'SELECT 1 FROM specialties WHERE name_search = ? AND id <> coalesce(?, -1)', (normalized, specialty_id),
        ).fetchone():
            raise APIError(409, 'SPECIALTY_EXISTS', 'Chuyên khoa đã tồn tại.')
        if creating:
            specialty_id = connection.execute(
                'INSERT INTO specialties (name, name_search) VALUES (?, ?)', (name, normalized),
            ).lastrowid
        elif not connection.execute(
            'UPDATE specialties SET name = ?, name_search = ? WHERE id = ?', (name, normalized, specialty_id),
        ).rowcount:
            raise APIError(404, 'SPECIALTY_NOT_FOUND', 'Không tìm thấy chuyên khoa.')
        audit(connection, actor, 'specialty.saved', 'specialty', specialty_id)
    return jsonify(data={'id': specialty_id, 'name': name}), 201 if creating else 200


@catalog_bp.post('/doctors', defaults={'doctor_id': None})
@catalog_bp.patch('/doctors/<int:doctor_id>')
def save_doctor(doctor_id):
    require_role('admin')
    require_csrf()
    changes = body_fields('full_name', 'facility', 'bio', 'specialty_id', 'is_active')
    creating = doctor_id is None
    if not creating:
        integer(doctor_id, 'doctor_id')
    with write_transaction() as connection:
        actor, _ = require_role('admin')
        current = connection.execute('SELECT * FROM doctors WHERE id = ?', (doctor_id,)).fetchone()
        if current is None and not creating:
            raise APIError(404, 'DOCTOR_NOT_FOUND', 'Không tìm thấy bác sĩ.')
        values = dict(current) if current else {'bio': '', 'is_active': True}
        values.update(changes)
        name = text(values.get('full_name'), 'full_name', 100)
        facility = text(values.get('facility'), 'facility', 150)
        bio = text(values.get('bio'), 'bio', 2000, required=False)
        specialty = integer(values.get('specialty_id'), 'specialty_id')
        if 'is_active' in changes and type(changes['is_active']) is not bool:
            raise invalid('is_active', 'Chọn trạng thái hoạt động hợp lệ.')
        active = bool(values['is_active'])
        if not connection.execute('SELECT 1 FROM specialties WHERE id = ?', (specialty,)).fetchone():
            raise APIError(404, 'SPECIALTY_NOT_FOUND', 'Không tìm thấy chuyên khoa.')
        if current and not active and connection.execute(
            '''SELECT 1 FROM appointments a JOIN slots s ON s.id = a.slot_id
               WHERE s.doctor_id = ? AND s.end_at > ? AND a.status = 'confirmed' ''',
            (doctor_id, utc_text(datetime.now(timezone.utc))),
        ).fetchone():
            raise APIError(409, 'DOCTOR_HAS_BOOKINGS', 'Bác sĩ còn lịch khám sắp tới.')
        fields = (specialty, name, normalize_search(name), facility, bio, active)
        if creating:
            doctor_id = connection.execute(
                'INSERT INTO doctors (specialty_id, full_name, name_search, facility, bio, is_active) VALUES (?, ?, ?, ?, ?, ?)',
                fields,
            ).lastrowid
        else:
            connection.execute(
                'UPDATE doctors SET specialty_id = ?, full_name = ?, name_search = ?, facility = ?, bio = ?, is_active = ? WHERE id = ?',
                (*fields, doctor_id),
            )
        audit(connection, actor, 'doctor.saved', 'doctor', doctor_id)
    return jsonify(data={'id': doctor_id}), 201 if creating else 200
