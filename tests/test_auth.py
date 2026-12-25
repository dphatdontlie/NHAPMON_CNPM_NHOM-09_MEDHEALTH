from medhealth.db import get_db


PASSWORD = 'demo-password'
PREFIX = '/api/v1/auth'


def csrf_headers(client):
    response = client.get(PREFIX + '/csrf')
    assert response.status_code == 200
    return {'X-CSRF-Token': response.json['data']['csrf_token']}


def test_register_login_and_logout_rotate_session(client, app):
    headers = csrf_headers(client)
    cookie_name = app.config['SESSION_COOKIE_NAME']
    guest = client.get_cookie(cookie_name).value
    payload = {'full_name': '  Bệnh nhân Demo ', 'email': ' DEMO@example.com ', 'password': PASSWORD, 'password_confirmation': PASSWORD}
    assert client.post(PREFIX + '/register', json=payload).status_code == 403

    register = client.post(PREFIX + '/register', headers=headers, json=payload)
    assert register.status_code == 201
    assert register.json['data']['user'] == {'id': 1, 'full_name': 'Bệnh nhân Demo', 'email': 'demo@example.com', 'role': 'patient'}
    assert client.get(PREFIX + '/me').status_code == 401
    assert client.post(PREFIX + '/register', headers=headers, json=payload).status_code == 409

    with app.app_context():
        row = get_db().execute('SELECT password_hash FROM users').fetchone()
        assert PASSWORD not in row['password_hash']

    credentials = {'email': 'demo@example.com', 'password': PASSWORD}
    login = client.post(PREFIX + '/login', headers=headers, json=credentials)
    assert login.status_code == 200
    assert 'HttpOnly' in login.headers['Set-Cookie']
    assert 'SameSite=Lax' in login.headers['Set-Cookie']
    signed_in = client.get_cookie(cookie_name).value
    assert signed_in != guest
    assert client.get(PREFIX + '/me').json['data']['user'] == register.json['data']['user']
    assert client.post(PREFIX + '/logout', headers=headers).status_code == 403

    logout_headers = {'X-CSRF-Token': login.json['data']['csrf_token']}
    assert client.post(PREFIX + '/logout', headers=logout_headers).status_code == 200
    assert client.get_cookie(cookie_name).value != signed_in
    client.set_cookie(cookie_name, signed_in)
    assert client.get(PREFIX + '/me').status_code == 401
    with app.app_context():
        assert get_db().execute('SELECT count(*) FROM web_sessions').fetchone()[0] == 1


def test_invalid_email_and_rate_limited_login(client, app):
    app.config['LOGIN_RATE_MAX_ATTEMPTS'] = 2
    headers = csrf_headers(client)
    response = client.post(PREFIX + '/register', headers=headers, json={'email': 'bad'})
    assert response.status_code == 400
    assert set(response.json['error']['fields']) == {'email', 'full_name', 'password'}

    credentials = {'email': 'missing@example.com', 'password': PASSWORD}
    for _ in range(2):
        response = client.post(PREFIX + '/login', headers=headers, json=credentials)
        assert response.status_code == 401
        assert response.json['error']['code'] == 'INVALID_CREDENTIALS'
    assert client.post(PREFIX + '/login', headers=headers, json=credentials).status_code == 429


def test_expired_guest_session_cannot_be_reused(client, app):
    app.config['SESSION_TTL_SECONDS'] = -1
    old_headers = csrf_headers(client)
    app.config['SESSION_TTL_SECONDS'] = 60
    assert csrf_headers(client) != old_headers
    assert client.post(PREFIX + '/register', headers=old_headers, json={}).status_code == 403
