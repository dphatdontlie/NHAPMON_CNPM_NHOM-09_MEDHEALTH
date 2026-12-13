from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
import sqlite3
from threading import Event

import pytest

from medhealth import create_app
from medhealth.commands import DEMO_TZ, seed_demo
from medhealth.db import connect_database, get_db, write_transaction
from medhealth.time_utils import normalize_search, utc_text


def test_factory_does_not_create_or_reset_database(tmp_path):
    path = tmp_path / 'not-created.sqlite'
    app = create_app({'TESTING': True, 'DATABASE': str(path)})
    response = app.test_client().get('/api/v1/health')
    assert response.json['data']['status'] == 'ok'
    assert response.json['data']['database_initialized'] is False
    assert not path.exists()


def test_health_does_not_treat_empty_database_file_as_initialized(tmp_path):
    path = tmp_path / 'empty.sqlite'
    path.touch()
    app = create_app({'TESTING': True, 'DATABASE': str(path)})
    response = app.test_client().get('/api/v1/health')
    assert response.status_code == 200
    assert response.json['data']['database_initialized'] is False
    assert path.stat().st_size == 0


def test_schema_and_connection_settings(app):
    with app.app_context():
        connection = get_db()
        names = {row['name'] for row in connection.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        assert names == {'users', 'web_sessions', 'specialties', 'doctors', 'slots', 'appointments', 'booking_requests'}
        assert connection.isolation_level is None
        assert connection.execute('PRAGMA foreign_keys').fetchone()[0] == 1
        assert connection.execute('PRAGMA busy_timeout').fetchone()[0] == 5000
        assert connection.execute('PRAGMA journal_mode').fetchone()[0] == 'wal'
        assert get_db() is connection
    assert app.config['DATABASE'].endswith('test.sqlite')


def test_init_refuses_existing_database_without_deleting_users(app):
    with app.app_context():
        get_db().execute("INSERT INTO users(full_name,email_normalized,password_hash,created_at) VALUES ('A','a@example.test','test-hash','2026-01-01T00:00:00Z')")
    result = app.test_cli_runner().invoke(args=['init-db'])
    assert result.exit_code != 0
    assert 'never overwrites' in result.output
    with app.app_context():
        assert get_db().execute('SELECT count(*) FROM users').fetchone()[0] == 1


def test_seed_is_future_and_repeatable_without_deleting_data(app):
    now = datetime(2026, 12, 13, 20, tzinfo=timezone.utc)
    with app.app_context():
        assert seed_demo(now) == 36
        assert seed_demo(now) == 0
        connection = get_db()
        assert connection.execute('SELECT count(*) FROM doctors').fetchone()[0] == 6
        assert connection.execute('SELECT count(*) FROM specialties').fetchone()[0] == 3
        slots = connection.execute('SELECT * FROM slots').fetchall()
        assert len(slots) == 36
        assert min(row['start_at'] for row in slots) > utc_text(now)
        first_start = datetime.fromisoformat(min(row['start_at'] for row in slots))
        assert first_start.astimezone(DEMO_TZ).date() == now.astimezone(DEMO_TZ).date() + timedelta(days=1)
        assert any(row['capacity'] == 1 for row in slots)
        connection.execute("UPDATE slots SET capacity=8 WHERE id=1")
        seed_demo(now)
        assert connection.execute('SELECT capacity FROM slots WHERE id=1').fetchone()[0] == 8


def test_cli_seed_without_database_gives_instructions(tmp_path):
    app = create_app({'TESTING': True, 'DATABASE': str(tmp_path / 'missing.sqlite')})
    result = app.test_cli_runner().invoke(args=['seed-demo'])
    assert result.exit_code != 0
    assert 'init-db' in result.output
    assert not (tmp_path / 'missing.sqlite').exists()


def test_seed_preserves_users_and_appointments(seeded_app):
    with seeded_app.app_context():
        connection = get_db()
        add_user(connection, 1)
        add_appointment(connection, 'MH-KEEP', 1)
        seed_demo()
        assert connection.execute('SELECT count(*) FROM users').fetchone()[0] == 1
        assert connection.execute("SELECT code FROM appointments").fetchone()[0] == 'MH-KEEP'


def add_user(connection, user_id):
    connection.execute('INSERT INTO users(id,full_name,email_normalized,password_hash,created_at) VALUES (?,?,?,?,?)',
                       (user_id, f'Demo {user_id}', f'demo{user_id}@example.test', 'test-only-hash', '2026-01-01T00:00:00Z'))


def add_appointment(connection, code, user_id, status='confirmed', cancelled_at=None):
    connection.execute('INSERT INTO appointments(code,user_id,slot_id,status,reason,created_at,cancelled_at) VALUES (?,?,?,?,?,?,?)',
                       (code, user_id, 1, status, 'Demo', '2026-01-01T00:00:00Z', cancelled_at))


def test_foreign_keys_and_active_duplicate_constraints(seeded_app):
    with seeded_app.app_context():
        connection = get_db()
        with pytest.raises(sqlite3.IntegrityError):
            add_appointment(connection, 'NO-OWNER', 999)
        add_user(connection, 1)
        add_appointment(connection, 'MH-1', 1)
        with pytest.raises(sqlite3.IntegrityError):
            add_appointment(connection, 'MH-2', 1)
        connection.execute("UPDATE appointments SET status='cancelled',cancelled_at='2026-01-01T01:00:00Z'")
        add_appointment(connection, 'MH-2', 1)
        assert connection.execute('SELECT count(*) FROM appointments').fetchone()[0] == 2
        with pytest.raises(sqlite3.IntegrityError):
            connection.execute("INSERT INTO slots(doctor_id,start_at,end_at,capacity) VALUES (1,'2027-01-01T01:00:00Z','2027-01-01T02:00:00Z',0)")
        with pytest.raises(sqlite3.IntegrityError):
            connection.execute("INSERT INTO slots(doctor_id,start_at,end_at,capacity) VALUES (1,'2027-01-01T02:00:00Z','2027-01-01T01:00:00Z',1)")


def test_idempotency_key_schema_is_scoped_to_user(seeded_app):
    with seeded_app.app_context():
        connection = get_db()
        for user_id in (1, 2):
            add_user(connection, user_id)
            add_appointment(connection, f'MH-{user_id}', user_id)
            connection.execute('INSERT INTO booking_requests(user_id,request_key,payload_hash,appointment_id,created_at) VALUES (?,?,?,?,?)',
                               (user_id, 'shared-key', 'hash', user_id, '2026-01-01T00:00:00Z'))
        with pytest.raises(sqlite3.IntegrityError):
            connection.execute("INSERT INTO booking_requests(user_id,request_key,payload_hash,appointment_id,created_at) VALUES (1,'shared-key','hash',1,'2026-01-01T00:00:00Z')")


def test_write_transaction_commits_and_rolls_back(app):
    with app.app_context():
        with write_transaction() as connection:
            add_user(connection, 1)
        with pytest.raises(ValueError):
            with write_transaction() as connection:
                add_user(connection, 2)
                raise ValueError('rollback this unit of work')
        assert get_db().execute('SELECT id FROM users').fetchall()[0]['id'] == 1
        assert get_db().execute('SELECT count(*) FROM users').fetchone()[0] == 1
        with write_transaction():
            with pytest.raises(RuntimeError):
                with write_transaction():
                    pass


def test_concurrent_write_is_serialized_with_separate_connections(app):
    started = Event()
    release = Event()
    path = app.config['DATABASE']

    def first_writer():
        connection = connect_database(path)
        try:
            with write_transaction(connection):
                add_user(connection, 1)
                started.set()
                assert release.wait(5)
        finally:
            connection.close()

    def second_writer():
        connection = connect_database(path, timeout_ms=30)
        try:
            with pytest.raises(sqlite3.OperationalError) as error:
                with write_transaction(connection):
                    add_user(connection, 2)
            assert error.value.sqlite_errorcode == sqlite3.SQLITE_BUSY
        finally:
            connection.close()

    with ThreadPoolExecutor(max_workers=2) as pool:
        first = pool.submit(first_writer)
        assert started.wait(5)
        try:
            pool.submit(second_writer).result(timeout=5)
        finally:
            release.set()
        first.result(timeout=5)
    with app.app_context():
        assert get_db().execute('SELECT count(*) FROM users').fetchone()[0] == 1


def test_health_home_and_frontend_assets(client):
    response = client.get('/api/v1/health')
    assert response.json['data']['database_initialized'] is True
    assert response.headers['Cache-Control'] == 'no-store'
    page = client.get('/')
    assert page.status_code == 200
    for root in ('auth-root', 'directory-root', 'booking-root', 'appointments-root', 'global-status'):
        assert f'id="{root}"' in page.text
    for filename in ('main.js', 'auth.js', 'directory.js', 'booking.js', 'ui.js'):
        assert client.get(f'/static/js/{filename}').status_code == 200
    assert client.get('/static/css/app.css').status_code == 200


@pytest.mark.parametrize('method,url', [
    ('get', '/api/v1/auth/csrf'), ('get', '/api/v1/auth/me'),
    ('post', '/api/v1/auth/register'), ('post', '/api/v1/auth/login'), ('post', '/api/v1/auth/logout'),
    ('get', '/api/v1/specialties'), ('get', '/api/v1/doctors'),
    ('get', '/api/v1/doctors/1'), ('get', '/api/v1/doctors/1/slots'),
    ('post', '/api/v1/appointments'), ('get', '/api/v1/appointments/mine'),
    ('post', '/api/v1/appointments/1/cancel'),
])
def test_feature_stubs_explicitly_return_501_without_side_effect(client, app, method, url):
    response = getattr(client, method)(url)
    assert response.status_code == 501
    assert response.json['error']['code'] == 'NOT_IMPLEMENTED'
    with app.app_context():
        assert get_db().execute('SELECT count(*) FROM users').fetchone()[0] == 0
        assert get_db().execute('SELECT count(*) FROM appointments').fetchone()[0] == 0


def test_api_http_errors_use_envelope_and_preserve_allow_header(client):
    response = client.get('/api/v1/not-a-route')
    assert response.status_code == 404
    assert response.json['error']['code'] == 'NOT_FOUND'
    response = client.post('/api/v1/health')
    assert response.status_code == 405
    assert 'GET' in response.headers['Allow']


def test_helpers_normalize_vietnamese_and_require_aware_timestamps():
    assert normalize_search('  ĐẶNG HẢI  ') == 'dang hai'
    assert utc_text(datetime(2026, 12, 13, 9, tzinfo=DEMO_TZ)) == '2026-12-13T02:00:00Z'
    with pytest.raises(ValueError):
        utc_text(datetime(2026, 12, 13, 9))
