import sqlite3
from contextlib import closing
from pathlib import Path

import click
from flask import current_app
from flask.cli import with_appcontext


def copy_database(source, destination, revoke_sessions=False):
    source = source.resolve()
    destination = destination.resolve()
    if not source.is_file():
        raise click.ClickException('Không tìm thấy cơ sở dữ liệu nguồn.')
    try:
        with destination.open('xb'):
            pass
    except FileExistsError as error:
        raise click.ClickException('Đích đã tồn tại. Chọn tên tệp mới.') from error
    try:
        with closing(sqlite3.connect(source.as_uri() + '?mode=ro', uri=True)) as original:
            with closing(sqlite3.connect(destination)) as copied:
                original.backup(copied)
                if copied.execute('PRAGMA quick_check').fetchone()[0] != 'ok':
                    raise click.ClickException('Bản sao không vượt qua kiểm tra toàn vẹn SQLite.')
                if copied.execute('PRAGMA foreign_key_check').fetchone() is not None:
                    raise click.ClickException('Bản sao có dữ liệu tham chiếu không hợp lệ.')
                if revoke_sessions:
                    with copied:
                        copied.execute('DELETE FROM web_sessions')
    except (sqlite3.Error, OSError, click.ClickException):
        destination.unlink(missing_ok=True)
        raise


@click.command('backup-db')
@click.argument('destination', type=click.Path(path_type=Path, dir_okay=False))
@with_appcontext
def backup_db(destination):
    """Copy the active demo database without disturbing requests."""
    try:
        copy_database(Path(current_app.config['DATABASE']), destination)
    except (sqlite3.Error, OSError) as error:
        raise click.ClickException('Không thể tạo bản sao SQLite.') from error
    click.echo('Đã tạo và kiểm tra bản sao SQLite.')


@click.command('restore-demo-db')
@click.argument('source', type=click.Path(path_type=Path, dir_okay=False))
@click.argument('destination', type=click.Path(path_type=Path, dir_okay=False))
def restore_demo_db(source, destination):
    """Restore to a new file and invalidate historical sessions."""
    try:
        copy_database(source, destination, revoke_sessions=True)
    except (sqlite3.Error, OSError) as error:
        raise click.ClickException('Không thể khôi phục bản sao SQLite.') from error
    click.echo('Đã khôi phục vào tệp mới và vô hiệu các phiên cũ.')
