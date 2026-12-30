import sqlite3

from fastapi import APIRouter, Depends, Request

from backend.core.auth import CurrentUser, create_user, get_current_user
from backend.core.db import get_db
from backend.core.errors import AppError
from backend.core.schemas import Credentials
from backend.core.security import create_token, hash_password, verify_password

router = APIRouter(prefix="/v1/auth", tags=["auth"])
_DUMMY_HASH = hash_password("timing-equaliser")


def _limit(request: Request) -> None:
    host = request.client.host if request.client else "unknown"
    request.app.state.limiter.check(f"login:{host}", request.app.state.settings.rate_limit_login)


def _session(request: Request, user_id: str, username: str, role: str) -> dict:
    settings = request.app.state.settings
    return {"access_token": create_token(user_id, settings.auth_secret, settings.token_ttl_seconds),
            "token_type": "bearer", "expires_in": settings.token_ttl_seconds,
            "user": {"user_id": user_id, "username": username, "role": role}}


@router.post("/register", status_code=201)
def register(body: Credentials, request: Request, db: sqlite3.Connection = Depends(get_db)):
    _limit(request)
    user_id = create_user(db, body.username, body.password)  # role is always 'user'
    return _session(request, user_id, body.username.lower(), "user")


@router.post("/login")
def login(body: Credentials, request: Request, db: sqlite3.Connection = Depends(get_db)):
    _limit(request)
    row = db.execute("SELECT * FROM users WHERE username = ?", (body.username.lower(),)).fetchone()
    ok = verify_password(body.password, row["password_hash"] if row else _DUMMY_HASH)
    if not (row and ok):
        raise AppError(401, "Wrong username or password")
    return _session(request, row["user_id"], row["username"], row["role"])


@router.get("/me")
def me(user: CurrentUser = Depends(get_current_user)):
    return {"user_id": user.user_id, "username": user.username, "role": user.role}
