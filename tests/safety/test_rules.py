"""State machines, expiry and signed messages. Owner: Member 2."""
import time
from datetime import datetime, timedelta, timezone

import pytest

from backend.safety import provider_sim
from backend.safety.guardian_state import GuardianState as G
from backend.safety.guardian_state import InvalidGuardianTransition, respond
from backend.safety.notification_state import InvalidNotificationTransition
from backend.safety.notification_state import NotificationState as N
from backend.safety.notification_state import transition as notify
from backend.safety.override_state import InvalidOverrideTransition
from backend.safety.override_state import OverrideState as S
from backend.safety.override_state import is_paid, transition


def test_override_happy_path():
    state = S.DRAFT
    for target in (S.REQUEST_RECORDED, S.AWAITING_AUTHORIZATION, S.COMPLETED):
        state = transition(state, target)
    assert is_paid(state)


@pytest.mark.parametrize("current,target", [
    (S.DRAFT, S.COMPLETED),
    (S.REQUEST_RECORDED, S.COMPLETED),
    (S.COMPLETED, S.CANCELLED),
    (S.DECLINED, S.AWAITING_AUTHORIZATION),
])
def test_override_illegal_moves(current, target):
    with pytest.raises(InvalidOverrideTransition):
        transition(current, target)


@pytest.mark.parametrize("state", [s for s in S if s is not S.COMPLETED])
def test_no_notification_before_payment(state):
    with pytest.raises(InvalidNotificationTransition):
        notify(N.NOT_ELIGIBLE, N.QUEUED, payment_state=state)


def test_delivered_needs_a_receipt():
    with pytest.raises(InvalidNotificationTransition):
        notify(N.SENT_TO_PROVIDER, N.DELIVERED)
    assert notify(N.SENT_TO_PROVIDER, N.DELIVERED, receipt_id="SIM-1") is N.DELIVERED


def test_guardian_has_no_ok_and_expires():
    now = datetime.now(timezone.utc)
    assert respond(G.PENDING, G.TALK_TO_ME, now) is G.TALK_TO_ME
    with pytest.raises(InvalidGuardianTransition):
        respond(G.PENDING, G.EXPIRED, now)
    with pytest.raises(InvalidGuardianTransition):
        respond(G.PENDING, G.TALK_TO_ME, now - timedelta(minutes=10))
    assert "OK" not in [s.value for s in G]


def test_provider_signature():
    body, stamp, signature = provider_sim.make_event("o1", "SUCCESS")
    provider_sim.verify(body, stamp, signature)
    with pytest.raises(provider_sim.BadSignature):
        provider_sim.verify(body.replace(b"SUCCESS", b"DECLINE"), stamp, signature)
    old = str(int(time.time()) - 600)
    with pytest.raises(provider_sim.BadSignature):
        provider_sim.verify(body, old, provider_sim.sign(body, old))
