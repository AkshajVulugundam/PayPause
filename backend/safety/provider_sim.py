import hashlib
import hmac
import json
import os
import secrets
import sqlite3
import time
from datetime import datetime, timezone

from backend.core.config import load_dotenv
from backend.safety.overrides import apply_provider_result

# Load .env before reading the provider secret.
load_dotenv()

# Keep the provider secret separate from the contact-verification secret.
# The fallback supports isolated tests and local demos.
SECRET = os.environ.get(
    "PAYPAUSE_PROVIDER_SECRET",
    secrets.token_hex(32),
).encode()

# Messages older or newer than this many seconds are refused.
MAX_AGE_SECONDS = 300

RESULTS = ("SUCCESS", "DECLINE", "PENDING")


class BadSignature(Exception):
    """The message is forged, altered or too old. The API returns 401."""


class BadEvent(Exception):
    """The message is signed but its contents are wrong."""


def sign(body: bytes, timestamp: str) -> str:
    """HMAC-SHA256 over the time and the message together."""
    return hmac.new(
        SECRET,
        timestamp.encode() + b"." + body,
        hashlib.sha256,
    ).hexdigest()


def make_event(override_id: str, result: str) -> tuple[bytes, str, str]:
    """What the provider would send: (body, timestamp, signature)."""
    if result not in RESULTS:
        raise BadEvent("Result must be SUCCESS, DECLINE or PENDING")

    body = json.dumps(
        {
            "event_id": secrets.token_urlsafe(16),
            "override_id": override_id,
            "result": result,
        }
    ).encode()

    timestamp = str(int(time.time()))

    return body, timestamp, sign(body, timestamp)


def verify(body: bytes, timestamp: str, signature: str) -> None:
    """Raise BadSignature unless the message is genuine and recent."""
    if not timestamp.isdigit():
        raise BadSignature("Invalid timestamp")

    if abs(time.time() - int(timestamp)) > MAX_AGE_SECONDS:
        raise BadSignature("Message is too old")

    expected = sign(body, timestamp)

    if not hmac.compare_digest(expected.encode(), signature.encode()):
        raise BadSignature("Signature does not match")


def receive_event(
    db: sqlite3.Connection,
    body: bytes,
    timestamp: str,
    signature: str,
) -> dict:
    """Check an incoming event and apply it exactly once."""
    verify(body, timestamp, signature)

    try:
        event = json.loads(body)
        event_id = event["event_id"]
        override_id = event["override_id"]
        result = event["result"]
    except (ValueError, KeyError, TypeError):
        raise BadEvent("Event is not in the expected format") from None

    if result not in RESULTS:
        raise BadEvent("Unknown result")

    with db:
        seen = db.execute(
            "SELECT 1 FROM payment_events WHERE event_id = ?",
            (event_id,),
        ).fetchone()

        if seen:
            return {"duplicate": True, "state": None}

        state = apply_provider_result(db, override_id, result)

        db.execute(
            "INSERT INTO payment_events VALUES (?, ?, ?, ?)",
            (
                event_id,
                override_id,
                result,
                datetime.now(timezone.utc).isoformat(),
            ),
        )

    return {"duplicate": False, "state": state.value}