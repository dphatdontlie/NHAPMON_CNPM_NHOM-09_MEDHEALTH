from flask import Blueprint, jsonify, request

from .access import require_role
from .auth import require_csrf
from .db import get_db, write_transaction
from .validation import body_fields, integer, invalid


preferences_bp = Blueprint('preferences', __name__, url_prefix='/api/v1/me')


@preferences_bp.route('/notification-preferences', methods=['GET', 'PATCH'])
def preferences():
    user_id, _ = require_role('patient')
    if request.method == 'GET':
        row = get_db().execute(
            'SELECT enabled, lead_minutes FROM reminder_preferences WHERE user_id = ?', (user_id,),
        ).fetchone()
        return jsonify(data={'enabled': bool(row['enabled']) if row else False,
                             'lead_minutes': row['lead_minutes'] if row else 60})

    require_csrf()
    body = body_fields('enabled', 'lead_minutes')
    enabled = body.get('enabled')
    minutes = integer(body.get('lead_minutes'), 'lead_minutes', 10080)
    if type(enabled) is not bool or minutes < 5:
        raise invalid('lead_minutes', 'Chọn trạng thái và thời gian báo trước từ 5 đến 10080 phút.')
    with write_transaction() as connection:
        user_id, _ = require_role('patient')
        connection.execute(
            '''INSERT INTO reminder_preferences VALUES (?, ?, ?) ON CONFLICT(user_id)
               DO UPDATE SET enabled = excluded.enabled, lead_minutes = excluded.lead_minutes''',
            (user_id, enabled, minutes),
        )
    return jsonify(data={'enabled': enabled, 'lead_minutes': minutes})
