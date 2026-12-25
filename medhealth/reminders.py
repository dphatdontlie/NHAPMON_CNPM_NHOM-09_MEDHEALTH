from datetime import datetime, timezone

import click
from flask.cli import with_appcontext

from .db import write_transaction
from .time_utils import utc_text


def notify(connection, user_id, kind, resource_id, event_key, message, now):
    return connection.execute(
        '''INSERT INTO notifications (user_id, kind, resource_id, event_key, message, created_at)
           VALUES (?, ?, ?, ?, ?, ?) ON CONFLICT (user_id, kind, resource_id, event_key) DO NOTHING''',
        (user_id, kind, resource_id, event_key, message, utc_text(now)),
    ).rowcount


def appointment_changed(connection, appointment_id, action):
    row = connection.execute(
        'SELECT user_id, code, version FROM appointments WHERE id = ?', (appointment_id,),
    ).fetchone()
    notices = {
        'created': 'Đã ghi nhận yêu cầu đặt lịch',
        'rescheduled': 'Đã đổi lịch',
        'cancelled': 'Đã hủy lịch',
        'confirmed': 'Đã xác nhận lịch',
        'rejected': 'Lịch đã bị từ chối',
        'checked_in': 'Đã tiếp nhận lịch',
        'completed': 'Đã hoàn tất lượt khám',
    }
    if action in notices:
        notify(connection, row['user_id'], 'appointment_changed', appointment_id, str(row['version']),
               f"{notices[action]} {row['code']}.", datetime.now(timezone.utc))


def send_due(now=None):
    now = now or datetime.now(timezone.utc)
    now_text = utc_text(now)
    with write_transaction() as connection:
        appointments = connection.execute(
            """SELECT a.id, a.user_id, a.code, s.start_at FROM appointments a
               JOIN slots s ON s.id = a.slot_id JOIN reminder_preferences p ON p.user_id = a.user_id
               LEFT JOIN account_access acl ON acl.user_id = a.user_id
               WHERE a.status = 'confirmed' AND coalesce(a.workflow_status, 'confirmed') = 'confirmed'
                 AND s.start_at > ? AND unixepoch(s.start_at) - unixepoch(?) <= p.lead_minutes * 60
                 AND p.enabled = 1 AND coalesce(acl.active, 1) = 1""",
            (now_text, now_text),
        )
        count = sum(notify(connection, row['user_id'], 'appointment_reminder', row['id'], row['start_at'],
                           f"Bạn có lịch khám sắp tới {row['code']}.", now) for row in appointments)
        follow_ups = connection.execute(
            '''SELECT e.id, a.user_id, a.code, e.follow_up_at FROM encounters e
               JOIN appointments a ON a.id = e.appointment_id JOIN reminder_preferences p ON p.user_id = a.user_id
               LEFT JOIN account_access acl ON acl.user_id = a.user_id
               WHERE e.published_at IS NOT NULL AND e.follow_up_at > ?
                 AND unixepoch(e.follow_up_at) - unixepoch(?) <= p.lead_minutes * 60
                 AND p.enabled = 1 AND coalesce(acl.active, 1) = 1''',
            (now_text, now_text),
        )
        count += sum(notify(connection, row['user_id'], 'follow_up_reminder', row['id'], row['follow_up_at'],
                            f"Bạn có lịch tái khám dự kiến cho lượt {row['code']}.", now) for row in follow_ups)
    return count


@click.command('run-reminders')
@with_appcontext
def run_reminders():
    """Deliver due reminders to the in-app inbox."""
    click.echo(f'Đã gửi {send_due()} thông báo trong ứng dụng.')
