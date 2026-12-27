from enum import Enum

class OverrideState (str, Enum):
    DRAFT = "DRAFT"
    REQUEST_RECORDED = "REQUEST_RECORDED"
    AWAITING_AUTHORIZATION = "AWAITING_AUTHORIZATION"
    COMPLETED = "COMPLETED"
    DECLINED = "DECLINED"
    EXPIRED = "EXPIRED"
    CANCELLED = "CANCELLED"

ALLOWED_TRANSITIONS: dict[OverrideState, frozenset[OverrideState]] = {
    OverrideState.DRAFT: frozenset({
        OverrideState.REQUEST_RECORDED,
        OverrideState.CANCELLED,
    }),
    OverrideState.REQUEST_RECORDED: frozenset({
        OverrideState.AWAITING_AUTHORIZATION,
        OverrideState.CANCELLED,
    }),
    OverrideState.AWAITING_AUTHORIZATION: frozenset({
        OverrideState.COMPLETED,
        OverrideState.DECLINED,
        OverrideState.EXPIRED,
        OverrideState.CANCELLED,
    }),
    OverrideState.COMPLETED: frozenset(),
    OverrideState.DECLINED: frozenset(),
    OverrideState.EXPIRED: frozenset(),
    OverrideState.CANCELLED: frozenset(),
}

class InvalidOverrideTransition(Exception):
    def __init__(self, current:OverrideState, target: OverrideState):
        self.current = current
        self.target = target
        super().__init__(
            f"Override cannot move from {current.value} to {target.value}"
        )

def can_transition(current: OverrideState, target: OverrideState) -> bool:
    return target in ALLOWED_TRANSITIONS[current]

def transition(current: OverrideState, target:OverrideState) -> OverrideState:
    if not can_transition(current, target):
        raise InvalidOverrideTransition(current, target)
    return target

def is_final(state:OverrideState) -> bool:
    return not ALLOWED_TRANSITIONS[state]

def is_paid(state:OverrideState) -> bool:
    return state is OverrideState.COMPLETED