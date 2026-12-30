import hmac
import secrets
import sqlite3
import time
from datetime import datetime, timezone

from backend.safety.contacts import notifiable_contacts
from backend.safety.notification_state import NotificationState as N, transition
from backend.safety.override_state import OverrideState
from backend.safety.provider_sim import sign

MESSAGE = (
    "A person who selected you as a trusted contact has completed an "
    "emergency payment. Please contact them directly if you are concerned."
)

MAX_RETRIES = 3 # proposed number
MAX_RECEIPT_AGE_SECONDS = 300  # 5 minutes

class NotificationError(Exception):
    """A notification action that is not allowed."""


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _audit(db, user_id: str, action: str, notification_id: str):
    db.execute(
        "INSERT INTO audit_events VALUES (?, ?, ?, ?, ?)",
        (secrets.token_urlsafe(16), user_id, action, notification_id, _now()),
    )


def _load(db: sqlite3.Connection, notification_id: str):
    row = db.execute(
        "SELECT n.state, n.contact_id, o.user_id FROM notifications n "
        "JOIN overrides o USING (override_id) WHERE n.notification_id = ?",
        (notification_id,),
    ).fetchone()
    if row is None:
        raise NotificationError("Notification not found")
    return N(row[0]), row[1], row[2]


def _save(db, notification_id, user_id, current, target, receipt_id=None):
    with db:
        changed = db.execute(
            "UPDATE notifications SET state = ?, receipt_id = ?, updated_at = ? "
            "WHERE notification_id = ? AND state = ?",
            (target.value, receipt_id, _now(), notification_id, current.value),
        ).rowcount
        if not changed:
            raise NotificationError("The notification changed meanwhile")
        _audit(db, user_id, f"NOTIFICATION_{target.value}", notification_id)


def queue_for_override(db, override_id: str) -> list[str]:
    """Queue one message per allowed contact. Safe to call twice."""
    row = db.execute(
        "SELECT user_id, state FROM overrides WHERE override_id = ?",
        (override_id,),
    ).fetchone()
    if row is None:
        raise NotificationError("Override not found")
    user_id, payment_state = row[0], OverrideState(row[1])
    # Raises unless the payment is COMPLETED.
    queued = transition(N.NOT_ELIGIBLE, N.QUEUED, payment_state=payment_state)

    created = []
    with db:
        for contact_id in notifiable_contacts(db, user_id):
            notification_id = secrets.token_urlsafe(16)
            added = db.execute(
                "INSERT OR IGNORE INTO notifications VALUES (?, ?, ?, ?, NULL, ?)",
                (notification_id, override_id, contact_id, queued.value, _now()),
            ).rowcount
            if added:
                _audit(db, user_id, "NOTIFICATION_QUEUED", notification_id)
                created.append(notification_id)
    return created


def send(db, notification_id: str) -> str:
    """SIMULATED hand-over to the provider. Returns the message text."""
    current, contact_id, user_id = _load(db, notification_id)
    # Checked again: the contact may have been removed since queuing.
    if contact_id not in notifiable_contacts(db, user_id):
        raise NotificationError("Contact may no longer be messaged")
    target = transition(current, N.SENT_TO_PROVIDER)
    _save(db, notification_id, user_id, current, target)
    return MESSAGE


def make_receipt(notification_id: str, delivered: bool) -> dict:
    """What the simulated provider reports back, signed."""
    receipt_id = f"SIM-{secrets.token_urlsafe(8)}"
    status = "DELIVERED" if delivered else "FAILED"
    timestamp = str(int(time.time()))
    body = f"{notification_id}|{receipt_id}|{status}".encode()
    return {
        "notification_id": notification_id,
        "receipt_id": receipt_id,
        "status": status,
        "timestamp": timestamp,
        "signature": sign(body, timestamp),
    }


def apply_receipt(db, receipt: dict) -> str:
    """Accept only a genuine and recent receipt."""

    timestamp = receipt.get("timestamp")

    # Check that the timestamp is a valid number.
    if not isinstance(timestamp, str) or not timestamp.isdigit():
        raise NotificationError("Receipt timestamp is invalid")

    # Reject receipts older than 5 minutes or too far in the future.
    if abs(time.time() - int(timestamp)) > MAX_RECEIPT_AGE_SECONDS:
        raise NotificationError("Receipt is too old")

    body = "|".join(
        (receipt["notification_id"], receipt["receipt_id"], receipt["status"])
    ).encode()
    expected = sign(body, receipt["timestamp"])
    if not hmac.compare_digest(expected.encode(), receipt["signature"].encode()):
        raise NotificationError("Receipt signature does not match")

    current, _, user_id = _load(db, receipt["notification_id"])
    receipt_id = receipt["receipt_id"]
    target = transition(current, N(receipt["status"]), receipt_id=receipt_id)
    _save(db, receipt["notification_id"], user_id, current, target, receipt_id)
    return target.value


def retry(db, notification_id: str) -> str:
    """Try a failed message again, up to MAX_RETRIES times."""
    current, _, user_id = _load(db, notification_id)
    tries = db.execute(
        "SELECT COUNT(*) FROM audit_events "
        "WHERE subject_id = ? AND action = 'NOTIFICATION_RETRIED'",
        (notification_id,),
    ).fetchone()[0]
    if tries >= MAX_RETRIES:
        raise NotificationError("Retry limit reached")
    target = transition(current, N.RETRIED)
    _save(db, notification_id, user_id, current, target)
    return send(db, notification_id)


def list_for_user(db, user_id: str) -> list[dict]:
    """Statuses for the user's screen."""
    rows = db.execute(
        "SELECT n.notification_id, c.name, c.channel, n.state, n.updated_at "
        "FROM notifications n JOIN overrides o USING (override_id) "
        "JOIN trusted_contacts c ON c.contact_id = n.contact_id "
        "WHERE o.user_id = ? ORDER BY n.updated_at DESC",
        (user_id,),
    ).fetchall()
    keys = ("notification_id", "name", "channel", "state", "updated_at")
    return [dict(zip(keys, row), simulated=True) for row in rows]