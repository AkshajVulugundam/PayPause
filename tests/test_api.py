from dataclasses import replace

from fastapi.testclient import TestClient

from backend.main import create_app

PAYMENT = {"payee_vpa": "new.person@okdemo", "amount": 500}
COLLECT = {**PAYMENT, "txn_type": "COLLECT"}


def assess(client, headers, **changes):
    response = client.post("/v1/assess", json={**PAYMENT, **changes}, headers=headers)
    assert response.status_code == 201, response.text
    return response.json()


def outcome(client, headers, assessment, value="PROCEEDED", **extra):
    return client.post(f"/v1/assessments/{assessment['assessment_id']}/outcome",
                       json={"outcome": value, **extra}, headers=headers)


def test_authentication_is_required_and_errors_are_consistent(client):
    for response in (client.post("/v1/assess", json=PAYMENT),
                     client.get("/v1/ops/summary"),
                     client.get("/v1/auth/me", headers={"Authorization": "Bearer forged.token"})):
        assert response.status_code == 401
        assert set(response.json()["error"]) == {"code", "message", "details"}


def test_register_login_and_no_self_promotion(client):
    body = {"username": "Bob", "password": "long-enough-1"}
    assert client.post("/v1/auth/register", json={**body, "role": "admin"}).status_code == 422
    assert client.post("/v1/auth/register", json=body).json()["user"]["role"] == "user"
    assert client.post("/v1/auth/register", json=body).status_code == 409
    assert client.post("/v1/auth/login", json={**body, "password": "wrong-pass-1"}).status_code == 401


def test_expired_token(settings, db, login):
    with TestClient(create_app(replace(settings, token_ttl_seconds=-1))) as short:
        response = short.post("/v1/auth/register", json={"username": "eve", "password": "long-enough-1"})
        headers = {"Authorization": f"Bearer {response.json()['access_token']}"}
        assert short.get("/v1/auth/me", headers=headers).status_code == 401


def test_validation_does_not_echo_input(client, user):
    response = client.post("/v1/assess", headers=user,
                           json={**PAYMENT, "payee_vpa": "secret-value-without-at"})
    assert response.status_code == 422 and "secret-value" not in response.text
    for bad in ({"amount": 0}, {"amount": -5}, {"amount": 10**9}, {"message": "x" * 2001}, {"extra": 1}):
        assert client.post("/v1/assess", headers=user, json={**PAYMENT, **bad}).status_code == 422


def test_large_body_is_rejected(client, user):
    assert client.post("/v1/assess", headers=user, content=b"x" * 40_000).status_code == 413


def test_assessment_masks_payee_and_does_not_store_message(client, user, db):
    result = assess(client, user, message="share your OTP 998877 please", note="private-note")
    assert result["payee_masked"] == "ne***@okdemo" and "new.person" not in str(result)
    stored = " ".join(str(v) for v in db.execute("SELECT * FROM assessments").fetchone())
    assert "998877" not in stored and "private-note" not in stored


def test_get_assessment_is_private_and_translated(client, user, login):
    result = assess(client, user, txn_type="COLLECT")
    url = f"/v1/assessments/{result['assessment_id']}"
    assert client.get(url, headers=login("mallory")).status_code == 404
    assert client.get(url, headers=login("ana", "analyst")).status_code == 200
    hindi = client.get(url + "?lang=hi", headers=user).json()
    assert hindi["explanation"] != result["explanation"]
    assert hindi["risk_score"] == result["risk_score"]


def test_amber_needs_acknowledgement_then_builds_history(client, user, db):
    amber = assess(client, user, txn_type="COLLECT")
    assert amber["risk_level"] == "AMBER"
    assert outcome(client, user, amber).json()["error"]["code"] == "ACK_REQUIRED"
    assert outcome(client, user, amber, acknowledged_warning=True).status_code == 200
    assert db.execute("SELECT COUNT(*) FROM payment_history").fetchone()[0] == 1
    assert outcome(client, user, amber, "CANCELLED").status_code == 409


def test_red_cannot_proceed(client, user):
    red = assess(client, user, txn_type="COLLECT",
                 message="Enter your UPI PIN to receive the refund")
    assert red["risk_level"] == "RED" and red["can_proceed"] is False
    assert outcome(client, user, red, acknowledged_warning=True).status_code == 403
    assert outcome(client, user, red, "CANCELLED").status_code == 200


def test_block_added_after_the_check_is_enforced(client, user, login):
    green = assess(client, user)
    admin = login("root", "admin")
    body = {"payee_vpa": PAYMENT["payee_vpa"], "status": "BLOCKLISTED"}
    assert client.put("/v1/reputation", json=body, headers=user).status_code == 403
    assert client.put("/v1/reputation", json=body, headers=admin).status_code == 200
    assert outcome(client, user, green).json()["error"]["code"] == "PROVIDER_BLOCKED"
    blocked = assess(client, user)
    assert blocked["provider_block"] is True and blocked["risk_score"] == 100


def test_reports_review_raises_risk(client, user, login):
    report = {"payee_vpa": PAYMENT["payee_vpa"], "category": "OTHER",
              "description": "called from 9876543210"}
    response = client.post("/v1/reports", json=report, headers=user)
    assert response.status_code == 201
    assert client.post("/v1/reports", json=report, headers=user).status_code == 409
    assert "9876543210" not in client.get("/v1/reports/mine", headers=user).text
    assert client.get("/v1/reports", headers=user).status_code == 403
    analyst = login("ana", "analyst")
    url = f"/v1/reports/{response.json()['report_id']}/review"
    assert client.post(url, json={"status": "CONFIRMED"}, headers=analyst).status_code == 200
    assert client.post(url, json={"status": "REJECTED"}, headers=analyst).status_code == 409
    assert assess(client, user)["risk_level"] == "RED"
    lookup = client.post("/v1/reputation/lookup", headers=user,
                         json={"payee_vpa": PAYMENT["payee_vpa"]}).json()
    assert lookup["confirmed_reports"] == 1


def test_dashboard_counts_real_rows_and_separates_simulator(client, user, login):
    analyst = login("ana", "analyst")
    assert client.get("/v1/ops/summary", headers=user).status_code == 403
    assert client.get("/v1/ops/summary", headers=analyst).json()["total"] == 0
    cancelled = assess(client, user, txn_type="COLLECT", amount=750)
    outcome(client, user, cancelled, "CANCELLED")
    client.post("/v1/simulator/scenarios/impersonation/run", headers=user)
    real = client.get("/v1/ops/summary", headers=analyst).json()
    assert real["total"] == 1 and real["levels"]["AMBER"] == 1
    assert real["amount_cancelled_after_warning"] == 750
    everything = client.get("/v1/ops/summary?include_simulator=true", headers=analyst).json()
    assert everything["total"] == 2 and everything["levels"]["RED"] == 1
    assert client.get("/v1/ops/model", headers=analyst).json()["synthetic_data_only"] is True


def test_simulator_runs_all_scenarios_without_touching_history(client, user, db):
    items = client.get("/v1/simulator/scenarios", headers=user).json()["items"]
    for item in items:
        result = client.post(f"/v1/simulator/scenarios/{item['id']}/run", headers=user).json()
        assert result["risk_level"] in item["expected_levels"], item["id"]
        if result["can_proceed"]:
            assert outcome(client, user, result, acknowledged_warning=True).status_code == 200
    assert db.execute("SELECT COUNT(*) FROM payment_history").fetchone()[0] == 0
    assert client.post("/v1/simulator/scenarios/nope/run", headers=user).status_code == 404


def test_rate_limit(settings):
    with TestClient(create_app(replace(settings, rate_limit_login=2))) as limited:
        body = {"username": "nobody", "password": "long-enough-1"}
        codes = [limited.post("/v1/auth/login", json=body).status_code for _ in range(3)]
        assert codes == [401, 401, 429]


def test_frontend_and_security_headers(client):
    page = client.get("/")
    assert page.status_code == 200 and "PayPause" in page.text
    assert "default-src 'self'" in page.headers["content-security-policy"]
    assert client.get("/v1/health").json()["model_loaded"] is True
    assert client.get("/v1/nothing").json()["error"]["code"] == "NOT_FOUND"
