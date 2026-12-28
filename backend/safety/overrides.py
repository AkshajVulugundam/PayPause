import secrets
import sqlite3
from datetime import datetime, timedelta, timezone

from backend.safety.override_state import OverrideState as S, is_final, transition

TERMS_VERSION = "2026-12-v1"

DECLARATIONS = {
    "verified_recipient": "I initiated this payment and independently "
                          "verified the recipient.",
    "understood_risk": "I understand the fraud warning and the potential "
                       "risk of proceeding.",
}

# This many requests in 24 hours is flagged for review (proposed number).
REPEAT_LIMIT = 3


class OverrideError(Exception):
    """An override action that is not allowed."""


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _audit(db, user_id: str, action: str, override_id: str):
    db.execute(
        "INSERT INTO audit_events VALUES (?, ?, ?, ?, ?)",
        (secrets.token_urlsafe(16), user_id, action, override_id, _now()),
    )


def check_eligible(assessment: dict) -> None:
    """Raise unless an override may be offered. Missing data means no."""
    if assessment.get("provider_block") is not False:
        raise OverrideError("The payment provider does not allow an override")
    if assessment.get("risk_level") not in ("AMBER", "RED"):
        raise OverrideError("An override applies only after a fraud warning")


def get_state(db: sqlite3.Connection, override_id: str, user_id: str) -> S:
    """Current state of this user's override."""
    row = db.execute(
        "SELECT state FROM overrides WHERE override_id = ? AND user_id = ?",
        (override_id, user_id),
    ).fetchone()
    if row is None:
        raise OverrideError("Override not found")
    return S(row[0])


def _move(db, override_id: str, user_id: str, current: S, target: S) -> S:
    """Change state following the rules, and log it. Does not commit."""
    transition(current, target)
    changed = db.execute(
        "UPDATE overrides SET state = ?, updated_at = ? "
        "WHERE override_id = ? AND state = ?",
        (target.value, _now(), override_id, current.value),
    ).rowcount
    if not changed:
        raise OverrideError("The override changed meanwhile. Please reload")
    _audit(db, user_id, f"OVERRIDE_{target.value}", override_id)
    return target


def start_override(db, user_id: str, assessment: dict) -> str:
    """Open a DRAFT override for one assessment and return its ID."""
    check_eligible(assessment)
    for (state,) in db.execute(
        "SELECT state FROM overrides WHERE assessment_id = ?",
        (assessment["assessment_id"],),
    ):
        if not is_final(S(state)) or S(state) is S.COMPLETED:
            raise OverrideError("This payment already has an override")

    override_id = secrets.token_urlsafe(16)
    with db:
        db.execute(
            "INSERT INTO overrides VALUES (?, ?, ?, 'DRAFT', ?, ?)",
            (override_id, assessment["assessment_id"], user_id, _now(), _now()),
        )
        db.execute(
            "INSERT INTO declarations (override_id, terms_version) VALUES (?, ?)",
            (override_id, TERMS_VERSION),
        )
        _audit(db, user_id, "OVERRIDE_DRAFT", override_id)
    return override_id


def accept_declaration(db, user_id: str, override_id: str, name: str) -> None:
    """Record ONE confirmation. Call once for each checkbox."""
    if name not in DECLARATIONS:
        raise OverrideError("Unknown declaration")
    if get_state(db, override_id, user_id) is not S.DRAFT:
        raise OverrideError("Declarations can only be given on a draft")
    column = f"{name}_at"  # safe: name was checked against DECLARATIONS
    with db:
        db.execute(
            f"UPDATE declarations SET {column} = ? WHERE override_id = ?",
            (_now(), override_id),
        )
        _audit(db, user_id, f"DECLARED_{name.upper()}", override_id)


def record_request(db, user_id: str, override_id: str) -> S:
    """DRAFT to REQUEST_RECORDED, only with both confirmations."""
    current = get_state(db, override_id, user_id)
    row = db.execute(
        "SELECT verified_recipient_at, understood_risk_at FROM declarations "
        "WHERE override_id = ?",
        (override_id,),
    ).fetchone()
    if row is None or not all(row):
        raise OverrideError("Both confirmations are required")
    with db:
        return _move(db, override_id, user_id, current, S.REQUEST_RECORDED)


def confirm_final(db, user_id: str, override_id: str, assessment: dict) -> S:
    """Final verification: hand over to the provider for authorization."""
    check_eligible(assessment)  # checked again in case a block appeared
    current = get_state(db, override_id, user_id)
    stored = db.execute(
        "SELECT assessment_id FROM overrides WHERE override_id = ?",
        (override_id,),
    ).fetchone()[0]
    if stored != assessment["assessment_id"]:
        raise OverrideError("Assessment does not match this override")
    with db:
        return _move(db, override_id, user_id, current, S.AWAITING_AUTHORIZATION)


def cancel_override(db, user_id: str, override_id: str) -> S:
    """The user may cancel any time before the provider's result."""
    current = get_state(db, override_id, user_id)
    with db:
        return _move(db, override_id, user_id, current, S.CANCELLED)


def apply_provider_result(db, override_id: str, result: str) -> S:
    """ONLY for provider_sim.py, after it has checked the signature.

    Does not commit: the caller wraps it in "with db:".
    """
    row = db.execute(
        "SELECT user_id, state FROM overrides WHERE override_id = ?",
        (override_id,),
    ).fetchone()
    if row is None:
        raise OverrideError("Override not found")
    user_id, current = row[0], S(row[1])
    if current is not S.AWAITING_AUTHORIZATION:
        raise OverrideError(f"No result expected while {current.value}")
    if result == "PENDING":
        return current
    targets = {"SUCCESS": S.COMPLETED, "DECLINE": S.DECLINED}
    if result not in targets:
        raise OverrideError("Unknown provider result")
    return _move(db, override_id, user_id, current, targets[result])


def is_repeated(db, user_id: str) -> bool:
    """True if this user has made many override requests in 24 hours."""
    since = (datetime.now(timezone.utc) - timedelta(hours=24)).isoformat()
    count = db.execute(
        "SELECT COUNT(*) FROM overrides WHERE user_id = ? AND created_at >= ?",
        (user_id, since),
    ).fetchone()[0]
    return count >= REPEAT_LIMIT