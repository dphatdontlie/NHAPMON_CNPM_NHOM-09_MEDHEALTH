"""Exercise release migration and restore against the pre-roadmap local baseline."""

import io
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from medhealth import create_app
from medhealth.db import get_db


BASELINE = '90a35e0'
EMAIL = 'rollback-fixture@example.test'


def legacy_run(source, database, script):
    subprocess.run([sys.executable, '-c', script, str(database), EMAIL], cwd=source, check=True)


def main():
    with TemporaryDirectory(prefix='medhealth-rollback-') as temporary:
        root = Path(temporary)
        archive = subprocess.check_output(['git', 'archive', '--format=zip', BASELINE])
        source = root / 'baseline'
        with ZipFile(io.BytesIO(archive)) as zipped:
            zipped.extractall(source)

        database = root / 'live.sqlite'
        backup = root / 'before.sqlite'
        restored = root / 'restored.sqlite'

        legacy_run(source, database, """
import sys
from medhealth import create_app
app = create_app({'TESTING': True, 'DATABASE': sys.argv[1]})
runner = app.test_cli_runner()
assert runner.invoke(args=['init-db']).exit_code == 0
assert runner.invoke(args=['seed-demo']).exit_code == 0
client = app.test_client()
token = client.get('/api/v1/auth/csrf').json['data']['csrf_token']
response = client.post('/api/v1/auth/register', headers={'X-CSRF-Token': token}, json={
    'full_name': 'Rollback Demo', 'email': sys.argv[2], 'password': 'demo-rollback-password',
})
assert response.status_code == 201
""")
        app = create_app({'TESTING': True, 'DATABASE': str(database)})
        assert app.test_client().get('/api/v1/health').json['data']['database_upgrade_required']
        cli = app.test_cli_runner()
        result = cli.invoke(args=['backup-db', str(backup)])
        assert result.exit_code == 0, result.output
        result = cli.invoke(args=['upgrade-db'])
        assert result.exit_code == 0, result.output
        assert not app.test_client().get('/api/v1/health').json['data']['database_upgrade_required']
        with app.app_context():
            assert get_db().execute('SELECT 1 FROM users WHERE email_normalized = ?', (EMAIL,)).fetchone()
        result = cli.invoke(args=['restore-demo-db', str(backup), str(restored)])
        assert result.exit_code == 0, result.output

        legacy_run(source, restored, """
import sys
from medhealth import create_app
app = create_app({'TESTING': True, 'DATABASE': sys.argv[1]})
client = app.test_client()
assert client.get('/api/v1/health').json['data']['database_initialized']
token = client.get('/api/v1/auth/csrf').json['data']['csrf_token']
login = client.post('/api/v1/auth/login', headers={'X-CSRF-Token': token}, json={
    'email': sys.argv[2], 'password': 'demo-rollback-password',
})
assert login.status_code == 200
assert client.get('/api/v1/doctors').json['data']['total'] == 6
""")
    print('PASS: legacy data, pre-upgrade snapshot, migrations, isolated restore and old app smoke.')


if __name__ == '__main__':
    main()
