from datetime import datetime, timezone

import click
from flask.cli import with_appcontext

from . import auth
from .db import get_db, write_transaction
from .errors import APIError
from .time_utils import utc_text


ROLES = ('patient', 'doctor', 'reception', 'admin')


def role_for(user_id):
    return get_db().execute(
        'SELECT role, active, doctor_id FROM account_access WHERE user_id = ?', (user_id,),
    ).fetchone()


def require_role(*allowed):
    user = auth.require_user()
    access = role_for(user['id'])
    role = access['role'] if access else 'patient'
    if role not in allowed or (access and not access['active']):
        raise APIError(403, 'FORBIDDEN', 'Tài khoản không có quyền thực hiện thao tác này.')
    return user['id'], access['doctor_id'] if access else None


def audit(connection, actor, action, resource, resource_id):
    connection.execute(
        'INSERT INTO audit_events (actor_id, action, resource_type, resource_id, created_at) VALUES (?, ?, ?, ?, ?)',
        (actor, action, resource, resource_id, utc_text(datetime.now(timezone.utc))),
    )


def change_access(connection, user_id, role, active, doctor_id, actor=None):
    if role not in ROLES or type(active) is not bool or (role == 'doctor') != (doctor_id is not None):
        raise APIError(400, 'VALIDATION_ERROR', 'Vai trò, trạng thái hoặc mã bác sĩ không hợp lệ.')
    if not connection.execute('SELECT 1 FROM users WHERE id = ?', (user_id,)).fetchone():
        raise APIError(404, 'USER_NOT_FOUND', 'Không tìm thấy tài khoản.')
    if doctor_id is not None:
        if not connection.execute('SELECT 1 FROM doctors WHERE id = ?', (doctor_id,)).fetchone():
            raise APIError(404, 'DOCTOR_NOT_FOUND', 'Không tìm thấy bác sĩ.')
        assigned = connection.execute(
            'SELECT 1 FROM account_access WHERE doctor_id = ? AND user_id <> ?', (doctor_id, user_id),
        ).fetchone()
        if assigned:
            raise APIError(409, 'DOCTOR_ASSIGNED', 'Bác sĩ đã được liên kết với tài khoản khác.')
    previous = role_for(user_id)
    if previous and previous['role'] == 'admin' and previous['active'] and (role != 'admin' or not active):
        other_admin = connection.execute(
            "SELECT 1 FROM account_access WHERE role = 'admin' AND active = 1 AND user_id <> ?", (user_id,),
        ).fetchone()
        if not other_admin:
            raise APIError(409, 'LAST_ADMIN', 'Cần giữ ít nhất một tài khoản quản trị đang hoạt động.')
    connection.execute(
        '''
        INSERT INTO account_access VALUES (?, ?, ?, ?)
        ON CONFLICT (user_id) DO UPDATE SET role = excluded.role, active = excluded.active, doctor_id = excluded.doctor_id
        ''',
        (user_id, role, active, doctor_id),
    )
    connection.execute('DELETE FROM web_sessions WHERE user_id = ?', (user_id,))
    audit(connection, actor, 'account.access_changed', 'user', user_id)


@click.command('set-user-access')
@click.argument('email')
@click.argument('role', type=click.Choice(ROLES))
@click.option('--doctor-id', type=click.IntRange(1, 2**63 - 1))
@with_appcontext
def set_user_access(email, role, doctor_id):
    """Assign a demo account explicitly from the server console."""
    try:
        with write_transaction() as connection:
            user = connection.execute('SELECT id FROM users WHERE email_normalized = ?', (email.strip().lower(),)).fetchone()
            if not user:
                raise APIError(404, 'USER_NOT_FOUND', 'Đăng ký tài khoản demo trước khi cấp vai trò.')
            change_access(connection, user['id'], role, True, doctor_id)
    except APIError as error:
        raise click.ClickException(str(error)) from error
    click.echo('Đã cập nhật quyền; tài khoản cần đăng nhập lại.')
