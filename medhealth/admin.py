from flask import Blueprint, jsonify, request

from .access import change_access, require_role, role_for
from .appointments import _positive_query
from .auth import require_csrf
from .db import get_db, write_transaction
from .validation import body_fields, integer, text


admin_bp = Blueprint('admin', __name__, url_prefix='/api/v1/admin')


@admin_bp.get('/users')
def users():
    require_role('admin')
    page = _positive_query('page', 1, 2**31 - 1)
    size = _positive_query('page_size', 20, 50)
    query = text(request.args.get('q', ''), 'q', 100, required=False).casefold()
    rows = get_db().execute(
        '''SELECT u.id, u.full_name, u.email_normalized AS email,
           coalesce(acl.role, 'patient') AS role, coalesce(acl.active, 1) AS active, acl.doctor_id
           FROM users u LEFT JOIN account_access acl ON acl.user_id = u.id
           WHERE instr(lower(u.email_normalized), ?) > 0 OR instr(lower(u.full_name), ?) > 0
           ORDER BY u.id LIMIT ? OFFSET ?''',
        (query, query, size + 1, (page - 1) * size),
    ).fetchall()
    return jsonify(data={'items': [dict(row) for row in rows[:size]], 'has_more': len(rows) > size})


@admin_bp.patch('/users/<int:user_id>')
def save_user(user_id):
    require_role('admin')
    require_csrf()
    integer(user_id, 'user_id')
    values = body_fields('role', 'active', 'doctor_id')
    with write_transaction() as connection:
        actor, _ = require_role('admin')
        current = role_for(user_id)
        role = values.get('role', current['role'] if current else 'patient')
        active = values.get('active', bool(current['active']) if current else True)
        retained_doctor = current['doctor_id'] if current and role == 'doctor' else None
        doctor_id = values.get('doctor_id', retained_doctor)
        if doctor_id is not None:
            integer(doctor_id, 'doctor_id')
        change_access(connection, user_id, role, active, doctor_id, actor)
    return jsonify(data={'id': user_id, 'role': role, 'active': active, 'doctor_id': doctor_id})
