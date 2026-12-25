"""Launch an isolated, loopback-only MedHealth demo."""

import argparse
import json
import secrets
import webbrowser
from datetime import datetime, timezone
from pathlib import Path

from werkzeug.security import check_password_hash, generate_password_hash
from werkzeug.serving import make_server

from medhealth import create_app
from medhealth.access import change_access, role_for
from medhealth.db import write_transaction
from medhealth.time_utils import utc_text


ROLES = {
    'patient': 'Bệnh nhân Demo',
    'reception': 'Tiếp nhận Demo',
    'doctor': 'Bác sĩ Demo',
    'admin': 'Quản trị Demo',
}


def prepare():
    app = create_app({
        'DATABASE': str(Path('instance/submission-demo.sqlite').resolve()),
        'SESSION_COOKIE_SECURE': False,
    })
    database = Path(app.config['DATABASE'])
    credentials_path = database.with_name('submission-demo-credentials.json')
    runner = app.test_cli_runner()
    setup = 'upgrade-db' if database.exists() else 'init-db'

    for command in (setup, 'seed-demo'):
        result = runner.invoke(args=[command])
        if result.exit_code:
            raise RuntimeError(result.output.strip() or f'Không chạy được {command}.')

    if credentials_path.exists():
        credentials = json.loads(credentials_path.read_text(encoding='utf-8'))
    else:
        credentials = {
            'password': 'MH-' + secrets.token_urlsafe(12),
            'accounts': {role: f'{role}.demo@example.test' for role in ROLES},
        }
        with credentials_path.open('x', encoding='utf-8') as handle:
            json.dump(credentials, handle, ensure_ascii=False, indent=2)

    password_hash = generate_password_hash(credentials['password'])
    with app.app_context(), write_transaction() as connection:
        doctor = connection.execute('SELECT id FROM doctors ORDER BY id LIMIT 1').fetchone()
        for role, name in ROLES.items():
            email = credentials['accounts'][role]
            current = connection.execute(
                'SELECT id, password_hash FROM users WHERE email_normalized = ?', (email,),
            ).fetchone()
            if current:
                access = role_for(current['id'])
                if not access or not access['active'] or access['role'] != role or not check_password_hash(
                    current['password_hash'], credentials['password'],
                ):
                    raise RuntimeError(f'Tài khoản demo {email} đã thay đổi. Hãy kiểm tra tệp tài khoản demo.')
                continue
            user_id = connection.execute(
                '''INSERT INTO users (full_name, email_normalized, password_hash, created_at)
                   VALUES (?, ?, ?, ?)''',
                (name, email, password_hash, utc_text(datetime.now(timezone.utc))),
            ).lastrowid
            change_access(connection, user_id, role, True, doctor['id'] if role == 'doctor' else None)
    return app, credentials_path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--prepare-only', action='store_true', help='Set up the database without opening a browser.')
    args = parser.parse_args()
    app, credentials_path = prepare()
    print('Demo accounts file:', credentials_path, flush=True)
    if args.prepare_only:
        return

    server = make_server('127.0.0.1', 0, app, threaded=True)
    url = f'http://127.0.0.1:{server.server_port}'
    credentials_path.with_name('submission-demo-url.txt').write_text(url, encoding='utf-8')
    print(f'Web {url}/ | Mobile {url}/mobile | Desktop {url}/desktop', flush=True)
    print('Keep this window open while using MedHealth. Press Ctrl+C to stop.', flush=True)
    webbrowser.open(url)
    try:
        server.serve_forever()
    finally:
        server.server_close()


if __name__ == '__main__':
    main()
