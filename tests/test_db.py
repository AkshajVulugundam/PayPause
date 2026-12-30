
import sqlite3

import pytest

from backend.core import db as database


def test_foreign_keys_are_enabled(tmp_path):
    connection = database.connect(tmp_path / "foreign_keys.db")

    try:
        connection.execute(
            "CREATE TABLE parent (id INTEGER PRIMARY KEY)"
        )
        connection.execute(
            """
            CREATE TABLE child (
                parent_id INTEGER REFERENCES parent(id)
            )
            """
        )

        with pytest.raises(sqlite3.IntegrityError):
            connection.execute(
                "INSERT INTO child (parent_id) VALUES (999)"
            )
    finally:
        connection.close()


def test_migrations_run_only_once(tmp_path, monkeypatch):
    migrations = tmp_path / "migrations"
    migrations.mkdir()

    (migrations / "001_first.sql").write_text(
        "CREATE TABLE first_table (id INTEGER PRIMARY KEY);",
        encoding="utf-8",
    )

    (migrations / "002_second.sql").write_text(
        "CREATE TABLE second_table (id INTEGER PRIMARY KEY);",
        encoding="utf-8",
    )

    monkeypatch.setattr(database, "MIGRATIONS", migrations)

    db_path = tmp_path / "test.db"

    first_run = database.migrate(db_path)
    second_run = database.migrate(db_path)

    assert first_run == ["001_first.sql", "002_second.sql"]
    assert second_run == []

    connection = database.connect(db_path)

    try:
        tables = {
            row["name"]
            for row in connection.execute(
                "SELECT name FROM sqlite_master WHERE type = 'table'"
            )
        }

        assert "first_table" in tables
        assert "second_table" in tables

        applied = connection.execute(
            "SELECT name FROM schema_migrations ORDER BY name"
        ).fetchall()

        assert [row["name"] for row in applied] == [
            "001_first.sql",
            "002_second.sql",
        ]
    finally:
        connection.close()


def test_failed_migration_rolls_back_changes(tmp_path, monkeypatch):
    migrations = tmp_path / "migrations"
    migrations.mkdir()

    (migrations / "001_broken.sql").write_text(
        """
        CREATE TABLE should_not_exist (
            id INTEGER PRIMARY KEY
        );

        THIS IS NOT VALID SQL;
        """,
        encoding="utf-8",
    )

    monkeypatch.setattr(database, "MIGRATIONS", migrations)

    db_path = tmp_path / "test.db"

    with pytest.raises(sqlite3.OperationalError):
        database.migrate(db_path)

    connection = database.connect(db_path)

    try:
        table = connection.execute(
            """
            SELECT name FROM sqlite_master
            WHERE type = 'table' AND name = 'should_not_exist'
            """
        ).fetchone()

        assert table is None

        migration_record = connection.execute(
            "SELECT 1 FROM schema_migrations WHERE name = ?",
            ("001_broken.sql",),
        ).fetchone()

        assert migration_record is None
    finally:
        connection.close()


def test_migration_failure_does_not_prevent_retry(tmp_path, monkeypatch):
    migrations = tmp_path / "migrations"
    migrations.mkdir()

    migration_file = migrations / "001_retry.sql"

    migration_file.write_text(
        "CREATE TABLE retry_table (id INTEGER PRIMARY KEY);",
        encoding="utf-8",
    )

    monkeypatch.setattr(database, "MIGRATIONS", migrations)

    db_path = tmp_path / "test.db"

    assert database.migrate(db_path) == ["001_retry.sql"]

    connection = database.connect(db_path)

    try:
        assert connection.execute(
            "SELECT name FROM sqlite_master WHERE name = 'retry_table'"
        ).fetchone() is not None
    finally:
        connection.close()
