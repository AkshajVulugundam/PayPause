"""Checks that Member 1's output works with Member 2's code, without changing it."""
from functools import partial

import pytest

from backend.core.assessments import (assessment_for_safety, assessment_record,
                                      record_override_completion, successful_payments)
from backend.core.security import mask_vpa
from backend.safety import baseline, history, overrides
from backend.safety.provider_sim import make_event, receive_event


def make(client, headers, **body):
    result = client.post("/v1/assess", headers=headers, json={
        "payee_vpa": "new.person@okdemo", "amount": 500, **body}).json()
    me = client.get("/v1/auth/me", headers=headers).json()
    return result, me["user_id"]


def test_contract_shape_is_accepted_by_override_rules(client, user, db):
    result, user_id = make(client, user, txn_type="COLLECT")
    contract = assessment_for_safety(db, result["assessment_id"], user_id)
    assert contract["provider_block"] is False
    overrides.check_eligible(contract)


def test_provider_block_is_not_eligible(client, user, db, login):
    client.put("/v1/reputation", headers=login("root", "admin"),
               json={"payee_vpa": "new.person@okdemo", "status": "BLOCKLISTED"})
    result, user_id = make(client, user)
    with pytest.raises(overrides.OverrideError):
        overrides.check_eligible(assessment_for_safety(db, result["assessment_id"], user_id))


def test_completed_override_is_recorded_once(client, user, db):
    result, user_id = make(client, user, txn_type="COLLECT")
    assessment_id = result["assessment_id"]
    contract = assessment_for_safety(db, assessment_id, user_id)
    assert record_override_completion(db, assessment_id, user_id) is False
    override_id = overrides.start_override(db, user_id, contract)
    for name in overrides.DECLARATIONS:
        overrides.accept_declaration(db, user_id, override_id, name)
    overrides.record_request(db, user_id, override_id)
    overrides.confirm_final(db, user_id, override_id, contract)
    receive_event(db, *make_event(override_id, "SUCCESS"))
    assert record_override_completion(db, assessment_id, user_id) is True
    assert record_override_completion(db, assessment_id, user_id) is True
    assert db.execute("SELECT COUNT(*) FROM payment_history").fetchone()[0] == 1


def test_history_module_accepts_our_repository_function(client, user, db):
    pytest.importorskip("reportlab")
    result, user_id = make(client, user, txn_type="COLLECT")
    overrides.start_override(db, user_id, assessment_for_safety(db, result["assessment_id"], user_id))
    records = history.list_history(db, partial(assessment_record, db), mask_vpa, user_id=user_id)
    assert records[0]["masked_payee"] == "ne***@okdemo" and records[0]["reasons"]
    assert "new.person" not in history.to_csv(records)
    assert history.to_pdf(records).startswith(b"%PDF")


def test_baseline_module_accepts_our_history(client, user, db):
    result, user_id = make(client, user)
    client.post(f"/v1/assessments/{result['assessment_id']}/outcome", headers=user,
                json={"outcome": "PROCEEDED"})
    summary = baseline.build_baseline(successful_payments(db, user_id))
    assert summary["payment_count"] == 1 and summary["known_payees"] == {"new.person@okdemo"}
