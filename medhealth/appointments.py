from flask import Blueprint

from .errors import not_implemented

appointments_bp = Blueprint('appointments', __name__, url_prefix='/api/v1/appointments')


@appointments_bp.post('')
@appointments_bp.get('/mine')
@appointments_bp.post('/<int:appointment_id>/cancel')
def pending_appointments(appointment_id=None):
    return not_implemented('đặt và hủy lịch — Đăng')
