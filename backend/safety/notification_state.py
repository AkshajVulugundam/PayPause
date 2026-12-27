from enum import Enum

from backend.safety.override_state import OverrideState, is_paid

class NotificationState(str, Enum):

    NOT_ELIGIBLE = "NOT_ELIGIBLE"
    QUEUED = "QUEUED"
    SENT_TO_PROVIDER = "SENT_TO_PROVIDER"
    DELIVERED = "DELIVERED"
    FAILED = "FAILED"
    RETRIED = "RETRIED"

ALLOWED_TRANSITIONS: dict[NotificationState, frozenset[NotificationState]] = {
    NotificationState.NOT_ELIGIBLE: frozenset({NotificationState.QUEUED}),
    NotificationState.QUEUED: frozenset({NotificationState.SENT_TO_PROVIDER}),
    NotificationState.SENT_TO_PROVIDER: frozenset({
        NotificationState.DELIVERED,
        NotificationState.FAILED,
    }),
    NotificationState.FAILED: frozenset({NotificationState.RETRIED}),
    NotificationState.RETRIED: frozenset({NotificationState.SENT_TO_PROVIDER}),
    NotificationState.DELIVERED: frozenset(),
}

class InvalidNotificationTransition(Exception):
    def transition(
            current: NotificationState, 
            target: NotificationState,
            *,
            payment_state: OverrideState | None = None,
            receipt_id: str | None = None,
            ) -> NotificationState:
        move = f"{current.value} to {target.value}"

        if target not in ALLOWED_TRANSITIONS[current]:
            raise InvalidNotificationTransition(f"Cannot move from {move}")
        
        if target is NotificationState.QUEUED:
            if payment_state is None or not is_paid(payment_state):
                raise InvalidNotificationTransition(
                    f"Cannot move from {move}: payment is not completed"
                )

        if target is NotificationState.DELIVERED and not receipt_id:
            raise InvalidNotificationTransition(
                f"Cannot move from {move}: no delivery receipt"
            )
        return target