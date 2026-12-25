from datetime import datetime, timedelta, timezone

from medhealth.commands import DEMO_TZ
from medhealth.db import get_db
from medhealth.time_utils import utc_text


def test_search_filters_and_paging(seeded_app):
    client = seeded_app.test_client()
    specialties = client.get('/api/v1/specialties').json['data']['items']
    assert len(specialties) == 3
    all_doctors = client.get('/api/v1/doctors').json['data']
    assert all_doctors['total'] == 6
    doctor = all_doctors['items'][0]
    response = client.get('/api/v1/doctors', query_string={
        'q': 'BAC SI', 'specialty_id': doctor['specialty_id'], 'page': 2, 'page_size': 1,
    })
    assert response.status_code == 200
    result = response.json['data']
    assert (result['total'], result['page'], len(result['items'])) == (2, 2, 1)
    assert result['items'][0]['specialty_id'] == doctor['specialty_id']
    assert client.get('/api/v1/doctors?page_size=51').status_code == 400
    assert client.get('/api/v1/doctors?q=%25').json['data']['items'] == []
    assert client.get('/api/v1/doctors?page=9223372036854775807').json['data']['items'] == []

    profile = client.get(f"/api/v1/doctors/{doctor['id']}").json['data']['doctor']
    assert profile == doctor
    with seeded_app.app_context():
        get_db().execute('UPDATE doctors SET is_active = 0 WHERE id = ?', (doctor['id'],))
    assert client.get(f"/api/v1/doctors/{doctor['id']}").status_code == 404


def test_slot_capacity_counts_only_confirmed_appointments(seeded_app):
    client = seeded_app.test_client()
    with seeded_app.app_context():
        db = get_db()
        slot = db.execute('SELECT * FROM slots WHERE capacity = 1 ORDER BY start_at LIMIT 1').fetchone()
        user = db.execute(
            'INSERT INTO users (full_name, email_normalized, password_hash, created_at) VALUES (?, ?, ?, ?)',
            ('Demo', 'demo@example.com', 'fixture', utc_text(datetime.now(timezone.utc))),
        ).lastrowid
        appointment = db.execute(
            "INSERT INTO appointments (code, user_id, slot_id, status, reason, created_at) VALUES (?, ?, ?, 'confirmed', ?, ?)",
            ('demo', user, slot['id'], 'Demo', utc_text(datetime.now(timezone.utc))),
        ).lastrowid

    start = datetime.fromisoformat(slot['start_at'].replace('Z', '+00:00'))
    local_day = start.astimezone(DEMO_TZ).date()
    url = f"/api/v1/doctors/{slot['doctor_id']}/slots"
    assert client.get(url + '?date=2026-02-30').status_code == 400
    assert client.get(url + '?date=9999-12-31').status_code == 400

    def matching_slot():
        result = client.get(url, query_string={'date': local_day.isoformat()}).json['data']['items']
        return next(item for item in result if item['id'] == slot['id'])

    assert matching_slot()['remaining'] == 0
    assert not matching_slot()['is_bookable']
    with seeded_app.app_context():
        get_db().execute(
            "UPDATE appointments SET status = 'cancelled', cancelled_at = ? WHERE id = ?",
            (utc_text(datetime.now(timezone.utc)), appointment),
        )
    assert matching_slot()['remaining'] == 1
    assert matching_slot()['is_bookable']
    response = client.get(url, query_string={'date': (local_day - timedelta(days=1)).isoformat()})
    assert all(item['id'] != slot['id'] for item in response.json['data']['items'])
