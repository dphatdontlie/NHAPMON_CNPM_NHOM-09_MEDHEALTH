from datetime import datetime, timedelta, timezone
from pathlib import Path

import click
from flask import current_app
from flask.cli import with_appcontext

from .access import set_user_access
from .backup import backup_db, restore_demo_db
from .migrations import upgrade
from .reminders import run_reminders
from .db import connect_database, get_db, write_transaction
from .errors import APIError
from .time_utils import normalize_search, utc_text

DEMO_TZ = timezone(timedelta(hours=7), name='Asia/Bangkok')


@click.command('init-db')
@with_appcontext
def init_db_command():
    path = Path(current_app.config['DATABASE'])
    if path.exists():
        raise click.ClickException('Database already exists. init-db never overwrites or resets data.')
    path.parent.mkdir(parents=True, exist_ok=True)
    # Exclusive creation prevents two init commands from overwriting the same DB.
    with path.open('xb'):
        pass
    connection = connect_database(path, current_app.config['SQLITE_BUSY_TIMEOUT_MS'])
    try:
        connection.execute('PRAGMA journal_mode = WAL')
        schema = Path(__file__).with_name('schema.sql').read_text(encoding='utf-8')
        connection.executescript('BEGIN IMMEDIATE;\n' + schema + '\nCOMMIT;')
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()
    upgrade_db()
    click.echo('SQLite schema created. Next: run seed-demo.')


def upgrade_db():
    if not Path(current_app.config['DATABASE']).is_file():
        raise click.ClickException('Chạy init-db trước.')
    upgrade(get_db())


@click.command('upgrade-db')
@with_appcontext
def upgrade_db_command():
    upgrade_db()
    click.echo('Đã cập nhật lược đồ SQLite.')


def seed_demo(now=None):
    now = now if now is not None else datetime.now(timezone.utc)
    if now.tzinfo is None:
        raise ValueError('now phải có múi giờ.')
    local_today = now.astimezone(DEMO_TZ).date()
    names = ['Nội tổng quát DEMO', 'Nhi khoa DEMO', 'Da liễu DEMO']
    created_slots = 0
    with write_transaction() as connection:
        for index in range(6):
            specialty = names[index // 2]
            connection.execute('INSERT OR IGNORE INTO specialties(name, name_search) VALUES (?, ?)',
                               (specialty, normalize_search(specialty)))
            specialty_id = connection.execute('SELECT id FROM specialties WHERE name = ?', (specialty,)).fetchone()['id']
            name = f'Bác sĩ DEMO {chr(65 + index)}'
            facility = 'Cơ sở thực hành MedHealth DEMO'
            doctor = connection.execute('SELECT id FROM doctors WHERE full_name = ? AND facility = ?',
                                        (name, facility)).fetchone()
            if doctor is None:
                cursor = connection.execute(
                    'INSERT INTO doctors(specialty_id, full_name, name_search, facility, bio) VALUES (?, ?, ?, ?, ?)',
                    (specialty_id, name, normalize_search(name), facility, 'Dữ liệu giả lập cho học phần.'))
                doctor_id = cursor.lastrowid
            else:
                doctor_id = doctor['id']
            for offset in range(1, 4):
                for hour in (9, 10):
                    start = datetime.combine(local_today + timedelta(days=offset), datetime.min.time(), DEMO_TZ).replace(hour=hour)
                    capacity = 1 if index == 0 and hour == 9 else 3
                    cursor = connection.execute(
                        'INSERT OR IGNORE INTO slots(doctor_id, start_at, end_at, capacity) VALUES (?, ?, ?, ?)',
                        (doctor_id, utc_text(start), utc_text(start + timedelta(minutes=45)), capacity))
                    created_slots += cursor.rowcount
    return created_slots


@click.command('seed-demo')
@with_appcontext
def seed_demo_command():
    try:
        get_db()
    except APIError as error:
        raise click.ClickException('Database is not initialized. Run init-db before seed-demo.') from error
    count = seed_demo()
    click.echo(f'DEMO data: 3 specialties, 6 doctors; {count} future slots added. Existing users/bookings are preserved.')


def init_app(app):
    app.cli.add_command(init_db_command)
    app.cli.add_command(seed_demo_command)
    app.cli.add_command(upgrade_db_command)
    app.cli.add_command(set_user_access)
    app.cli.add_command(run_reminders)
    app.cli.add_command(backup_db)
    app.cli.add_command(restore_demo_db)
