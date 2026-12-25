from datetime import date, datetime, timedelta

from flask import Blueprint, jsonify, request

from .access import require_role
from .appointments import APPOINTMENT_STATUS, _positive_query
from .clinical import day_bounds
from .commands import DEMO_TZ
from .db import get_db
from .validation import invalid, text


reports_bp = Blueprint('reports', __name__, url_prefix='/api/v1/reports')


@reports_bp.get('/appointments')
def appointments_report():
    require_role('admin')
    end_day = datetime.now(DEMO_TZ).date()
    beginning = request.args.get('from', (end_day - timedelta(days=30)).isoformat())
    ending = request.args.get('to', end_day.isoformat())
    start, _ = day_bounds(beginning)
    _, stop = day_bounds(ending)
    days = (date.fromisoformat(ending) - date.fromisoformat(beginning)).days
    if not 0 <= days < 366:
        raise invalid('to', 'Khoảng ngày phải theo thứ tự và tối đa 366 ngày.')
    conditions = ['s.start_at >= ?', 's.start_at < ?']
    params = [start, stop]
    if 'doctor_id' in request.args:
        conditions.append('d.id = ?')
        params.append(_positive_query('doctor_id', 1, 2**31 - 1))
    facility = text(request.args.get('facility', ''), 'facility', 150, required=False)
    if facility:
        conditions.append('instr(lower(d.facility), lower(?)) > 0')
        params.append(facility)
    rows = get_db().execute(
        f'''SELECT date(s.start_at, '+7 hours') AS date, {APPOINTMENT_STATUS} AS status, count(*) AS total
            FROM appointments a JOIN slots s ON s.id = a.slot_id JOIN doctors d ON d.id = s.doctor_id
            WHERE {' AND '.join(conditions)} GROUP BY 1, 2 ORDER BY 1, 2''',
        params,
    )
    return jsonify(data={'items': [dict(row) for row in rows], 'from': beginning, 'to': ending})
