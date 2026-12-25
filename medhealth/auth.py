import re
import secrets
import sqlite3
from datetime import datetime, timedelta, timezone
from hashlib import sha256
from hmac import compare_digest
from threading import Lock
from time import monotonic

from flask import Blueprint, current_app, jsonify, request
from werkzeug.security import check_password_hash, generate_password_hash

from .db import get_db, write_transaction
from .errors import APIError
from .time_utils import utc_text


auth_bp = Blueprint('auth', __name__, url_prefix='/api/v1/auth')
EMAIL = re.compile(r'[^\s@]+@[^\s@.]+(?:\.[^\s@.]+)+', re.ASCII)
DUMMY_HASH = generate_password_hash(secrets.token_urlsafe(32))


@auth_bp.record_once
def init_login_limits(state):
    state.app.extensions['auth_login_limits'] = ({}, Lock())


def _token_hash(token):
    return sha256(token.encode()).hexdigest()


def _session():
    token = request.cookies.get(current_app.config['SESSION_COOKIE_NAME'])
    if token:
        return get_db().execute(
            'SELECT * FROM web_sessions WHERE token_hash = ? AND expires_at > ?',
            (_token_hash(token), utc_text(datetime.now(timezone.utc))),
        ).fetchone()
    return None


def _user(user_id):
    return get_db().execute(
        '''SELECT u.id, u.full_name, u.email_normalized, coalesce(acl.role, 'patient') AS role FROM users u
           LEFT JOIN account_access acl ON acl.user_id = u.id
           WHERE u.id = ? AND coalesce(acl.active, 1) = 1''', (user_id,),
    ).fetchone()


def _public_user(row):
    return {'id': row['id'], 'full_name': row['full_name'], 'email': row['email_normalized'], 'role': row['role']}


def require_user():
    session = _session()
    user = _user(session['user_id']) if session and session['user_id'] else None
    if user is None:
        raise APIError(401, 'AUTH_REQUIRED', 'Vui lòng đăng nhập.')
    return user


def require_csrf():
    session = _session()
    header = request.headers.get('X-CSRF-Token', '')
    if not session or not compare_digest(header.encode(), session['csrf_token'].encode()):
        raise APIError(403, 'CSRF_INVALID', 'Phiên biểu mẫu đã hết hạn. Vui lòng thử lại.')
    return session


def issue_session(user_id=None):
    sid = secrets.token_urlsafe(32)
    csrf = secrets.token_urlsafe(32)
    now = datetime.now(timezone.utc)
    expires = now + timedelta(seconds=current_app.config['SESSION_TTL_SECONDS'])
    connection = get_db()
    connection.execute('DELETE FROM web_sessions WHERE expires_at <= ?', (utc_text(now),))
    connection.execute(
        'INSERT INTO web_sessions VALUES (?, ?, ?, ?, ?)',
        (_token_hash(sid), user_id, csrf, utc_text(expires), utc_text(now)),
    )
    return sid, csrf


def _session_response(sid, csrf, user=None):
    data = {'csrf_token': csrf}
    if user is not None:
        data['user'] = _public_user(user)
    response = jsonify(data=data)
    config = current_app.config
    response.set_cookie(
        config['SESSION_COOKIE_NAME'], sid,
        max_age=config['SESSION_TTL_SECONDS'], path='/',
        httponly=config['SESSION_COOKIE_HTTPONLY'],
        secure=config['SESSION_COOKIE_SECURE'], samesite=config['SESSION_COOKIE_SAMESITE'],
    )
    return response


def _credentials(registering=False):
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        raise APIError(400, 'VALIDATION_ERROR', 'Dữ liệu phải là đối tượng JSON.')
    raw_email = payload.get('email')
    email = raw_email.strip().lower() if isinstance(raw_email, str) else ''
    raw_name = payload.get('full_name')
    name = raw_name.strip() if isinstance(raw_name, str) else ''
    password = payload.get('password')
    fields = {}
    if len(email) > 254 or not EMAIL.fullmatch(email) or not email.isascii():
        fields['email'] = 'Nhập địa chỉ email hợp lệ.'
    if not isinstance(password, str) or not 8 <= len(password) <= 128:
        fields['password'] = 'Mật khẩu cần từ 8 đến 128 ký tự.'
    if registering and (not 1 <= len(name) <= 100 or any(
        ord(char) < 32 or 0xD800 <= ord(char) <= 0xDFFF for char in name
    )):
        fields['full_name'] = 'Nhập họ tên hợp lệ, tối đa 100 ký tự.'
    if isinstance(password, str) and any(0xD800 <= ord(char) <= 0xDFFF for char in password):
        fields['password'] = 'Mật khẩu chứa ký tự không hợp lệ.'
    if registering and payload.get('password_confirmation') != password:
        fields['password_confirmation'] = 'Xác nhận mật khẩu không khớp.'
    if fields:
        raise APIError(400, 'VALIDATION_ERROR', 'Kiểm tra thông tin đã nhập.', fields)
    return name, email, password


def _reserve_login():
    attempts, lock = current_app.extensions['auth_login_limits']
    key = request.remote_addr
    now = monotonic()
    window = current_app.config.get('LOGIN_RATE_WINDOW_SECONDS', 60)
    limit = current_app.config.get('LOGIN_RATE_MAX_ATTEMPTS', 8)
    with lock:
        for expired_key in [address for address, bucket in attempts.items() if bucket[0] <= now]:
            del attempts[expired_key]
        if key not in attempts:
            if len(attempts) >= 4096:
                raise APIError(429, 'LOGIN_RATE_LIMITED', 'Vui lòng thử đăng nhập lại sau.')
            attempts[key] = [now + window, 0]
        bucket = attempts[key]
        if bucket[1] >= limit:
            raise APIError(429, 'LOGIN_RATE_LIMITED', 'Vui lòng thử đăng nhập lại sau.')
        bucket[1] += 1
    return key, bucket


def _release_login(key, bucket):
    attempts, lock = current_app.extensions['auth_login_limits']
    with lock:
        if attempts.get(key) is bucket:
            bucket[1] -= 1


@auth_bp.get('/csrf')
def csrf():
    session = _session()
    if session:
        return jsonify(data={'csrf_token': session['csrf_token']})
    with write_transaction():
        sid, token = issue_session()
    return _session_response(sid, token)


@auth_bp.get('/me')
def me():
    return jsonify(data={'user': _public_user(require_user())})


@auth_bp.post('/register')
def register():
    require_csrf()
    name, email, password = _credentials(registering=True)
    password_hash = generate_password_hash(password)
    try:
        with write_transaction() as connection:
            require_csrf()
            user_id = connection.execute(
                'INSERT INTO users (full_name, email_normalized, password_hash, created_at) VALUES (?, ?, ?, ?)',
                (name, email, password_hash, utc_text(datetime.now(timezone.utc))),
            ).lastrowid
            user = _user(user_id)
    except sqlite3.IntegrityError as error:
        if error.sqlite_errorcode == sqlite3.SQLITE_CONSTRAINT_UNIQUE:
            raise APIError(409, 'EMAIL_EXISTS', 'Email này đã được đăng ký.') from error
        raise
    return jsonify(data={'user': _public_user(user)}), 201


@auth_bp.post('/login')
def login():
    require_csrf()
    _, email, password = _credentials()
    reservation = _reserve_login()
    row = get_db().execute(
        '''SELECT u.id, u.password_hash FROM users u
           LEFT JOIN account_access acl ON acl.user_id = u.id
           WHERE u.email_normalized = ? AND coalesce(acl.active, 1) = 1''', (email,),
    ).fetchone()
    valid = check_password_hash(row['password_hash'] if row else DUMMY_HASH, password)
    if row is None or not valid:
        raise APIError(401, 'INVALID_CREDENTIALS', 'Email hoặc mật khẩu không đúng.')
    _release_login(*reservation)
    with write_transaction() as connection:
        session = require_csrf()
        connection.execute('DELETE FROM web_sessions WHERE token_hash = ?', (session['token_hash'],))
        user = _user(row['id'])
        if user is None:
            raise APIError(401, 'INVALID_CREDENTIALS', 'Email hoặc mật khẩu không đúng.')
        sid, token = issue_session(user['id'])
    return _session_response(sid, token, user)


@auth_bp.post('/logout')
def logout():
    require_csrf()
    with write_transaction() as connection:
        session = require_csrf()
        connection.execute('DELETE FROM web_sessions WHERE token_hash = ?', (session['token_hash'],))
        sid, token = issue_session()
    return _session_response(sid, token)
