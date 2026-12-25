import json
import sys
from pathlib import Path

from werkzeug.security import generate_password_hash
from werkzeug.serving import make_server

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from medhealth import create_app
from medhealth.access import change_access
from medhealth.db import write_transaction


def main(database):
    app = create_app({'TESTING': True, 'DATABASE': database})
    cli = app.test_cli_runner()
    for command in ('init-db', 'seed-demo'):
        result = cli.invoke(args=[command])
        if result.exit_code:
            raise RuntimeError(result.output)
    password_hash = generate_password_hash('demo-password-medhealth')
    with app.app_context(), write_transaction() as connection:
        for role, doctor_id in [('reception', None), ('doctor', 1), ('admin', None)]:
            user_id = connection.execute(
                'INSERT INTO users VALUES (NULL, ?, ?, ?, ?)',
                (role, role + '@example.test', password_hash, '2026-01-01T00:00:00Z'),
            ).lastrowid
            change_access(connection, user_id, role, True, doctor_id)
        first_slot = connection.execute('SELECT start_at FROM slots WHERE id = 1').fetchone()['start_at']
    server = make_server('127.0.0.1', 0, app, threaded=True)
    print(json.dumps({'port': server.server_port, 'first_slot': first_slot}), flush=True)
    server.serve_forever()


if __name__ == '__main__':
    main(sys.argv[1])
