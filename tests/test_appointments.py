from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
import sqlite3
from threading import Barrier

import pytest
from flask import request

from medhealth import auth
from medhealth.db import connect_database, get_db
from medhealth.errors import APIError
from medhealth.time_utils import utc_text


@pytest.fixture
def booking_app_with_test_auth(seeded_app, monkeypatch):
    """Exercise booking against real SQLite, isolating the unfinished auth module."""
    with seeded_app.app_context():
        connection = get_db()
        for user_id in (1, 2):
            connection.execute(
                'INSERT INTO users(id,full_name,email_normalized,password_hash,created_at) VALUES (?,?,?,?,?)',
                (user_id, f'Test {user_id}', f'test{user_id}@example.test', 'test-only-hash', '2026-01-01T00:00:00Z'),
            )

    def test_user():
        raw = request.headers.get('X-Test-User', '')
        user = get_db().execute('SELECT * FROM users WHERE id = ?', (raw,)).fetchone() if raw.isdigit() else None
        if user is None:
            raise APIError(401, 'AUTH_REQUIRED', 'Test identity required')
        return user

    def test_csrf():
        if request.headers.get('X-Test-CSRF') != 'test-csrf':
            raise APIError(403, 'CSRF_INVALID', 'Test CSRF required')

    monkeypatch.setattr(auth, 'require_user', test_user)
    monkeypatch.setattr(auth, 'require_csrf', test_csrf)
    return seeded_app


def headers(user=1, key='booking-test-001', csrf=True):
    result = {'X-Test-User': str(user), 'Idempotency-Key': key}
    if csrf:
        result['X-Test-CSRF'] = 'test-csrf'
    return result


def book(client, user=1, key='booking-test-001', slot_id=1, reason='Khám demo'):
    return client.post('/api/v1/appointments', headers=headers(user, key), json={'slot_id': slot_id, 'reason': reason})


def counts(app):
    with app.app_context():
        connection = get_db()
        return {
            'appointments': connection.execute('SELECT count(*) FROM appointments').fetchone()[0],
            'requests': connection.execute('SELECT count(*) FROM booking_requests').fetchone()[0],
            'confirmed': connection.execute("SELECT count(*) FROM appointments WHERE status='confirmed'").fetchone()[0],
        }


def test_create_returns_owner_scoped_complete_contract(booking_app_with_test_auth):
    app = booking_app_with_test_auth
    response = book(app.test_client(), reason='  Khám demo  ')
    assert response.status_code == 201
    appointment = response.json['data']['appointment']
    assert set(appointment) == {'id', 'code', 'doctor_id', 'doctor_name', 'specialty_name', 'facility',
                                'slot_id', 'start_at', 'end_at', 'status', 'reason', 'created_at', 'cancelled_at', 'version', 'decision_reason'}
    assert appointment['reason'] == 'Khám demo'
    assert appointment['code'].startswith('MH-')
    assert appointment['status'] == 'pending'
    assert appointment['cancelled_at'] is None
    assert counts(app) == {'appointments': 1, 'requests': 1, 'confirmed': 1}
    with app.app_context():
        assert get_db().execute('SELECT user_id FROM appointments').fetchone()[0] == 1


@pytest.mark.parametrize('method,path', [
    ('post', '/api/v1/appointments'),
    ('get', '/api/v1/appointments/mine'),
    ('post', '/api/v1/appointments/1/cancel'),
])
def test_no_identity_is_rejected_before_side_effect(booking_app_with_test_auth, method, path):
    response = getattr(booking_app_with_test_auth.test_client(), method)(path)
    assert response.status_code == 401
    assert response.json['error']['code'] == 'AUTH_REQUIRED'
    assert counts(booking_app_with_test_auth)['appointments'] == 0


@pytest.mark.parametrize('path', ['/api/v1/appointments', '/api/v1/appointments/1/cancel'])
def test_csrf_guard_is_required_for_mutations(booking_app_with_test_auth, path):
    response = booking_app_with_test_auth.test_client().post(path, headers=headers(csrf=False), json={'slot_id': 1, 'reason': 'Demo'})
    assert response.status_code == 403
    assert response.json['error']['code'] == 'CSRF_INVALID'
    assert counts(booking_app_with_test_auth)['appointments'] == 0


@pytest.mark.parametrize('body', [
    None, [], {}, {'slot_id': True, 'reason': 'Demo'}, {'slot_id': '1', 'reason': 'Demo'},
    {'slot_id': -1, 'reason': 'Demo'}, {'slot_id': 2**100, 'reason': 'Demo'},
    {'slot_id': 1, 'reason': ''}, {'slot_id': 1, 'reason': '   '},
    {'slot_id': 1, 'reason': 123}, {'slot_id': 1, 'reason': 'x' * 501},
    {'slot_id': 1, 'reason': '\x00'}, {'slot_id': 1, 'reason': '\ud800'},
    {'slot_id': 1, 'reason': 'Demo', 'user_id': 2},
])
def test_invalid_payloads_never_write(booking_app_with_test_auth, body):
    client = booking_app_with_test_auth.test_client()
    response = client.post('/api/v1/appointments', headers=headers(), json=body)
    assert response.status_code == 400
    assert response.json['error']['code'] == 'VALIDATION_ERROR'
    assert counts(booking_app_with_test_auth)['requests'] == 0


@pytest.mark.parametrize('key', ['', 'spaces in key', 'x' * 129, 'clé'])
def test_request_key_validation(booking_app_with_test_auth, key):
    response = book(booking_app_with_test_auth.test_client(), key=key)
    assert response.status_code == 400
    assert 'idempotency_key' in response.json['error']['fields']


def test_malformed_json_and_body_limit_use_error_envelope(booking_app_with_test_auth):
    client = booking_app_with_test_auth.test_client()
    response = client.post('/api/v1/appointments', data='{broken', content_type='application/json', headers=headers())
    assert response.status_code == 400
    response = book(client, reason='x' * 20_000)
    assert response.status_code == 413
    assert 'error' in response.json


@pytest.mark.parametrize('change', ['slot-inactive', 'doctor-inactive', 'past'])
def test_unavailable_slots(booking_app_with_test_auth, change):
    app = booking_app_with_test_auth
    with app.app_context():
        connection = get_db()
        if change == 'slot-inactive':
            connection.execute('UPDATE slots SET is_active=0 WHERE id=1')
        elif change == 'doctor-inactive':
            connection.execute('UPDATE doctors SET is_active=0 WHERE id=1')
        else:
            now = datetime.now(timezone.utc)
            connection.execute('UPDATE slots SET start_at=?,end_at=? WHERE id=1',
                               (utc_text(now - timedelta(hours=2)), utc_text(now - timedelta(hours=1))))
    response = book(app.test_client())
    assert response.status_code == 409
    assert response.json['error']['code'] == 'SLOT_UNAVAILABLE'
    assert counts(app)['appointments'] == 0


def test_missing_slot(booking_app_with_test_auth):
    response = book(booking_app_with_test_auth.test_client(), slot_id=999999)
    assert response.status_code == 404
    assert response.json['error']['code'] == 'SLOT_NOT_FOUND'


def test_replay_precedes_capacity_check_and_canonicalizes_reason(booking_app_with_test_auth):
    app = booking_app_with_test_auth
    client = app.test_client()
    first = book(client, reason='Demo')
    replay = book(client, reason='  Demo  ')
    assert first.status_code == 201
    assert replay.status_code == 200
    assert first.json == replay.json
    assert counts(app) == {'appointments': 1, 'requests': 1, 'confirmed': 1}
    full = book(client, user=2, key='another-user')
    assert full.status_code == 409
    assert full.json['error']['code'] == 'SLOT_FULL'


def test_same_key_changed_payload_is_conflict(booking_app_with_test_auth):
    app = booking_app_with_test_auth
    client = app.test_client()
    book(client)
    response = book(client, slot_id=2)
    assert response.status_code == 409
    assert response.json['error']['code'] == 'IDEMPOTENCY_CONFLICT'
    assert counts(app)['requests'] == 1


def test_key_is_scoped_to_user(booking_app_with_test_auth):
    client = booking_app_with_test_auth.test_client()
    first = book(client, user=1, slot_id=2)
    second = book(client, user=2, slot_id=2)
    assert first.status_code == second.status_code == 201
    assert first.json['data']['appointment']['id'] != second.json['data']['appointment']['id']


def test_duplicate_with_new_key_is_rejected(booking_app_with_test_auth):
    client = booking_app_with_test_auth.test_client()
    book(client)
    response = book(client, key='new-key')
    assert response.status_code == 409
    assert response.json['error']['code'] == 'ALREADY_BOOKED'
    assert counts(booking_app_with_test_auth)['appointments'] == 1


def test_mine_owns_filters_and_paginates(booking_app_with_test_auth):
    client = booking_app_with_test_auth.test_client()
    ids = [book(client, slot_id=i, key=f'key-{i}').json['data']['appointment']['id'] for i in (1, 2, 3)]
    book(client, user=2, slot_id=4, key='private-b')
    response = client.get('/api/v1/appointments/mine?page=1&page_size=2', headers=headers())
    data = response.json['data']
    assert data['total'] == 3
    assert data['page'] == 1 and data['page_size'] == 2
    assert [item['id'] for item in data['items']] == ids[::-1][:2]
    assert client.get('/api/v1/appointments/mine?page=2&page_size=2', headers=headers()).json['data']['items'][0]['id'] == ids[0]
    assert client.get('/api/v1/appointments/mine?page=100', headers=headers()).json['data']['items'] == []
    client.post(f'/api/v1/appointments/{ids[0]}/cancel', headers=headers())
    filtered = client.get('/api/v1/appointments/mine?status=cancelled', headers=headers()).json['data']
    assert filtered['total'] == 1
    assert filtered['items'][0]['id'] == ids[0]
    other = client.get('/api/v1/appointments/mine', headers=headers(user=2)).json['data']
    assert other['total'] == 1
    assert all(item['id'] not in ids for item in other['items'])


@pytest.mark.parametrize('query', ['page=0', 'page=-1', 'page=true', 'page=1.5', 'page=999999999999999999',
                                   'page_size=0', 'page_size=51', 'status=unknown', 'status='])
def test_invalid_list_query(booking_app_with_test_auth, query):
    response = booking_app_with_test_auth.test_client().get('/api/v1/appointments/mine?' + query, headers=headers())
    assert response.status_code == 400
    assert response.json['error']['code'] == 'VALIDATION_ERROR'


def test_cancel_is_private_repeatable_and_releases_capacity(booking_app_with_test_auth):
    app = booking_app_with_test_auth
    client = app.test_client()
    appointment_id = book(client).json['data']['appointment']['id']
    denied = client.post(f'/api/v1/appointments/{appointment_id}/cancel', headers=headers(user=2))
    assert denied.status_code == 404
    assert denied.json['error']['code'] == 'APPOINTMENT_NOT_FOUND'
    cancelled = client.post(f'/api/v1/appointments/{appointment_id}/cancel', headers=headers())
    repeated = client.post(f'/api/v1/appointments/{appointment_id}/cancel', headers=headers())
    assert cancelled.status_code == repeated.status_code == 200
    assert cancelled.json == repeated.json
    assert cancelled.json['data']['appointment']['status'] == 'cancelled'
    assert cancelled.json['data']['appointment']['cancelled_at'] is not None
    assert book(client, user=2, key='after-cancel').status_code == 201
    assert counts(app)['confirmed'] == 1
    with app.app_context():
        assert get_db().execute('SELECT capacity FROM slots WHERE id=1').fetchone()[0] == 1


def test_cancel_missing_or_oversized_id(booking_app_with_test_auth):
    client = booking_app_with_test_auth.test_client()
    for appointment_id in (9999, 2**100):
        response = client.post(f'/api/v1/appointments/{appointment_id}/cancel', headers=headers())
        assert response.status_code == 404


def test_cancel_past_is_rejected_but_cancelled_replay_stays_200(booking_app_with_test_auth):
    app = booking_app_with_test_auth
    client = app.test_client()
    appointment_id = book(client).json['data']['appointment']['id']
    with app.app_context():
        get_db().execute("UPDATE slots SET start_at='2020-01-01T00:00:00Z',end_at='2020-01-01T01:00:00Z' WHERE id=1")
    response = client.post(f'/api/v1/appointments/{appointment_id}/cancel', headers=headers())
    assert response.status_code == 409
    assert response.json['error']['code'] == 'CANCEL_TOO_LATE'
    assert counts(app)['confirmed'] == 1
    with app.app_context():
        get_db().execute("UPDATE appointments SET status='cancelled',cancelled_at='2019-12-31T00:00:00Z'")
    assert client.post(f'/api/v1/appointments/{appointment_id}/cancel', headers=headers()).status_code == 200


def test_replay_after_cancel_does_not_book_again(booking_app_with_test_auth):
    app = booking_app_with_test_auth
    client = app.test_client()
    appointment_id = book(client).json['data']['appointment']['id']
    client.post(f'/api/v1/appointments/{appointment_id}/cancel', headers=headers())
    replay = book(client)
    assert replay.status_code == 200
    assert replay.json['data']['appointment']['status'] == 'cancelled'
    assert counts(app)['appointments'] == 1
    assert book(client, key='a-new-intent').status_code == 201
    assert counts(app)['appointments'] == 2


def test_request_record_failure_rolls_back_appointment(booking_app_with_test_auth):
    app = booking_app_with_test_auth
    with app.app_context():
        get_db().execute("CREATE TRIGGER fail_request BEFORE INSERT ON booking_requests BEGIN SELECT RAISE(ABORT, 'injected write failure'); END")
    with pytest.raises(sqlite3.IntegrityError):
        book(app.test_client())
    assert counts(app) == {'appointments': 0, 'requests': 0, 'confirmed': 0}


@pytest.mark.parametrize('scenario', ['last-place', 'same-key', 'same-user-new-key'])
def test_concurrent_booking_requests(booking_app_with_test_auth, scenario):
    app = booking_app_with_test_auth
    gate = Barrier(2)

    def worker(number):
        with app.test_client() as client:
            user = number + 1 if scenario == 'last-place' else 1
            key = 'same-key' if scenario == 'same-key' else f'request-{number}'
            gate.wait(timeout=5)
            response = book(client, user=user, key=key)
            return response.status_code, response.json

    with ThreadPoolExecutor(max_workers=2) as pool:
        futures = [pool.submit(worker, i) for i in range(2)]
        results = [future.result(timeout=10) for future in futures]
    assert sorted(status for status, _ in results) == ([200, 201] if scenario == 'same-key' else [201, 409])
    if scenario != 'same-key':
        failure = next(body for status, body in results if status == 409)
        assert failure['error']['code'] == ('SLOT_FULL' if scenario == 'last-place' else 'ALREADY_BOOKED')
    else:
        assert results[0][1] == results[1][1]
    assert counts(app) == {'appointments': 1, 'requests': 1, 'confirmed': 1}


def test_busy_database_returns_503_without_writing(booking_app_with_test_auth):
    app = booking_app_with_test_auth
    app.config['SQLITE_BUSY_TIMEOUT_MS'] = 20
    lock = connect_database(app.config['DATABASE'])
    lock.execute('BEGIN IMMEDIATE')
    try:
        response = book(app.test_client())
    finally:
        lock.rollback()
        lock.close()
    assert response.status_code == 503
    assert response.json['error']['code'] == 'DATABASE_BUSY'
    assert counts(app)['appointments'] == 0


def test_concurrent_cancellation_stays_idempotent(booking_app_with_test_auth):
    app = booking_app_with_test_auth
    appointment_id = book(app.test_client()).json['data']['appointment']['id']
    gate = Barrier(2)

    def worker():
        with app.test_client() as client:
            gate.wait(timeout=5)
            response = client.post(f'/api/v1/appointments/{appointment_id}/cancel', headers=headers())
            return response.status_code, response.json

    with ThreadPoolExecutor(max_workers=2) as pool:
        futures = [pool.submit(worker) for _ in range(2)]
        results = [future.result(timeout=10) for future in futures]
    assert results[0] == results[1]
    assert results[0][0] == 200
    assert counts(app) == {'appointments': 1, 'requests': 1, 'confirmed': 0}


def test_data_persists_when_connections_reopen(booking_app_with_test_auth):
    app = booking_app_with_test_auth
    appointment_id = book(app.test_client()).json['data']['appointment']['id']
    connection = connect_database(app.config['DATABASE'])
    try:
        assert connection.execute('SELECT id FROM appointments').fetchone()[0] == appointment_id
        assert connection.execute('PRAGMA foreign_key_check').fetchall() == []
    finally:
        connection.close()
    assert app.test_client().get('/api/v1/appointments/mine', headers=headers()).json['data']['items'][0]['id'] == appointment_id


def test_auth_dependency_failure_never_creates_booking(app, monkeypatch):
    def pending_auth():
        raise APIError(501, 'NOT_IMPLEMENTED', 'Auth dependency is not ready')

    monkeypatch.setattr(auth, 'require_user', pending_auth)
    response = book(app.test_client())
    assert response.status_code == 501
    assert response.json['error']['code'] == 'NOT_IMPLEMENTED'
    assert counts(app)['appointments'] == 0
