"""Read side of assessments, and the adapter Member 2's safety code can use.

backend/safety takes a plain sqlite3 connection and an `assessment` dict with
`assessment_id`, `risk_level` and `provider_block` (a real bool).
"""
import json
import sqlite3

from backend.core.db import now_iso
from backend.core.errors import AppError
from backend.core.security import new_id
from backend.engine import explain


def fetch(db: sqlite3.Connection, assessment_id: str, user_id: str | None):
    """Row for this user (user_id=None means any, for staff). Others get 404."""
    row = db.execute(
        "SELECT a.*, o.outcome FROM assessments a LEFT JOIN outcomes o USING (assessment_id) "
        "WHERE a.assessment_id = ?", (assessment_id,)).fetchone()
    if row is None or (user_id is not None and row["user_id"] != user_id):
        raise AppError(404, "Assessment not found")
    return row


def is_blocklisted(db: sqlite3.Connection, vpa: str) -> bool:
    return db.execute("SELECT 1 FROM payee_reputation WHERE payee_vpa = ? "
                      "AND status = 'BLOCKLISTED'", (vpa,)).fetchone() is not None


def assessment_for_safety(db: sqlite3.Connection, assessment_id: str, user_id: str) -> dict:
    """The integration contract. provider_block is re-checked on every call."""
    row = fetch(db, assessment_id, user_id)
    return {
        "assessment_id": row["assessment_id"],
        "user_id": row["user_id"],
        "risk_score": row["risk_score"],
        "risk_level": row["risk_level"],
        "provider_block": bool(row["provider_block"]) or is_blocklisted(db, row["payee_vpa"]),
        "amount": row["amount"],
        "masked_payee": row["payee_masked"],
        "signal_codes": [s["code"] for s in json.loads(row["signals_json"])],
    }


def assessment_record(db: sqlite3.Connection, assessment_id: str) -> dict:
    """The `get_assessment` callable that safety.history expects.

    It includes the FULL payee ID and does not check ownership: pass the result
    only to server code that filters by user and masks, as list_history does.

        list_history(db, functools.partial(assessment_record, db), mask_vpa, user_id=...)
    """
    row = fetch(db, assessment_id, None)
    signals = sorted(json.loads(row["signals_json"]), key=lambda s: -s["points"])
    playbook = row["playbook_id"]
    return {
        "assessment_id": row["assessment_id"],
        "amount": row["amount"],
        "payee_vpa": row["payee_vpa"],
        "risk_score": row["risk_score"],
        "risk_level": row["risk_level"],
        "reasons": [explain.SIGNALS[s["code"]][0] for s in signals],
        "playbook": {"id": playbook, "name": explain.PLAYBOOK_TEXT[playbook][0]} if playbook else None,
    }


def successful_payments(db: sqlite3.Connection, user_id: str) -> list[dict]:
    """This user's completed payments, shaped for safety.baseline.build_baseline."""
    rows = db.execute("SELECT amount, payee_vpa, paid_at FROM payment_history "
                      "WHERE user_id = ? ORDER BY paid_at", (user_id,)).fetchall()
    return [{"amount": r["amount"], "payee_vpa": r["payee_vpa"], "created_at": r["paid_at"]}
            for r in rows]


def add_history(db: sqlite3.Connection, row) -> None:
    """Record a completed SIMULATED payment. Caller wraps this in `with db:`."""
    if row["scenario_id"]:  # simulator runs never change the user's habits
        return
    db.execute("INSERT OR IGNORE INTO payment_history VALUES (?, ?, ?, ?, ?, ?)",
               (new_id(), row["user_id"], row["payee_vpa"], row["amount"], now_iso(),
                row["assessment_id"]))


def record_override_completion(db: sqlite3.Connection, assessment_id: str, user_id: str) -> bool:
    """Member 2 may call this after an override reaches COMPLETED.

    It only copies that fact into the outcome and history tables, after checking
    the overrides table itself. Returns False if there is nothing to record.
    """
    row = fetch(db, assessment_id, user_id)
    done = db.execute("SELECT 1 FROM overrides WHERE assessment_id = ? AND user_id = ? "
                      "AND state = 'COMPLETED'", (assessment_id, user_id)).fetchone()
    if not done:
        return False
    with db:
        db.execute("INSERT OR REPLACE INTO outcomes VALUES (?, 'PROCEEDED', ?)",
                   (assessment_id, now_iso()))
        add_history(db, row)
    return True
