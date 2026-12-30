"""Trusted Guardian: create a "please check this payment" request and answer it.

Delivery is SIMULATED. Nothing here can approve, unlock or block a payment.

Project path: backend/safety/guardian.py
Owner: Member 2 (Workstream B)
"""

import secrets
import sqlite3
from collections.abc import Callable
from datetime import datetime, timezone

from backend.safety.contacts import notifiable_contacts
from backend.safety.guardian_state import (
    GuardianState,
    InvalidGuardianTransition,
    current_state,
    respond,
)


class GuardianError(Exception):
    """A guardian action that is not allowed."""


def _audit(db, user_id: str, action: str, request_id: str):
    db.execute(
        "INSERT INTO audit_events VALUES (?, ?, ?, ?, ?)",
        (secrets.token_urlsafe(16), user_id, action, request_id,
         datetime.now(timezone.utc).isoformat()),
    )


def _load(db: sqlite3.Connection, request_id: str):
    row = db.execute(
        "SELECT g.state, g.created_at, g.amount, g.masked_payee, c.user_id "
        "FROM guardian_requests g JOIN trusted_contacts c USING (contact_id) "
        "WHERE g.request_id = ?",
        (request_id,),
    ).fetchone()
    if row is None:
        raise GuardianError("Request not found")
    state, created_at, amount, payee, user_id = row
    created = datetime.fromisoformat(created_at)
    return GuardianState(state), created, amount, payee, user_id


def create_request(
    db,
    user_id: str,
    contact_id: str,
    assessment: dict,
    payee_vpa: str,
    mask_vpa: Callable[[str], str],
    amount: float | None = None,
) -> str:
    """Ask a trusted contact to check a high-risk payment.

    Returns a long random ID, used as the guardian's private link.
    """
    if assessment["risk_level"] != "RED":
        raise GuardianError("Guardian is offered only for high-risk payments")
    if contact_id not in notifiable_contacts(db, user_id):
        raise GuardianError("Contact is not verified and consented")

    request_id = secrets.token_urlsafe(32)
    with db:
        db.execute(
            "INSERT INTO guardian_requests (request_id, assessment_id, contact_id, "
            "amount, masked_payee, created_at) VALUES (?, ?, ?, ?, ?, ?)",
            (request_id, assessment["assessment_id"], contact_id, amount,
             mask_vpa(payee_vpa), datetime.now(timezone.utc).isoformat()),
        )
        _audit(db, user_id, "GUARDIAN_REQUESTED", request_id)
    return request_id


def view_request(db, request_id: str) -> dict:
    """Everything the guardian page may show, and nothing more."""
    state, created, amount, payee, _ = _load(db, request_id)
    return {
        "state": current_state(state, created).value,
        "amount": amount,
        "masked_payee": payee,
        "advice": "Contact them directly. Do not approve or transfer money "
                  "on their behalf.",
    }


def answer_request(db, request_id: str, action: str) -> str:
    """Record TALK_TO_ME or CANNOT_VERIFY. Returns the new state."""
    state, created, _, _, user_id = _load(db, request_id)
    try:
        new_state = respond(state, GuardianState(action), created)
    except ValueError:
        raise GuardianError("Unknown action") from None
    except InvalidGuardianTransition as error:
        raise GuardianError(str(error)) from None

    with db:
        changed = db.execute(
            "UPDATE guardian_requests SET state = ?, responded_at = ? "
            "WHERE request_id = ? AND state = 'PENDING'",
            (new_state.value, datetime.now(timezone.utc).isoformat(), request_id),
        ).rowcount
        if not changed:  # someone else answered a moment earlier
            raise GuardianError("Request is already closed")
        _audit(db, user_id, f"GUARDIAN_{new_state.value}", request_id)
    return new_state.value
