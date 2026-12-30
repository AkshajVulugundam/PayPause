"""Passwords, signed bearer tokens, opaque IDs and masking. Standard library only."""
import base64
import hashlib
import hmac
import json
import re
import secrets
import time

_SCRYPT = {"n": 2**14, "r": 8, "p": 1}


def new_id() -> str:
    """Opaque, unguessable ID (same scheme as the safety modules)."""
    return secrets.token_urlsafe(16)


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    digest = hashlib.scrypt(password.encode(), salt=salt, **_SCRYPT)
    return f"scrypt${salt.hex()}${digest.hex()}"


def verify_password(password: str, stored: str) -> bool:
    try:
        scheme, salt, digest = stored.split("$")
        if scheme != "scrypt":
            return False
        actual = hashlib.scrypt(password.encode(), salt=bytes.fromhex(salt), **_SCRYPT)
        return hmac.compare_digest(actual, bytes.fromhex(digest))
    except (ValueError, TypeError):
        return False


def _b64(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode()


def _unb64(text: str) -> bytes:
    return base64.urlsafe_b64decode(text + "=" * (-len(text) % 4))


def _signature(payload: str, secret: str) -> str:
    return _b64(hmac.new(secret.encode(), payload.encode(), hashlib.sha256).digest())


def create_token(user_id: str, secret: str, ttl_seconds: int) -> str:
    payload = _b64(json.dumps({"sub": user_id, "exp": int(time.time()) + ttl_seconds}).encode())
    return f"{payload}.{_signature(payload, secret)}"


def read_token(token: str, secret: str) -> str | None:
    """Return the user ID, or None if forged, malformed or expired."""
    try:
        payload, signature = token.split(".")
        if not hmac.compare_digest(signature.encode(), _signature(payload, secret).encode()):
            return None
        claims = json.loads(_unb64(payload))
        return claims["sub"] if claims["exp"] > time.time() else None
    except (ValueError, KeyError, TypeError):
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
