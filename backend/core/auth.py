"""Authentication and role checks. Shared contract: get_current_user()."""
import sqlite3
from dataclasses import dataclass

from fastapi import Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from backend.core.db import get_db, now_iso
from backend.core.errors import AppError
from backend.core.security import hash_password, new_id, read_token

bearer = HTTPBearer(auto_error=False)


@dataclass(frozen=True)
class CurrentUser:
    user_id: str
    username: str
    role: str


def get_current_user(
    request: Request,
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer),
    db: sqlite3.Connection = Depends(get_db),
) -> CurrentUser:
    """Resolve 'Authorization: Bearer <token>'. The role is read from the database."""
    user_id = None
    if credentials:
        user_id = read_token(credentials.credentials, request.app.state.settings.auth_secret)
    row = user_id and db.execute(
        "SELECT user_id, username, role FROM users WHERE user_id = ?", (user_id,)).fetchone()
    if not row:
        raise AppError(401, "Sign in to continue", headers={"WWW-Authenticate": "Bearer"})
    return CurrentUser(row["user_id"], row["username"], row["role"])


def require_role(*roles: str):
    def check(user: CurrentUser = Depends(get_current_user)) -> CurrentUser:
        if user.role not in roles:
            raise AppError(403, "You do not have access to this")
        return user
    return check


def create_user(db: sqlite3.Connection, username: str, password: str, role: str = "user") -> str:
    user_id = new_id()
    try:
        with db:
            db.execute("INSERT INTO users VALUES (?, ?, ?, ?, ?)",
                       (user_id, username.lower(), hash_password(password), role, now_iso()))
    except sqlite3.IntegrityError:
        raise AppError(409, "That username is not available") from None
    return user_id
