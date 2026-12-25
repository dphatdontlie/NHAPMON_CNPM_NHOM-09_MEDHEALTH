from datetime import datetime, timezone

from flask import Blueprint, jsonify, request

from .access import require_role
from .appointments import _positive_query
from .auth import require_csrf
from .db import get_db, write_transaction
from .errors import APIError
from .time_utils import utc_text
from .validation import invalid


inbox_bp = Blueprint('inbox', __name__, url_prefix='/api/v1/me/notifications')


@inbox_bp.get('')
def inbox():
    user_id, _ = require_role('patient')
    unread = request.args.get('unread_only', '0')
    if unread not in ('0', '1'):
        raise invalid('unread_only', 'Chọn 0 hoặc 1.')
    page = _positive_query('page', 1, 2**31 - 1)
    size = _positive_query('page_size', 10, 50)
    connection = get_db()
    where = ' AND read_at IS NULL' if unread == '1' else ''
    rows = connection.execute(
        '''SELECT id, kind, message, created_at, read_at FROM notifications WHERE user_id = ?'''
        + where + ' ORDER BY id DESC LIMIT ? OFFSET ?', (user_id, size + 1, (page - 1) * size),
    ).fetchall()
    count = connection.execute(
        'SELECT count(*) FROM notifications WHERE user_id = ? AND read_at IS NULL', (user_id,),
    ).fetchone()[0]
    return jsonify(data={'items': [dict(row) for row in rows[:size]], 'unread': count, 'has_more': len(rows) > size})


@inbox_bp.post('/<int:notification_id>/read')
def read_notification(notification_id):
    require_role('patient')
    require_csrf()
    with write_transaction() as connection:
        user_id, _ = require_role('patient')
        row = None
        if notification_id <= 2**63 - 1:
            row = connection.execute(
                '''UPDATE notifications SET read_at = coalesce(read_at, ?)
                   WHERE id = ? AND user_id = ? RETURNING id, read_at''',
                (utc_text(datetime.now(timezone.utc)), notification_id, user_id),
            ).fetchone()
        if row is None:
            raise APIError(404, 'NOTIFICATION_NOT_FOUND', 'Không tìm thấy thông báo.')
    return jsonify(data=dict(row))
