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
    db = sqlite3.connect(db_path, timeout=10, check_same_thread=False)
    db.row_factory = sqlite3.Row  # rows still unpack like tuples
    db.execute("PRAGMA foreign_keys = ON")
    return db


def migrate(db_path: Path) -> list[str]:
    """Apply every migrations/*.sql file once, in name order."""
    db_path.parent.mkdir(parents=True, exist_ok=True)
    db = connect(db_path)
    applied = []
    try:
        db.execute("PRAGMA journal_mode = WAL")
        db.execute(
            "CREATE TABLE IF NOT EXISTS schema_migrations "
            "(name TEXT PRIMARY KEY, applied_at TEXT NOT NULL)"
        )
        done = {row[0] for row in db.execute("SELECT name FROM schema_migrations")}
        for script in sorted(MIGRATIONS.glob("*.sql")):
            if script.name in done:
                continue
            db.executescript(script.read_text(encoding="utf-8"))
            with db:
                db.execute("INSERT OR IGNORE INTO schema_migrations VALUES (?, ?)",
                           (script.name, now_iso()))
            applied.append(script.name)
    finally:
        db.close()
    return applied


def get_db(request: Request) -> Iterator[sqlite3.Connection]:
    """FastAPI dependency: one connection per request."""
    db = connect(request.app.state.settings.db_path)
    try:
        yield db
    finally:
        db.close()
