import sqlite3
from contextlib import closing
from pathlib import Path

from .db import write_transaction


def migration_files():
    return sorted(Path(__file__).with_name('migrations').glob('*.sql'))


def upgrade(connection):
    with write_transaction(connection):
        connection.execute('CREATE TABLE IF NOT EXISTS schema_migrations (name TEXT PRIMARY KEY)')
        applied = {row[0] for row in connection.execute('SELECT name FROM schema_migrations')}
        for migration in migration_files():
            if migration.name in applied:
                continue
            statement = ''
            for line in migration.read_text(encoding='utf-8').splitlines(keepends=True):
                statement += line
                if sqlite3.complete_statement(statement):
                    connection.execute(statement)
                    statement = ''
            if statement.strip():
                raise ValueError(f'Incomplete SQL: {migration.name}')
            connection.execute('INSERT INTO schema_migrations VALUES (?)', (migration.name,))


def database_needs_upgrade(path):
    with closing(sqlite3.connect(Path(path).as_uri() + '?mode=ro', uri=True)) as connection:
        exists = connection.execute(
            "SELECT 1 FROM sqlite_master WHERE name = 'schema_migrations' AND type = 'table'",
        ).fetchone()
        if not exists:
            return True
        applied = {row[0] for row in connection.execute('SELECT name FROM schema_migrations')}
        return any(file.name not in applied for file in migration_files())
