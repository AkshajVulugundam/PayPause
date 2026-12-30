"""Trusted contacts: add, verify, consent, change and revoke.

Verification is SIMULATED: no real SMS or email is sent.

Project path: backend/safety/contacts.py
Owner: Member 2 (Workstream B)
"""

import hashlib
import hmac
import os
import secrets
import sqlite3
from datetime import datetime, timezone

from backend.core.config import load_dotenv

# Load .env before reading the secret.
load_dotenv()

# A configured secret stays consistent across application restarts.
# The fallback keeps isolated tests and local demos working.
SECRET = os.environ.get(
    "PAYPAUSE_SECRET",
    secrets.token_hex(32),
).encode()


class ContactError(Exception):
    """A contact action that is not allowed."""


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _audit(db: sqlite3.Connection, user_id: str, action: str, contact_id: str):
    db.execute(
        "INSERT INTO audit_events VALUES (?, ?, ?, ?, ?)",
        (secrets.token_urlsafe(16), user_id, action, contact_id, _now()),
    )


def _get(db: sqlite3.Connection, user_id: str, contact_id: str):
    """Fetch this user's contact. Revoked or other people's are 'not found'."""
    row = db.execute(
        "SELECT verified_at, consented_at FROM trusted_contacts "
        "WHERE contact_id = ? AND user_id = ? AND revoked_at IS NULL",
        (contact_id, user_id),
    ).fetchone()

    if row is None:
        raise ContactError("Contact not found")

    return row


def verification_code(contact_id: str, destination: str) -> str:
    """The 6-digit code the demo shows in place of a real message."""
    message = f"{contact_id}|{destination}".encode()
    digest = hmac.new(SECRET, message, hashlib.sha256).hexdigest()
    return f"{int(digest, 16) % 1_000_000:06d}"


def add_contact(db, user_id: str, name: str, channel: str, destination: str) -> str:
    """Save a new, unverified contact and return its ID."""
    if channel not in ("SMS", "PUSH", "EMAIL"):
        raise ContactError("Channel must be SMS, PUSH or EMAIL")

    if not name.strip() or not destination.strip():
        raise ContactError("Name and destination are required")

    contact_id = secrets.token_urlsafe(16)

    with db:
        db.execute(
            "INSERT INTO trusted_contacts (contact_id, user_id, name, channel, "
            "destination, created_at) VALUES (?, ?, ?, ?, ?, ?)",
            (
                contact_id,
                user_id,
                name.strip(),
                channel,
                destination.strip(),
                _now(),
            ),
        )

        _audit(db, user_id, "CONTACT_ADDED", contact_id)

    return contact_id


def verify_contact(db, user_id: str, contact_id: str, code: str) -> None:
    """Mark the contact verified if the code matches."""
    _get(db, user_id, contact_id)

    destination = db.execute(
        "SELECT destination FROM trusted_contacts WHERE contact_id = ?",
        (contact_id,),
    ).fetchone()[0]

    expected = verification_code(contact_id, destination)

    if not hmac.compare_digest(expected.encode(), code.encode()):
        raise ContactError("Wrong verification code")

    with db:
        db.execute(
            "UPDATE trusted_contacts SET verified_at = ? WHERE contact_id = ?",
            (_now(), contact_id),
        )

        _audit(db, user_id, "CONTACT_VERIFIED", contact_id)


def record_consent(db, user_id: str, contact_id: str) -> None:
    """Record that a verified contact agreed to receive messages."""
    verified_at, _ = _get(db, user_id, contact_id)

    if verified_at is None:
        raise ContactError("Verify the contact before recording consent")

    with db:
        db.execute(
            "UPDATE trusted_contacts SET consented_at = ? WHERE contact_id = ?",
            (_now(), contact_id),
        )

        _audit(db, user_id, "CONTACT_CONSENTED", contact_id)


def change_destination(db, user_id: str, contact_id: str, destination: str) -> None:
    """A new number or email must be verified and consented again."""
    _get(db, user_id, contact_id)

    if not destination.strip():
        raise ContactError("Destination is required")

    with db:
        db.execute(
            "UPDATE trusted_contacts SET destination = ?, verified_at = NULL, "
            "consented_at = NULL WHERE contact_id = ?",
            (destination.strip(), contact_id),
        )

        _audit(db, user_id, "CONTACT_CHANGED", contact_id)


def revoke_contact(db, user_id: str, contact_id: str) -> None:
    """Remove a contact. Takes effect immediately."""
    _get(db, user_id, contact_id)

    with db:
        db.execute(
            "UPDATE trusted_contacts SET revoked_at = ? WHERE contact_id = ?",
            (_now(), contact_id),
        )

        db.execute(
            "UPDATE guardian_requests SET state = 'EXPIRED' "
            "WHERE contact_id = ? AND state = 'PENDING'",
            (contact_id,),
        )

        _audit(db, user_id, "CONTACT_REVOKED", contact_id)


def notifiable_contacts(db, user_id: str) -> list[str]:
    """The only contact IDs that may ever be sent a message."""
    rows = db.execute(
        "SELECT contact_id FROM trusted_contacts WHERE user_id = ? "
        "AND verified_at IS NOT NULL AND consented_at IS NOT NULL "
        "AND revoked_at IS NULL",
        (user_id,),
    ).fetchall()

    return [row[0] for row in rows]


def list_contacts(db, user_id: str) -> list[dict]:
    """This user's current contacts, for the settings screen."""
    rows = db.execute(
        "SELECT contact_id, name, channel, destination, verified_at, consented_at "
        "FROM trusted_contacts WHERE user_id = ? AND revoked_at IS NULL "
        "ORDER BY created_at",
        (user_id,),
    ).fetchall()

    return [
        {
            "contact_id": r[0],
            "name": r[1],
            "channel": r[2],
            "destination_end": r[3][-4:],
            "verified": r[4] is not None,
            "consented": r[5] is not None,
        }
        for r in rows
    ]


def recent_changes(db, user_id: str, limit: int = 5) -> list[dict]:
    """Change alerts: the latest changes to this user's trusted contacts."""
    rows = db.execute(
        "SELECT a.action, c.name, a.created_at FROM audit_events a "
        "JOIN trusted_contacts c ON c.contact_id = a.subject_id "
        "WHERE a.user_id = ? AND a.action LIKE 'CONTACT_%' "
        "ORDER BY a.created_at DESC LIMIT ?",
        (user_id, limit),
    ).fetchall()

    return [
        {
            "action": r[0],
            "name": r[1],
            "created_at": r[2],
        }
        for r in rows
    ]