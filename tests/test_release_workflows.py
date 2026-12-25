from datetime import datetime, timedelta

import pytest
from werkzeug.security import generate_password_hash

from medhealth.access import change_access
from medhealth.db import get_db, write_transaction
from medhealth.reminders import send_due


def data(response, expected=200):
    assert response.status_code == expected, (response.status_code, response.get_json())
    return response.json['data']


@pytest.fixture
def accounts(seeded_app):
    keys = {
        'patient': ('patient', None), 'other': ('patient', None),
        'reception': ('reception', None), 'doctor': ('doctor', 1),
        'other_doctor': ('doctor', 2), 'admin': ('admin', None),
    }
    password = 'test-password-medhealth'
    password_hash = generate_password_hash(password)
    with seeded_app.app_context(), write_transaction() as db:
        for username, (role, doctor_id) in keys.items():
            user_id = db.execute(
                'INSERT INTO users VALUES (NULL, ?, ?, ?, ?)',
                (username, username + '@example.test', password_hash, '2026-01-01T00:00:00Z'),
            ).lastrowid
            change_access(db, user_id, role, True, doctor_id)

    def login(username):
        client = seeded_app.test_client()
        csrf = data(client.get('/api/v1/auth/csrf'))['csrf_token']
        result = data(client.post('/api/v1/auth/login', headers={'X-CSRF-Token': csrf},
                                  json={'email': username + '@example.test', 'password': password}))
        return client, {'X-CSRF-Token': result['csrf_token']}, result['user']['id']

    return login


def test_appointment_lifecycle_with_real_sessions(seeded_app, accounts):
    patient, patient_csrf, _ = accounts('patient')
    other, other_csrf, _ = accounts('other')
    reception, reception_csrf, _ = accounts('reception')
    doctor, doctor_csrf, _ = accounts('doctor')
    other_doctor, other_doctor_csrf, _ = accounts('other_doctor')
    appointment = data(patient.post(
        '/api/v1/appointments', headers={**patient_csrf, 'Idempotency-Key': 'initial'},
        json={'reason': 'Dữ liệu demo', 'slot_id': 1},
    ), 201)['appointment']
    assert appointment['status'] == 'pending'
    path = '/api/v1/appointments/' + str(appointment['id'])
    assert seeded_app.test_client().get(path).status_code == 401
    assert other.get(path).status_code == 404
    assert data(patient.get(path))['appointment']['id'] == appointment['id']
    assert other.post(path + '/reschedule', headers={**other_csrf, 'Idempotency-Key': 'move-other'},
                      json={'version': 1, 'slot_id': 3}).status_code == 404
    assert patient.post(path + '/confirm', headers=patient_csrf, json={'version': 1}).status_code == 403
    assert data(other_doctor.get('/api/v1/doctor/appointments'))['items'] == []
    assert data(reception.get('/api/v1/reception/appointments'))['items'][0]['id'] == appointment['id']

    moved_request = {**patient_csrf, 'Idempotency-Key': 'move'}
    assert patient.post(path + '/reschedule', headers=moved_request, json={'slot_id': 9999, 'version': 1}).status_code == 404
    assert data(patient.get(path))['appointment']['slot_id'] == 1
    moved = data(patient.post(path + '/reschedule', headers=moved_request, json={'slot_id': 2, 'version': 1}))['appointment']
    assert (moved['slot_id'], moved['version']) == (2, 2)
    assert data(patient.post(path + '/reschedule', headers=moved_request,
                             json={'slot_id': 2, 'version': 1}))['appointment'] == moved

    assert reception.post(path + '/confirm', headers=reception_csrf, json={'version': 1}).status_code == 409
    confirmed = data(reception.post(path + '/confirm', headers=reception_csrf, json={'version': 2}))['appointment']
    assert confirmed['status'] == 'confirmed'
    checked = data(reception.post(path + '/check-in', headers=reception_csrf, json={'version': 3}))['appointment']
    assert checked['status'] == 'checked_in'
    assert other_doctor.post(path + '/start', headers=other_doctor_csrf, json={'version': 4}).status_code == 404
    with seeded_app.app_context():
        get_db().execute("UPDATE slots SET start_at = '2026-01-01T00:00:00Z' WHERE id = 2")
    started = data(doctor.post(path + '/start', headers=doctor_csrf, json={'version': 4}))['appointment']
    assert started['status'] == 'in_progress'
    assert doctor.get(path + '/encounter').status_code == 404
    assert reception.put(path + '/encounter', headers=reception_csrf,
                         json={'assessment': 'Không được phép'}).status_code == 403
    draft = data(doctor.put(path + '/encounter', headers=doctor_csrf,
                            json={'assessment': 'Ghi nhận giả lập', 'plan': 'Đánh giá lại Demo'}), 201)['encounter']
    record = '/api/v1/encounters/' + str(draft['id'])
    assert patient.get(record).status_code == 404
    assert other_doctor.get(record).status_code == 404
    assert doctor.post(record + '/publish', headers=doctor_csrf, json={'version': 1}).status_code == 409
    assert data(doctor.post(path + '/complete', headers=doctor_csrf, json={'version': 5}))['appointment']['status'] == 'completed'
    assert data(doctor.post(record + '/publish', headers=doctor_csrf, json={'version': 1}))['encounter']['published_at']
    assert data(patient.get(record))['encounter']['assessment'] == 'Ghi nhận giả lập'
    assert data(patient.get('/api/v1/me/encounters'))['items'][0]['id'] == draft['id']
    assert data(other.get('/api/v1/me/encounters'))['items'] == []
    assert other.get(record).status_code == 404
    with seeded_app.app_context():
        assert get_db().execute("SELECT count(*) FROM audit_events WHERE action = 'encounter.published'").fetchone()[0] == 1


def test_access_revocation_and_role_changes_are_server_enforced(accounts):
    patient, patient_csrf, patient_id = accounts('patient')
    admin, admin_csrf, admin_id = accounts('admin')
    assert patient.get('/api/v1/admin/users').status_code == 403
    assert patient.patch('/api/v1/me/patient-profile', headers=patient_csrf, json={'role': 'admin'}).status_code == 400
    profile = data(patient.patch('/api/v1/me/patient-profile', headers=patient_csrf, json={'phone': '000000'}))
    assert profile['profile']['phone'] == '000000'
    assert admin.patch(f'/api/v1/admin/users/{admin_id}', headers=admin_csrf, json={'active': False}).status_code == 409
    data(admin.patch(f'/api/v1/admin/users/{patient_id}', headers=admin_csrf, json={'active': False}))
    assert patient.get('/api/v1/me/patient-profile').status_code == 401
    csrf = data(patient.get('/api/v1/auth/csrf'))['csrf_token']
    assert patient.post('/api/v1/auth/login', headers={'X-CSRF-Token': csrf},
                        json={'email': 'patient@example.test', 'password': 'test-password-medhealth'}).status_code == 401


def test_reminders_are_deduplicated_and_inbox_is_private(seeded_app, accounts):
    patient, csrf, _ = accounts('patient')
    reception, reception_csrf, _ = accounts('reception')
    other, other_csrf, _ = accounts('other')
    data(patient.patch('/api/v1/me/notification-preferences', headers=csrf, json={'enabled': True, 'lead_minutes': 60}))
    created = data(patient.post('/api/v1/appointments', headers={**csrf, 'Idempotency-Key': 'new'},
                                json={'slot_id': 1, 'reason': 'Demo'}), 201)['appointment']
    appointment = '/api/v1/appointments/' + str(created['id'])
    due = datetime.fromisoformat(created['start_at']) - timedelta(minutes=30)
    with seeded_app.app_context():
        assert send_due(due) == 0
    data(reception.post(appointment + '/confirm', headers=reception_csrf, json={'version': 1}))
    with seeded_app.app_context():
        assert send_due(due) == 1
        assert send_due(due) == 0
    notifications = '/api/v1/me/notifications'
    inbox = data(patient.get(notifications))
    assert inbox['unread'] == 3
    reminder = [row for row in inbox['items'] if row['kind'] == 'appointment_reminder'][0]
    path = notifications + f"/{reminder['id']}/read"
    assert other.post(path, headers=other_csrf).status_code == 404
    assert data(patient.post(path, headers=csrf)) == data(patient.post(path, headers=csrf))
    assert data(patient.get(notifications + '?unread_only=1'))['unread'] == 2
    data(patient.post(appointment + '/cancel', headers=csrf, json={'version': 2, 'reason': 'Đổi kế hoạch'}))
    old_reminder = [row for row in data(patient.get(notifications))['items'] if row['id'] == reminder['id']][0]
    assert 'hết hiệu lực' in old_reminder['message']
    assert data(patient.get(appointment))['changes'][0]['reason'] == 'Đổi kế hoạch'
    with seeded_app.app_context():
        assert send_due(due) == 0


def test_backup_round_trip_preserves_accounts_and_revokes_sessions(seeded_app, accounts, tmp_path):
    accounts('patient')
    runner = seeded_app.test_cli_runner()
    backup = tmp_path / 'backup.sqlite'
    restore = tmp_path / 'restored.sqlite'
    result = runner.invoke(args=['backup-db', str(backup)])
    assert result.exit_code == 0, result.output
    assert runner.invoke(args=['backup-db', str(backup)]).exit_code != 0
    result = runner.invoke(args=['restore-demo-db', str(backup), str(restore)])
    assert result.exit_code == 0, result.output

    from medhealth import create_app

    restored = create_app({'TESTING': True, 'DATABASE': str(restore)})
    with restored.app_context():
        assert get_db().execute('SELECT count(*) FROM users').fetchone()[0] == 6
        assert get_db().execute('SELECT count(*) FROM web_sessions').fetchone()[0] == 0
    assert restored.test_cli_runner().invoke(args=['upgrade-db']).exit_code == 0
