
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


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _audit(db, user_id: str, action: str, request_id: str):
    db.execute(
        "INSERT INTO audit_events VALUES (?, ?, ?, ?, ?)",
        (
            secrets.token_urlsafe(16),
            user_id,
            action,
            request_id,
            _now().isoformat(),
        ),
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

    try:
        created = datetime.fromisoformat(created_at)
    except (TypeError, ValueError):
        raise GuardianError("Invalid request creation timestamp") from None

    if created.tzinfo is None:
        created = created.replace(tzinfo=timezone.utc)

    return GuardianState(state), created, amount, payee, user_id


def _expire_if_needed(
    db: sqlite3.Connection,
    request_id: str,
    state: GuardianState,
    created: datetime,
    user_id: str,
) -> GuardianState:
    """Persist expiration when a pending request has passed its lifetime."""

    effective_state = current_state(state, created)

    if state is not GuardianState.PENDING:
        return state

    if effective_state is not GuardianState.EXPIRED:
        return state

    with db:
        changed = db.execute(
            "UPDATE guardian_requests SET state = ? "
            "WHERE request_id = ? AND state = ?",
            (
                GuardianState.EXPIRED.value,
                request_id,
                GuardianState.PENDING.value,
            ),
        ).rowcount

        if changed:
            _audit(db, user_id, "GUARDIAN_EXPIRED", request_id)
            return GuardianState.EXPIRED

    # Another operation may have changed the request concurrently.
    latest_state, latest_created, _, _, _ = _load(db, request_id)

    return current_state(latest_state, latest_created)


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
            (
                request_id,
                assessment["assessment_id"],
                contact_id,
                amount,
                mask_vpa(payee_vpa),
                _now().isoformat(),
            ),
        )

        _audit(db, user_id, "GUARDIAN_REQUESTED", request_id)

    return request_id


def view_request(db, request_id: str) -> dict:
    """Everything the guardian page may show, and nothing more."""

    state, created, amount, payee, user_id = _load(db, request_id)

    state = _expire_if_needed(
        db,
        request_id,
        state,
        created,
        user_id,
    )

    return {
        "state": state.value,
        "amount": amount,
        "masked_payee": payee,
        "advice": (
            "Contact them directly. Do not approve or transfer money "
            "on their behalf."
        ),
    }


def answer_request(db, request_id: str, action: str) -> str:
    """Record TALK_TO_ME or CANNOT_VERIFY. Returns the new state."""

    state, created, _, _, user_id = _load(db, request_id)

    state = _expire_if_needed(
        db,
        request_id,
        state,
        created,
        user_id,
    )

    try:
        action_state = GuardianState(action)
    except ValueError:
        raise GuardianError("Unknown action") from None

    try:
        new_state = respond(state, action_state, created)

    except InvalidGuardianTransition as error:
        raise GuardianError(str(error)) from None

    with db:
        changed = db.execute(
            "UPDATE guardian_requests SET state = ?, responded_at = ? "
            "WHERE request_id = ? AND state = 'PENDING'",
            (
                new_state.value,
                _now().isoformat(),
                request_id,
            ),
        ).rowcount

        if not changed:
            raise GuardianError("Request is already closed")

        _audit(db, user_id, f"GUARDIAN_{new_state.value}", request_id)

    return new_state.value
