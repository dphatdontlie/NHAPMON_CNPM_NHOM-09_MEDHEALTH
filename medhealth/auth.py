from flask import Blueprint

from .errors import not_implemented

auth_bp = Blueprint('auth', __name__, url_prefix='/api/v1/auth')


def require_user():
    return not_implemented('tài khoản — Thái')


def require_csrf():
    return not_implemented('CSRF — Thái')


def issue_session(user_id=None):
    return not_implemented('phiên đăng nhập — Thái')


@auth_bp.get('/csrf')
@auth_bp.get('/me')
@auth_bp.post('/register')
@auth_bp.post('/login')
@auth_bp.post('/logout')
def pending_auth():
    return not_implemented('tài khoản — Thái')
