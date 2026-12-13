import json
import sys
from tempfile import TemporaryDirectory
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from medhealth import create_app, auth
from medhealth.db import get_db
from medhealth.errors import APIError
from flask import request
from werkzeug.serving import make_server

def main():
    with TemporaryDirectory(prefix='medhealth-booking-browser-') as temporary:
        serve(temporary)


def serve(temporary):
    app = create_app({'TESTING': True, 'DATABASE': str(Path(temporary) / 'test.sqlite')})
    assert app.test_cli_runner().invoke(args=['init-db']).exit_code == 0
    assert app.test_cli_runner().invoke(args=['seed-demo']).exit_code == 0
    with app.app_context():
        for user_id in (1, 2):
            get_db().execute('INSERT INTO users(id,full_name,email_normalized,password_hash,created_at) VALUES (?,?,?,?,?)',
                             (user_id, f'Browser {user_id}', f'browser{user_id}@example.test', 'test-only', '2026-01-01T00:00:00Z'))
        row = get_db().execute('SELECT s.*, d.full_name, d.facility FROM slots AS s JOIN doctors AS d ON d.id=s.doctor_id WHERE s.id=1').fetchone()
        slot = {key: row[key] for key in ('id','doctor_id','start_at','end_at','capacity')}
        slot['is_bookable'] = True
        doctor = {'id': row['doctor_id'], 'full_name': row['full_name'], 'facility': row['facility']}

    def test_user():
        user_id = request.cookies.get('booking_test_user', '')
        row = get_db().execute('SELECT * FROM users WHERE id=?', (user_id,)).fetchone()
        if row is None:
            raise APIError(401, 'AUTH_REQUIRED', 'Test user required')
        return row

    def test_csrf():
        if request.headers.get('X-Test-CSRF') != 'browser-test':
            raise APIError(403, 'CSRF_INVALID', 'Test CSRF required')

    auth.require_user = test_user
    auth.require_csrf = test_csrf
    server = make_server('127.0.0.1', 0, app, threaded=True)
    print(json.dumps({'port': server.server_port, 'slot': slot, 'doctor': doctor}), flush=True)
    server.serve_forever()


if __name__ == '__main__':
    main()
