
"""Passwords, signed bearer tokens, opaque IDs and masking. Standard library only."""

import base64
import hashlib
import hmac
import json
import re
import secrets
import time

_SCRYPT = {"n": 2**14, "r": 8, "p": 1}
_SALT_BYTES = 16
_DIGEST_BYTES = 64


def new_id() -> str:
    """Opaque, unguessable ID (same scheme as the safety modules)."""
    return secrets.token_urlsafe(16)


def hash_password(password: str) -> str:
    if not isinstance(password, str):
        raise TypeError("Password must be a string")

    salt = secrets.token_bytes(_SALT_BYTES)
    digest = hashlib.scrypt(
        password.encode(),
        salt=salt,
        dklen=_DIGEST_BYTES,
        **_SCRYPT,
    )
    return f"scrypt${salt.hex()}${digest.hex()}"


def verify_password(password: str, stored: str) -> bool:
    """Safely verify a password against a stored scrypt hash."""
    if not isinstance(password, str) or not isinstance(stored, str):
        return False

    try:
        parts = stored.split("$")

        if len(parts) != 3:
            return False

        scheme, salt_hex, digest_hex = parts

        if scheme != "scrypt":
            return False

        salt = bytes.fromhex(salt_hex)
        expected = bytes.fromhex(digest_hex)

        if len(salt) != _SALT_BYTES or len(expected) != _DIGEST_BYTES:
            return False

        actual = hashlib.scrypt(
            password.encode(),
            salt=salt,
            dklen=_DIGEST_BYTES,
            **_SCRYPT,
        )

        return hmac.compare_digest(actual, expected)

    except (ValueError, TypeError, OverflowError):
        return False


def _b64(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def _unb64(text: str) -> bytes:
    """Decode URL-safe Base64 while rejecting invalid characters."""
    if not isinstance(text, str) or not text:
        raise ValueError("Invalid Base64 input")

    padded = text + "=" * (-len(text) % 4)

    return base64.b64decode(
        padded.encode("ascii"),
        altchars=b"-_",
        validate=True,
    )


def _signature(payload: str, secret: str) -> str:
    return _b64(
        hmac.new(
            secret.encode(),
            payload.encode(),
            hashlib.sha256,
        ).digest()
    )


def create_token(user_id: str, secret: str, ttl_seconds: int) -> str:
    """Create a signed bearer token with an expiration time."""
    if not isinstance(user_id, str) or not user_id.strip():
        raise ValueError("User ID must be a non-empty string")

    if not isinstance(secret, str) or not secret:
        raise ValueError("Signing secret is required")

    # Negative and zero lifetimes are allowed so already-expired
    # tokens can be generated and correctly rejected by read_token().
    if not isinstance(ttl_seconds, int) or isinstance(ttl_seconds, bool):
        raise ValueError("Token lifetime must be an integer")

    payload = _b64(
        json.dumps(
            {
                "sub": user_id,
                "exp": int(time.time()) + ttl_seconds,
            },
            separators=(",", ":"),
        ).encode("utf-8")
    )

    return f"{payload}.{_signature(payload, secret)}"


def read_token(token: str, secret: str) -> str | None:
    """Return the user ID, or None if forged, malformed or expired."""
    if not isinstance(token, str) or not isinstance(secret, str) or not secret:
        return None

    try:
        parts = token.split(".")

        if len(parts) != 2:
            return None

        payload, signature = parts

        if not payload or not signature:
            return None

        expected_signature = _signature(payload, secret)

        if not hmac.compare_digest(
            signature.encode("ascii"),
            expected_signature.encode("ascii"),
        ):
            return None

        claims = json.loads(_unb64(payload).decode("utf-8"))

        if not isinstance(claims, dict):
            return None

        user_id = claims.get("sub")
        expiry = claims.get("exp")

        if not isinstance(user_id, str) or not user_id.strip():
            return None

        if not isinstance(expiry, int) or isinstance(expiry, bool):
            return None

        if expiry <= time.time():
            return None

        return user_id

    except (
        ValueError,
        KeyError,
        TypeError,
        UnicodeDecodeError,
        OverflowError,
    ):
        return None


def mask_vpa(vpa: str) -> str:
    """'rahul.sharma@okbank' -> 'ra***@okbank'. Safe to show and to log."""
    name, at, handle = (vpa or "").strip().partition("@")
    keep = 2 if len(name) > 3 else 1
    return f"{name[:keep]}***{at}{handle}" if name else "***"


def redact(text: str) -> str:
    """Remove emails/UPI IDs and digit runs (OTP, phone, account numbers)."""
    text = re.sub(r"[\w.\-+]+@[\w.\-]+", "[id]", text or "")
    return re.sub(r"\d(?:[\s\-]?\d){3,}", "[number]", text)
