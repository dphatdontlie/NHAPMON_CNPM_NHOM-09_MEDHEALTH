import pytest

from medhealth import create_app


@pytest.fixture
def db_path(tmp_path):
    return tmp_path / 'test.sqlite'


@pytest.fixture
def app(db_path):
    application = create_app({'TESTING': True, 'DATABASE': str(db_path)})
    result = application.test_cli_runner().invoke(args=['init-db'])
    assert result.exit_code == 0, result.output
    return application


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def seeded_app(app):
    result = app.test_cli_runner().invoke(args=['seed-demo'])
    assert result.exit_code == 0, result.output
    return app
