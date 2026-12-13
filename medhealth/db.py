import sqlite3
from contextlib import contextmanager
from pathlib import Path

from flask import current_app, g

from .errors import APIError


def database_is_initialized(path):
    path = Path(path)
    if not path.is_file():
        return False
    try:
        connection = sqlite3.connect(path.as_uri() + '?mode=ro', uri=True, timeout=0.2)
        try:
            names = {row[0] for row in connection.execute("SELECT name FROM sqlite_master WHERE type='table'")}
            return {'users', 'web_sessions', 'specialties', 'doctors', 'slots', 'appointments', 'booking_requests'} <= names
        finally:
            connection.close()
    except sqlite3.DatabaseError:
        return False


def connect_database(path, timeout_ms=5000):
    connection = sqlite3.connect(str(path), isolation_level=None, timeout=timeout_ms / 1000)
    connection.row_factory = sqlite3.Row
    connection.execute('PRAGMA foreign_keys = ON')
    connection.execute(f'PRAGMA busy_timeout = {int(timeout_ms)}')
    return connection


def get_db():
    if 'db' not in g:
        path = Path(current_app.config['DATABASE'])
        if not path.is_file():
            raise APIError(503, 'DATABASE_NOT_INITIALIZED', 'Chạy init-db và seed-demo trước.')
        g.db = connect_database(path, current_app.config['SQLITE_BUSY_TIMEOUT_MS'])
    return g.db


@contextmanager
def write_transaction(connection=None):
    connection = connection if connection is not None else get_db()
    if connection.in_transaction:
        raise RuntimeError('Không mở transaction ghi lồng nhau.')
    connection.execute('BEGIN IMMEDIATE')
    try:
        yield connection
        connection.commit()
    except BaseException:
        connection.rollback()
        raise


def close_db(_error=None):
    connection = g.pop('db', None)
    if connection is not None:
        connection.close()


def init_app(app):
    app.teardown_appcontext(close_db)
