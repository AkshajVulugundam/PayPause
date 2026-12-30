
"""SQLite foundation. Plain sqlite3, matching the safety modules' signatures."""

import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterator

from fastapi import Request

from backend.core.config import ROOT

MIGRATIONS = ROOT / "migrations"


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def connect(db_path: Path) -> sqlite3.Connection:
    db_path.parent.mkdir(parents=True, exist_ok=True)

    db = sqlite3.connect(
        db_path,
        timeout=10,
        check_same_thread=False,
    )
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys = ON")

    return db


def _execute_script(db: sqlite3.Connection, sql: str) -> None:
    """Execute a SQL script statement by statement inside the caller's transaction."""
    statement = ""

    for character in sql:
        statement += character

        if character == ";" and sqlite3.complete_statement(statement):
            if statement.strip():
                db.execute(statement)

            statement = ""

    if statement.strip():
        if not sqlite3.complete_statement(statement):
            raise sqlite3.OperationalError(
                "Migration contains an incomplete SQL statement"
            )

        db.execute(statement)


def migrate(db_path: Path) -> list[str]:
    """Apply every migrations/*.sql file once, in name order."""
    db_path.parent.mkdir(parents=True, exist_ok=True)

    db = connect(db_path)
    applied = []

    try:
        db.execute("PRAGMA journal_mode = WAL")

        db.execute(
            """
            CREATE TABLE IF NOT EXISTS schema_migrations (
                name TEXT PRIMARY KEY,
                applied_at TEXT NOT NULL
            )
            """
        )

        for script in sorted(MIGRATIONS.glob("*.sql")):
            db.execute("BEGIN IMMEDIATE")

            try:
                already_applied = db.execute(
                    "SELECT 1 FROM schema_migrations WHERE name = ?",
                    (script.name,),
                ).fetchone()

                if already_applied:
                    db.commit()
                    continue

                sql = script.read_text(encoding="utf-8")
                _execute_script(db, sql)

                db.execute(
                    """
                    INSERT INTO schema_migrations (name, applied_at)
                    VALUES (?, ?)
                    """,
                    (script.name, now_iso()),
                )

                db.commit()
                applied.append(script.name)

            except Exception:
                db.rollback()
                raise

        return applied

    finally:
        db.close()


def get_db(request: Request) -> Iterator[sqlite3.Connection]:
    """FastAPI dependency: one connection per request."""
    db = connect(request.app.state.settings.db_path)

    try:
        yield db
    finally:
        db.close()
