import pytest

from backend.api.simulator import SCENARIOS
from backend.core.security import mask_vpa, redact
from backend.engine import explain, fusion, lookalike, nlp
from backend.engine.ml.inference import load_model
from backend.engine.pipeline import analyse
from backend.engine.types import History, PaymentInput, Reputation, Signal, noisy_or


@pytest.mark.parametrize("scenario_id", SCENARIOS)
@pytest.mark.parametrize("use_model", [True, False])
def test_every_scenario_gets_its_expected_level(scenario_id, use_model):
    scenario = SCENARIOS[scenario_id]
    result = analyse(scenario["payment"], scenario["history"], Reputation(),
                     model=load_model() if use_model else None)
    assert result.level in scenario["expected"], (result.score, result.signals)


def test_all_eight_scenarios_exist():
    assert len(SCENARIOS) == 8


@pytest.mark.parametrize("vpa", ["freshmart.st0re@okdemo", "freshrnart.store@okdemo",
                                 "freshmart.sotre@okdemo", "freshmartstore@okdemo"])
def test_lookalikes_are_flagged(vpa):
    codes = [s.code for s in lookalike.check(vpa, {"freshmart.store@okdemo"})]
    assert "LOOKALIKE_PAYEE" in codes


@pytest.mark.parametrize("vpa", ["freshmart.store@okdemo", "someone.else@okdemo", "9876543210@paybank"])
def test_unrelated_ids_are_not_lookalikes(vpa):
    assert not lookalike.check(vpa, {"freshmart.store@okdemo", "9123456780@paybank"})


@pytest.mark.parametrize("message,code", [
    ("Please share your OTP now", "NLP_CREDENTIAL_REQUEST"),
    ("Please share your O.T.P now", "NLP_CREDENTIAL_REQUEST"),
    ("अपना ओटीपी बताएं", "NLP_CREDENTIAL_REQUEST"),
    ("Enter your UPI PIN to receive the money", "NLP_PAY_TO_RECEIVE"),
    ("आप पर गिरफ्तार वारंट है", "NLP_THREAT"),
    ("Install AnyDesk for help", "NLP_REMOTE_ACCESS"),
    ("Kisi ko mat batana", "NLP_SECRECY"),
])
def test_scam_phrases(message, code):
    assert code in {s.code for s in nlp.analyse(message)}


@pytest.mark.parametrize("message", [
    "", "See you at lunch", "Your OTP is 123456. Never share your OTP with anyone.",
    "Do not share your PIN with anybody.",
])
def test_harmless_messages(message):
    assert "NLP_CREDENTIAL_REQUEST" not in {s.code for s in nlp.analyse(message)}


def test_noisy_or_and_classification_boundaries():
    assert noisy_or([]) == 0
    assert noisy_or([50, 50]) == 75
    assert [fusion.classify(s, 30, 70) for s in (0, 29, 30, 69, 70, 100)] == [
        "GREEN", "GREEN", "AMBER", "AMBER", "RED", "RED"]


def test_model_cannot_warn_without_a_reason_or_lower_a_score():
    assert fusion.fuse([], 1.0, 30, 70) == (29, False)
    signals = [Signal("BEH_NEW_PAYEE", "behaviour", 10)]
    assert fusion.fuse(signals, 1.0, 30, 70)[0] < 70
    strong = [Signal("RULE_SCREEN_SHARING", "rules", 80)]
    assert fusion.fuse(strong, 0.0, 30, 70)[0] == 80


def test_reputation_overrides():
    payment, history = PaymentInput(vpa="someone@okdemo", amount=10), History()
    assert analyse(payment, history, Reputation(confirmed_reports=1)).level == "RED"
    blocked = analyse(payment, history, Reputation(status="BLOCKLISTED"))
    assert (blocked.score, blocked.provider_block) == (100, True)


def test_thresholds_are_configurable():
    payment = PaymentInput(vpa="someone@okdemo", amount=10, txn_type="COLLECT")
    assert analyse(payment, History(), Reputation(), amber=30).level == "AMBER"
    assert analyse(payment, History(), Reputation(), amber=50).level == "GREEN"


def test_model_loads_and_missing_model_is_tolerated(tmp_path):
    assert load_model() is not None
    assert load_model(tmp_path / "missing.json") is None


def test_every_signal_and_playbook_has_both_languages():
    for row in list(explain.SIGNALS.values()) + list(explain.PLAYBOOK_TEXT.values()):
        assert len(row) == 4 and all(row)


def test_masking_and_redaction():
    assert mask_vpa("rahul.sharma@okbank") == "ra***@okbank"
    assert mask_vpa("ab@okbank") == "a***@okbank"
    cleaned = redact("call 98765 43210, otp 4821, pay x@okbank")
    assert "43210" not in cleaned and "4821" not in cleaned and "x@okbank" not in cleaned
