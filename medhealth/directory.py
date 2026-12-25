from datetime import date, datetime, time, timedelta, timezone
import re

from flask import Blueprint, jsonify, request

from .commands import DEMO_TZ
from .db import get_db
from .errors import APIError
from .time_utils import normalize_search, utc_text


directory_bp = Blueprint('directory', __name__, url_prefix='/api/v1')
DOCTOR_QUERY = (
    'SELECT d.id, d.full_name, d.specialty_id, s.name AS specialty_name, d.facility, d.bio '
    'FROM doctors d JOIN specialties s ON s.id = d.specialty_id'
)


def _invalid(field, message):
    return APIError(400, 'VALIDATION_ERROR', 'Kiểm tra tham số tìm kiếm.', {field: message})


def _positive_integer(field, default=None, maximum=2**63 - 1):
    value = request.args.get(field)
    if value is None:
        return default
    if not re.fullmatch(r'[0-9]{1,19}', value) or not 1 <= int(value) <= maximum:
        raise _invalid(field, f'Nhập số nguyên từ 1 đến {maximum}.')
    return int(value)


def _doctor(doctor_id):
    doctor = None
    if doctor_id <= 2**63 - 1:
        doctor = get_db().execute(
            DOCTOR_QUERY + ' WHERE d.id = ? AND d.is_active = 1', (doctor_id,),
        ).fetchone()
    if doctor is None:
        raise APIError(404, 'DOCTOR_NOT_FOUND', 'Không tìm thấy bác sĩ.')
    return dict(doctor)


@directory_bp.get('/specialties')
def specialties():
    rows = get_db().execute('SELECT id, name FROM specialties ORDER BY name_search, id')
    return jsonify(data={'items': [dict(row) for row in rows]})


@directory_bp.get('/doctors')
def doctors():
    term = request.args.get('q', '').strip()
    if len(term) > 100:
        raise _invalid('q', 'Tên tìm kiếm tối đa 100 ký tự.')
    facility = request.args.get('facility', '').strip()
    if len(facility) > 150:
        raise _invalid('facility', 'Tên cơ sở tối đa 150 ký tự.')
    specialty = _positive_integer('specialty_id')
    page = _positive_integer('page', 1)
    page_size = _positive_integer('page_size', 10, 50)
    conditions = ['d.is_active = 1']
    params = []
    if term:
        conditions.append('instr(d.name_search, ?) > 0')
        params.append(normalize_search(term))
    if facility:
        conditions.append('instr(lower(d.facility), lower(?)) > 0')
        params.append(facility)
    if specialty is not None:
        conditions.append('d.specialty_id = ?')
        params.append(specialty)

    where = ' WHERE ' + ' AND '.join(conditions)
    connection = get_db()
    total = connection.execute('SELECT count(*) FROM doctors d' + where, params).fetchone()[0]
    offset = (page - 1) * page_size
    items = []
    if offset < total:
        rows = connection.execute(
            DOCTOR_QUERY + where + ' ORDER BY d.name_search, d.id LIMIT ? OFFSET ?',
            (*params, page_size, offset),
        )
        items = [dict(row) for row in rows]
    return jsonify(data={'items': items, 'total': total, 'page': page, 'page_size': page_size})


@directory_bp.get('/doctors/<int:doctor_id>')
def doctor_detail(doctor_id):
    return jsonify(data={'doctor': _doctor(doctor_id)})


@directory_bp.get('/doctors/<int:doctor_id>/slots')
def doctor_slots(doctor_id):
    value = request.args.get('date', '')
    try:
        if not re.fullmatch(r'[0-9]{4}-[0-9]{2}-[0-9]{2}', value):
            raise ValueError
        day = date.fromisoformat(value)
        start = datetime.combine(day, time.min, DEMO_TZ)
        bounds = utc_text(start), utc_text(start + timedelta(days=1))
        if day.year < 2:
            raise ValueError
    except (ValueError, OverflowError):
        raise _invalid('date', 'Nhập ngày hợp lệ theo định dạng YYYY-MM-DD.') from None

    _doctor(doctor_id)
    now = utc_text(datetime.now(timezone.utc))
    rows = get_db().execute(
        '''
        SELECT s.id, s.doctor_id, s.start_at, s.end_at, s.capacity,
               max(0, s.capacity - count(a.id)) AS remaining
        FROM slots s
        LEFT JOIN appointments a ON a.slot_id = s.id AND a.status = 'confirmed'
        WHERE s.doctor_id = ? AND s.is_active = 1 AND s.start_at >= ? AND s.start_at < ?
        GROUP BY s.id
        ORDER BY s.start_at, s.id
        ''',
        (doctor_id, *bounds),
    )
    items = [
        {**dict(row), 'is_bookable': row['start_at'] > now and row['remaining'] > 0}
        for row in rows
    ]
    return jsonify(data={'items': items})
