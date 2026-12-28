from datetime import datetime, timedelta, timezone
from enum import Enum

REQUEST_LIFETIME = timedelta(minutes=10)

class GuardianState (str, Enum):
    PENDING = "PENDING"
    TALK_TO_ME = "TALK_TO_ME"
    CANNOT_VERIFY = "CANNOT_VERIFY"
    EXPIRED = "EXPIRED"

GUARDIAN_ACTIONS = frozenset ({
    GuardianState.TALK_TO_ME,
    GuardianState.CANNOT_VERIFY,
})

class InvalidGuardianTransition(Exception):
    """Raised when code tries to make a move that is not allowed."""

def is_expired(created_at: datetime, now: datetime | None = None) -> bool:
    now = now or datetime.now(timezone.utc)
    return now >= created_at + REQUEST_LIFETIME

def current_state(
    stored: GuardianState,
    created_at: datetime,
    now: datetime | None = None,
) -> GuardianState:
    if stored is GuardianState.PENDING and is_expired(created_at, now):
        return GuardianState.EXPIRED
    return stored

def respond (
        stored: GuardianState,
        action: GuardianState,
        created_at: datetime,
        now: datetime|None = None,
) -> GuardianState:
    if action not in GUARDIAN_ACTIONS:
        raise InvalidGuardianTransition(f"{action.value} is not a guardian action")

    state = current_state(stored, created_at, now)
    if state is not GuardianState.PENDING:
        raise InvalidGuardianTransition(f"Request is already {state.value}")

    return action
