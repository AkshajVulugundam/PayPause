
"""Consent, masking, signed events and ownership through the API. Owner: Member 2."""

import pytest

from backend.safety import provider_sim

PAYEE = "new.person@okdemo"


@pytest.fixture(autouse=True)
def demo_console(monkeypatch):
    monkeypatch.setenv("PAYPAUSE_DEMO_CONSOLE", "1")


def post(client, headers, path, expect=None, **body):
    result = client.post("/v1" + path, headers=headers, json=body)
    if expect:
        assert result.status_code == expect, result.text
    else:
        assert result.is_success, result.text
    return result.json()


def assess(client, headers):
    """A collect request that asks for a PIN to 'receive' money."""
    return post(
        client,
        headers,
        "/assess",
        payee_vpa=PAYEE,
        amount=4999,
        txn_type="COLLECT",
        message="Enter your PIN to receive your refund",
    )


def add_contact(client, headers, ready=True):
    made = post(
        client,
        headers,
        "/trusted-contacts",
        name="Asha",
        channel="SMS",
        destination="9000000000",
    )
    contact = made["contact_id"]

    if ready:
        post(
            client,
            headers,
            f"/trusted-contacts/{contact}/verify",
            code=made["demo_code"],
        )
        post(client, headers, f"/trusted-contacts/{contact}/consent")

    return contact


def awaiting_override(client, headers, assessment_id):
    override = post(
        client,
        headers,
        "/emergency-overrides",
        assessment_id=assessment_id,
    )["override_id"]

    for name in ("verified_recipient", "understood_risk"):
        post(
            client,
            headers,
            f"/emergency-overrides/{override}/declarations",
            name=name,
        )

    post(client, headers, f"/emergency-overrides/{override}/submit")
    post(client, headers, f"/emergency-overrides/{override}/confirm")

    return override


def notifications(client, headers):
    return client.get("/v1/notifications", headers=headers).json()


def test_login_is_required(client):
    assert client.get("/v1/trusted-contacts").status_code == 401
    assert client.get("/v1/emergency-payments").status_code == 401


def test_consent_needs_verification(client, user):
    contact = add_contact(client, user, ready=False)
    post(client, user, f"/trusted-contacts/{contact}/consent", expect=409)


def test_guardian_needs_consent_and_revoke_is_immediate(client, user):
    assessment = assess(client, user)["assessment_id"]
    unready = add_contact(client, user, ready=False)

    post(
        client,
        user,
        "/guardian-requests",
        expect=409,
        assessment_id=assessment,
        contact_id=unready,
    )

    contact = add_contact(client, user)

    request_id = post(
        client,
        user,
        "/guardian-requests",
        assessment_id=assessment,
        contact_id=contact,
    )["request_id"]

    assert client.delete(
        f"/v1/trusted-contacts/{contact}",
        headers=user,
    ).status_code == 200

    post(
        client,
        {},
        f"/guardian-requests/{request_id}/answer",
        expect=409,
        action="TALK_TO_ME",
    )


def test_users_cannot_use_another_users_trusted_contact(
    client, user, login, db
):
    """A user must not create a guardian request using another user's contact."""

    other = login("mallory")

    alice_assessment = assess(client, user)["assessment_id"]
    alice_contact = add_contact(client, user)

    mallory_assessment = assess(client, other)["assessment_id"]
    mallory_contact = add_contact(client, other)

    attempts = [
        (user, alice_assessment, mallory_contact),
        (other, mallory_assessment, alice_contact),
    ]

    for headers, assessment_id, contact_id in attempts:
        response = client.post(
            "/v1/guardian-requests",
            headers=headers,
            json={
                "assessment_id": assessment_id,
                "contact_id": contact_id,
            },
        )

        assert response.status_code in {403, 404, 409}, response.text

        # A rejected request must not create a database record.
        count = db.execute(
            """
            SELECT COUNT(*)
            FROM guardian_requests
            WHERE assessment_id = ? AND contact_id = ?
            """,
            (assessment_id, contact_id),
        ).fetchone()[0]

        assert count == 0


def test_guardian_sees_masked_data_only(client, user):
    assessment = assess(client, user)["assessment_id"]
    contact = add_contact(client, user)

    request_id = post(
        client,
        user,
        "/guardian-requests",
        assessment_id=assessment,
        contact_id=contact,
    )["request_id"]

    seen = client.get(f"/v1/guardian-requests/{request_id}")

    assert PAYEE not in seen.text
    assert seen.json()["amount"] is None

    post(
        client,
        {},
        f"/guardian-requests/{request_id}/answer",
        expect=409,
        action="OK",
    )


def test_other_users_cannot_touch_an_override(client, user, login):
    other = login("mallory")
    assessment = assess(client, user)["assessment_id"]

    post(
        client,
        other,
        "/emergency-overrides",
        expect=404,
        assessment_id=assessment,
    )

    override = awaiting_override(client, user, assessment)

    assert client.get(
        f"/v1/emergency-overrides/{override}",
        headers=other,
    ).status_code == 404

    post(
        client,
        other,
        f"/demo/provider/{override}",
        expect=404,
        result="SUCCESS",
    )


def test_events_are_signed_and_applied_once(client, user):
    add_contact(client, user)

    override = awaiting_override(
        client,
        user,
        assess(client, user)["assessment_id"],
    )

    body, stamp, signature = provider_sim.make_event(
        override,
        "SUCCESS",
    )

    forged = {
        "X-Timestamp": stamp,
        "X-Signature": "0" * 64,
    }

    assert client.post(
        "/v1/payment-events",
        content=body,
        headers=forged,
    ).status_code == 401

    assert notifications(client, user) == []

    real = {
        "X-Timestamp": stamp,
        "X-Signature": signature,
    }

    assert client.post(
        "/v1/payment-events",
        content=body,
        headers=real,
    ).json()["state"] == "COMPLETED"

    assert client.post(
        "/v1/payment-events",
        content=body,
        headers=real,
    ).json()["duplicate"]

    assert len(notifications(client, user)) == 1


@pytest.mark.parametrize(
    "result,state",
    [
        ("DECLINE", "DECLINED"),
        ("PENDING", "AWAITING_AUTHORIZATION"),
    ],
)
def test_no_notification_without_success(client, user, result, state):
    add_contact(client, user)

    override = awaiting_override(
        client,
        user,
        assess(client, user)["assessment_id"],
    )

    assert post(
        client,
        user,
        f"/demo/provider/{override}",
        result=result,
    )["state"] == state

    assert notifications(client, user) == []


def test_history_and_exports_are_masked(client, user):
    awaiting_override(
        client,
        user,
        assess(client, user)["assessment_id"],
    )

    for path in (
        "/v1/emergency-payments",
        "/v1/emergency-payments/export.csv",
    ):
        reply = client.get(path, headers=user)

        assert reply.status_code == 200
        assert PAYEE not in reply.text

    pdf = client.get(
        "/v1/emergency-payments/export.pdf",
        headers=user,
    )

    assert pdf.content.startswith(b"%PDF")

    assert client.get(
        "/v1/ops/emergency-payments",
        headers=user,
    ).status_code == 403


def test_demo_console_is_off_by_default(client, user, monkeypatch):
    override = awaiting_override(
        client,
        user,
        assess(client, user)["assessment_id"],
    )

    monkeypatch.delenv("PAYPAUSE_DEMO_CONSOLE")

    post(
        client,
        user,
        f"/demo/provider/{override}",
        expect=404,
        result="SUCCESS",
    )


def test_contact_change_alerts_are_private(client, user, login):
    add_contact(client, user)

    changes = client.get(
        "/v1/trusted-contacts/changes",
        headers=user,
    ).json()

    assert {c["action"] for c in changes} == {
        "CONTACT_ADDED",
        "CONTACT_VERIFIED",
        "CONTACT_CONSENTED",
    }

    other = login("mallory")

    assert client.get(
        "/v1/trusted-contacts/changes",
        headers=other,
    ).json() == []


def test_third_request_is_flagged(client, user):
    flags = []

    for _ in range(3):
        made = post(
            client,
            user,
            "/emergency-overrides",
            assessment_id=assess(client, user)["assessment_id"],
        )
        flags.append(made["repeated"])

    assert flags == [False, False, True]


def test_incident_summary_is_masked_and_owned(client, user, login):
    reference = awaiting_override(
        client,
        user,
        assess(client, user)["assessment_id"],
    )

    path = f"/v1/emergency-payments/{reference}/summary"

    summary = client.get(path, headers=user).json()["summary"]

    assert reference in summary
    assert "4999" in summary
    assert PAYEE not in summary

    assert client.get(
        path,
        headers=login("mallory"),
    ).status_code == 404
