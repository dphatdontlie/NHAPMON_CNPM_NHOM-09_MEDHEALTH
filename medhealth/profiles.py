from datetime import date, datetime, timezone

from flask import Blueprint, jsonify, request

from .access import audit, require_role
from .auth import require_csrf
from .db import get_db, write_transaction
from .time_utils import utc_text
from .validation import body_fields, invalid, text


profiles_bp = Blueprint('profiles', __name__, url_prefix='/api/v1/me')


@profiles_bp.route('/patient-profile', methods=['GET', 'PATCH'])
def profile():
    user_id, _ = require_role('patient')
    if request.method == 'PATCH':
        require_csrf()
        fields = body_fields('birth_date', 'phone', 'address')
    with write_transaction() as connection:
        user_id, _ = require_role('patient')
        row = connection.execute(
            'SELECT birth_date, phone, address, updated_at FROM patient_profiles WHERE user_id = ?', (user_id,),
        ).fetchone()
        result = dict(row) if row else {'birth_date': '', 'phone': '', 'address': '', 'updated_at': None}
        user = get_db().execute('SELECT full_name, email_normalized FROM users WHERE id = ?', (user_id,)).fetchone()
        if request.method == 'PATCH':
            for key, value in fields.items():
                result[key] = text(value, key, {'phone': 32, 'address': 250, 'birth_date': 10}[key], required=False)
            birth_date = result['birth_date']
            if birth_date:
                try:
                    parsed = date.fromisoformat(birth_date)
                    if parsed.isoformat() != birth_date or not date(1900, 1, 1) <= parsed <= date.today():
                        raise ValueError
                except ValueError:
                    raise invalid('birth_date', 'Ngày sinh không hợp lệ.') from None
            result['updated_at'] = utc_text(datetime.now(timezone.utc))
            connection.execute(
                '''INSERT INTO patient_profiles VALUES (?, ?, ?, ?, ?)
                   ON CONFLICT (user_id) DO UPDATE SET birth_date = excluded.birth_date, phone = excluded.phone,
                   address = excluded.address, updated_at = excluded.updated_at''',
                (user_id, result['birth_date'], result['phone'], result['address'], result['updated_at']),
            )
        audit(connection, user_id, 'profile.updated' if request.method == 'PATCH' else 'profile.read', 'user', user_id)
    return jsonify(data={'profile': {**result, 'full_name': user['full_name'], 'email': user['email_normalized']}})
