
"""Web endpoints for Member 2's safety features.

Project path: backend/safety/api.py
Owner: Member 2 (Workstream B)

backend/main.py mounts `router` from here automatically.
"""

import json
import os
import sqlite3
from datetime import datetime
from functools import partial
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Depends, Header, Request, Response
from fastapi.routing import APIRoute
from pydantic import Field

from backend.core import assessments
from backend.core.auth import CurrentUser, get_current_user, require_role
from backend.core.db import get_db
from backend.core.errors import AppError, error_response
from backend.core.schemas import Strict
from backend.core.security import mask_vpa
from backend.safety import (
    contacts, guardian, history, notifications, overrides, provider_sim, recovery,
)
from backend.safety.guardian_state import InvalidGuardianTransition
from backend.safety.notification_state import InvalidNotificationTransition
from backend.safety.override_state import InvalidOverrideTransition


def _demo() -> bool:
    """PAYPAUSE_DEMO_CONSOLE=1 shows demo codes and provider buttons."""
    return os.environ.get("PAYPAUSE_DEMO_CONSOLE") == "1"


class SafetyRoute(APIRoute):
    """Turns safety errors into the app's error format."""

    def get_route_handler(self):
        handler = super().get_route_handler()

        async def wrapped(request: Request):
            try:
                return await handler(request)
            except provider_sim.BadSignature as e:
                return error_response(401, str(e), "BAD_SIGNATURE")
            except provider_sim.BadEvent as e:
                return error_response(422, str(e))
            except (
                contacts.ContactError,
                guardian.GuardianError,
                overrides.OverrideError,
                notifications.NotificationError,
                InvalidOverrideTransition,
                InvalidGuardianTransition,
                InvalidNotificationTransition,
            ) as e:
                status = 404 if str(e).endswith("not found") else 409
                return error_response(status, str(e))

        return wrapped


router = APIRouter(
    prefix="/v1",
    tags=["safety"],
    route_class=SafetyRoute,
)

User = Depends(get_current_user)
Db = Depends(get_db)


def _limit(request: Request, key: str) -> None:
    """Use Member 1's rate limiter."""
    request.app.state.limiter.check(
        f"safety:{key}",
        request.app.state.settings.rate_limit_write,
    )


def writer(
    request: Request,
    user: CurrentUser = User,
) -> CurrentUser:
    """A signed-in user who is changing something."""
    _limit(request, user.user_id)
    return user


Writer = Depends(writer)


class ContactIn(Strict):
    name: str = Field(max_length=80)
    channel: str = Field(max_length=5)
    destination: str = Field(max_length=120)


class CodeIn(Strict):
    code: str = Field(max_length=6)


class DestinationIn(Strict):
    destination: str = Field(max_length=120)


class GuardianIn(Strict):
    assessment_id: str = Field(max_length=64)
    contact_id: str = Field(max_length=64)
    share_amount: bool = False


class AnswerIn(Strict):
    action: str = Field(max_length=20)


class OverrideIn(Strict):
    assessment_id: str = Field(max_length=64)


class DeclarationIn(Strict):
    name: str = Field(max_length=30)


class ResultIn(Strict):
    result: str = Field(max_length=10)


class ReceiptIn(Strict):
    delivered: bool


def _assessment(db, assessment_id: str, user_id: str) -> dict:
    """Member 1's contract. Refuses other users' payments."""
    return assessments.assessment_for_safety(
        db,
        assessment_id,
        user_id,
    )


def _still_open(db, assessment_id: str, user_id: str) -> None:
    """No override once the user has cancelled, reported or paid."""
    if assessments.fetch(db, assessment_id, user_id)["outcome"] is not None:
        raise AppError(409, "This payment has already been closed")


def _require_demo() -> None:
    if not _demo():
        raise AppError(404, "Not found")


def _after_result(db, override_id: str) -> None:
    """If completed: record the payment, then send simulated messages.

    Safe to run twice.
    """
    user_id, assessment_id, state = db.execute(
        "SELECT user_id, assessment_id, state FROM overrides "
        "WHERE override_id = ?",
        (override_id,),
    ).fetchone()

    if state != "COMPLETED":
        return

    assessments.record_override_completion(
        db,
        assessment_id,
        user_id,
    )

    for notification_id in notifications.queue_for_override(db, override_id):
        notifications.send(db, notification_id)


# ---------- Trusted contacts ----------

@router.get("/trusted-contacts")
def contact_list(
    user: CurrentUser = User,
    db: sqlite3.Connection = Db,
):
    return contacts.list_contacts(db, user.user_id)


@router.get("/trusted-contacts/changes")
def contact_changes(
    user: CurrentUser = User,
    db: sqlite3.Connection = Db,
):
    return contacts.recent_changes(db, user.user_id)


@router.post("/trusted-contacts", status_code=201)
def contact_add(
    body: ContactIn,
    user: CurrentUser = Writer,
    db: sqlite3.Connection = Db,
):
    contact_id = contacts.add_contact(
        db,
        user.user_id,
        body.name,
        body.channel,
        body.destination,
    )

    reply = {
        "contact_id": contact_id,
        "simulated": True,
    }

    if _demo():
        reply["demo_code"] = contacts.verification_code(
            contact_id,
            body.destination.strip(),
        )

    return reply


@router.post("/trusted-contacts/{contact_id}/verify")
def contact_verify(
    contact_id: str,
    body: CodeIn,
    user: CurrentUser = Writer,
    db: sqlite3.Connection = Db,
):
    contacts.verify_contact(
        db,
        user.user_id,
        contact_id,
        body.code,
    )
    return {"verified": True}


@router.post("/trusted-contacts/{contact_id}/consent")
def contact_consent(
    contact_id: str,
    user: CurrentUser = Writer,
    db: sqlite3.Connection = Db,
):
    contacts.record_consent(db, user.user_id, contact_id)
    return {"consented": True}


@router.patch("/trusted-contacts/{contact_id}")
def contact_change(
    contact_id: str,
    body: DestinationIn,
    user: CurrentUser = Writer,
    db: sqlite3.Connection = Db,
):
    contacts.change_destination(
        db,
        user.user_id,
        contact_id,
        body.destination,
    )

    reply = {"verification_required": True}

    if _demo():
        reply["demo_code"] = contacts.verification_code(
            contact_id,
            body.destination.strip(),
        )

    return reply


@router.delete("/trusted-contacts/{contact_id}")
def contact_revoke(
    contact_id: str,
    user: CurrentUser = Writer,
    db: sqlite3.Connection = Db,
):
    contacts.revoke_contact(db, user.user_id, contact_id)
    return {"revoked": True}


# ---------- Trusted Guardian ----------

@router.post("/guardian-requests", status_code=201)
def guardian_create(
    body: GuardianIn,
    user: CurrentUser = Writer,
    db: sqlite3.Connection = Db,
):
    a = _assessment(db, body.assessment_id, user.user_id)

    request_id = guardian.create_request(
        db,
        user.user_id,
        body.contact_id,
        a,
        a["masked_payee"],
        lambda already_masked: already_masked,
        a["amount"] if body.share_amount else None,
    )

    return {
        "request_id": request_id,
        "simulated": True,
    }


# These endpoints need no login: the random request ID is the guardian's key.

@router.get("/guardian-requests/{request_id}")
def guardian_view(
    request_id: str,
    request: Request,
    db: sqlite3.Connection = Db,
):
    # Protect the public guardian link against repeated automated requests.
    client_ip = request.client.host if request.client else "unknown"
    _limit(request, f"guardian-view:{client_ip}")

    return guardian.view_request(db, request_id)


@router.post("/guardian-requests/{request_id}/answer")
def guardian_answer(
    request_id: str,
    body: AnswerIn,
    request: Request,
    db: sqlite3.Connection = Db,
):
    client_ip = request.client.host if request.client else "unknown"
    _limit(request, client_ip)

    return {
        "state": guardian.answer_request(
            db,
            request_id,
            body.action,
        )
    }


# ---------- Emergency override ----------

def _state(db, override_id: str, user_id: str) -> dict:
    state = overrides.get_state(db, override_id, user_id)

    return {
        "override_id": override_id,
        "state": state.value,
        "simulated": True,
        "repeated": overrides.is_repeated(db, user_id),
    }


@router.post("/emergency-overrides", status_code=201)
def override_start(
    body: OverrideIn,
    user: CurrentUser = Writer,
    db: sqlite3.Connection = Db,
):
    a = _assessment(db, body.assessment_id, user.user_id)

    _still_open(db, body.assessment_id, user.user_id)

    override_id = overrides.start_override(
        db,
        user.user_id,
        a,
    )

    return _state(db, override_id, user.user_id)


@router.get("/emergency-overrides/{override_id}")
def override_status(
    override_id: str,
    user: CurrentUser = User,
    db: sqlite3.Connection = Db,
):
    return _state(db, override_id, user.user_id)


@router.post("/emergency-overrides/{override_id}/declarations")
def override_declare(
    override_id: str,
    body: DeclarationIn,
    user: CurrentUser = Writer,
    db: sqlite3.Connection = Db,
):
    overrides.accept_declaration(
        db,
        user.user_id,
        override_id,
        body.name,
    )

    return _state(db, override_id, user.user_id)


@router.post("/emergency-overrides/{override_id}/submit")
def override_submit(
    override_id: str,
    user: CurrentUser = Writer,
    db: sqlite3.Connection = Db,
):
    overrides.record_request(
        db,
        user.user_id,
        override_id,
    )

    return _state(db, override_id, user.user_id)


@router.post("/emergency-overrides/{override_id}/confirm")
def override_confirm(
    override_id: str,
    user: CurrentUser = Writer,
    db: sqlite3.Connection = Db,
):
    overrides.get_state(db, override_id, user.user_id)

    assessment_id = db.execute(
        "SELECT assessment_id FROM overrides WHERE override_id = ?",
        (override_id,),
    ).fetchone()[0]

    a = _assessment(db, assessment_id, user.user_id)

    _still_open(db, assessment_id, user.user_id)

    overrides.confirm_final(
        db,
        user.user_id,
        override_id,
        a,
    )

    return _state(db, override_id, user.user_id)


@router.post("/emergency-overrides/{override_id}/cancel")
def override_cancel(
    override_id: str,
    user: CurrentUser = Writer,
    db: sqlite3.Connection = Db,
):
    overrides.cancel_override(
        db,
        user.user_id,
        override_id,
    )

    return _state(db, override_id, user.user_id)


# ---------- Provider events (signed, no login) ----------

@router.post("/payment-events")
async def payment_event(
    request: Request,
    x_timestamp: str = Header(default=""),
    x_signature: str = Header(default=""),
    db: sqlite3.Connection = Db,
):
    body = await request.body()

    outcome = provider_sim.receive_event(
        db,
        body,
        x_timestamp,
        x_signature,
    )

    # Safe to read: the signature was checked above.
    _after_result(
        db,
        json.loads(body)["override_id"],
    )

    return outcome


# ---------- Demo console: hidden unless PAYPAUSE_DEMO_CONSOLE=1 ----------

@router.post("/demo/provider/{override_id}")
def demo_provider(
    override_id: str,
    body: ResultIn,
    user: CurrentUser = Writer,
    db: sqlite3.Connection = Db,
):
    _require_demo()

    overrides.get_state(db, override_id, user.user_id)

    outcome = provider_sim.receive_event(
        db,
        *provider_sim.make_event(override_id, body.result),
    )

    _after_result(db, override_id)

    return outcome


def _own_notification(
    db,
    notification_id: str,
    user_id: str,
) -> None:
    mine = notifications.list_for_user(db, user_id)

    if notification_id not in [
        n["notification_id"] for n in mine
    ]:
        raise AppError(404, "Notification not found")


@router.post("/demo/notifications/{notification_id}/receipt")
def demo_receipt(
    notification_id: str,
    body: ReceiptIn,
    user: CurrentUser = Writer,
    db: sqlite3.Connection = Db,
):
    _require_demo()

    _own_notification(
        db,
        notification_id,
        user.user_id,
    )

    receipt = notifications.make_receipt(
        notification_id,
        body.delivered,
    )

    return {
        "state": notifications.apply_receipt(
            db,
            receipt,
        )
    }


# ---------- Notifications ----------

@router.get("/notifications")
def notification_list(
    user: CurrentUser = User,
    db: sqlite3.Connection = Db,
):
    return notifications.list_for_user(db, user.user_id)


@router.post("/notifications/{notification_id}/retry")
def notification_retry(
    notification_id: str,
    user: CurrentUser = Writer,
    db: sqlite3.Connection = Db,
):
    _own_notification(
        db,
        notification_id,
        user.user_id,
    )

    notifications.retry(db, notification_id)

    return {
        "retried": True,
        "simulated": True,
    }


# ---------- History and export ----------

def _history(db, user_id: str | None, **filters):
    return history.list_history(
        db,
        partial(assessments.assessment_record, db),
        mask_vpa,
        user_id=user_id,
        **filters,
    )


@router.get("/emergency-payments")
def payment_history(
    status: str | None = None,
    risk_level: str | None = None,
    playbook: str | None = None,
    date_from: str | None = None,
    date_to: str | None = None,
    page: int = 1,
    user: CurrentUser = User,
    db: sqlite3.Connection = Db,
):
    return _history(
        db,
        user.user_id,
        status=status,
        risk_level=risk_level,
        playbook=playbook,
        date_from=date_from,
        date_to=date_to,
        page=page,
    )


@router.get("/emergency-payments/{reference}/summary")
def incident_summary(
    reference: str,
    language: str = "en",
    user: CurrentUser = User,
    db: sqlite3.Connection = Db,
):
    """Text the user can check and copy. Nothing is filed or sent."""

    for record in _history(
        db,
        user.user_id,
        page_size=None,
    ):
        if record["reference"] == reference:
            when = datetime.fromisoformat(
                record["created_at"]
            ).astimezone(ZoneInfo("Asia/Kolkata"))

            return {
                "summary": recovery.build_summary(
                    language,
                    date=when.strftime("%d-%m-%Y %H:%M IST"),
                    amount=record["amount"],
                    masked_payee=record["masked_payee"],
                    reference=reference,
                )
            }

    raise AppError(404, "Record not found")


def _download(
    content,
    media_type: str,
    filename: str,
) -> Response:
    return Response(
        content,
        media_type=media_type,
        headers={
            "Content-Disposition": f'attachment; filename="{filename}"'
        },
    )


@router.get("/emergency-payments/export.csv")
def export_csv(
    user: CurrentUser = Writer,
    db: sqlite3.Connection = Db,
):
    records = _history(
        db,
        user.user_id,
        page_size=None,
    )

    history.log_export(
        db,
        user.user_id,
        "CSV",
    )

    return _download(
        history.to_csv(records),
        "text/csv",
        "paypause-history.csv",
    )


@router.get("/emergency-payments/export.pdf")
def export_pdf(
    user: CurrentUser = Writer,
    db: sqlite3.Connection = Db,
):
    records = _history(
        db,
        user.user_id,
        page_size=None,
    )

    history.log_export(
        db,
        user.user_id,
        "PDF",
    )

    return _download(
        history.to_pdf(records),
        "application/pdf",
        "paypause-history.pdf",
    )


@router.get("/ops/emergency-payments")
def ops_history(
    status: str | None = None,
    page: int = 1,
    user: CurrentUser = Depends(require_role("analyst", "admin")),
    db: sqlite3.Connection = Db,
):
    return _history(
        db,
        None,
        status=status,
        page=page,
    )


# ---------- Recovery pack: public, so help is never locked away ----------

@router.get("/recovery-pack")
def recovery_pack(language: str = "en"):
    return recovery.get_recovery_pack(language)
