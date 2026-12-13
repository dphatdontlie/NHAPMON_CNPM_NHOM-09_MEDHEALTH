from flask import Blueprint

from .errors import not_implemented

directory_bp = Blueprint('directory', __name__, url_prefix='/api/v1')


@directory_bp.get('/specialties')
@directory_bp.get('/doctors')
@directory_bp.get('/doctors/<int:doctor_id>')
@directory_bp.get('/doctors/<int:doctor_id>/slots')
def pending_directory(doctor_id=None):
    return not_implemented('bác sĩ và giờ trống — Huy')
