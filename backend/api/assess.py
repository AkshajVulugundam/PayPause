"""Assessment and payment outcome APIs."""
import json
import sqlite3
from dataclasses import asdict
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Depends, Request

from backend.core import assessments
from backend.core.auth import CurrentUser, get_current_user
from backend.core.db import get_db, now_iso
from backend.core.errors import AppError
from backend.core.schemas import AssessRequest, Language, OutcomeRequest
from backend.core.security import mask_vpa, new_id
from backend.engine import explain
from backend.engine.ml.inference import load_model
from backend.engine.pipeline import analyse
from backend.engine.types import History, PaymentInput, Reputation, Signal

router = APIRouter(prefix="/v1", tags=["assessment"])
ASSESSMENT_LIFETIME = timedelta(minutes=10)


def load_history(db: sqlite3.Connection, user_id: str, zone: ZoneInfo) -> History:
    rows = db.execute("SELECT payee_vpa, amount, paid_at FROM payment_history WHERE user_id = ? "
                      "ORDER BY paid_at DESC LIMIT 200", (user_id,)).fetchall()
    hour_ago = datetime.now(timezone.utc) - timedelta(hours=1)
    times = [datetime.fromisoformat(r["paid_at"]) for r in rows]
    return History(
        amounts=tuple(r["amount"] for r in rows),
        payees=frozenset(r["payee_vpa"] for r in rows),
        hours=tuple(t.astimezone(zone).hour for t in times),
        recent_count=sum(t > hour_ago for t in times))


def load_reputation(db: sqlite3.Connection, vpa: str) -> Reputation:
    status = db.execute("SELECT status FROM payee_reputation WHERE payee_vpa = ?", (vpa,)).fetchone()
    counts = dict(db.execute("SELECT status, COUNT(*) FROM reports WHERE payee_vpa = ? "
                             "GROUP BY status", (vpa,)).fetchall())
    return Reputation(status=status["status"] if status else None,
                      confirmed_reports=counts.get("CONFIRMED", 0),
                      pending_reports=counts.get("PENDING", 0))


def verified_payees(db: sqlite3.Connection) -> frozenset[str]:
    return frozenset(r[0] for r in db.execute(
        "SELECT payee_vpa FROM payee_reputation WHERE status = 'VERIFIED'"))


def run_assessment(request: Request, db: sqlite3.Connection, user_id: str, payment: PaymentInput,
                   history: History, scenario_id: str | None = None) -> str:
    """Score a payment and save it. The message and note are not saved."""
    settings = request.app.state.settings
    result = analyse(payment, history, load_reputation(db, payment.vpa),
                     amber=settings.amber_threshold, red=settings.red_threshold,
                     model=load_model(), verified=verified_payees(db))
    assessment_id = new_id()
    with db:
        db.execute(
            "INSERT INTO assessments VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (assessment_id, user_id, payment.vpa, mask_vpa(payment.vpa), payment.amount,
             payment.txn_type, result.score, result.level, int(result.provider_block),
             json.dumps([asdict(s) for s in result.signals]), json.dumps(result.scores),
             result.playbook, result.model_version, int(payment.new_device), scenario_id, now_iso()))
    return assessment_id


def view(request: Request, row, lang: str) -> dict:
    """Public shape of an assessment."""
    settings = request.app.state.settings
    signals = [Signal(**s) for s in json.loads(row["signals_json"])]
    level, block = row["risk_level"], bool(row["provider_block"])
    can_proceed = (not block and level != "RED"
                   and (level == "GREEN" or settings.amber_direct_proceed)
                   and row["outcome"] is None)
    return {
        "assessment_id": row["assessment_id"],
        "risk_score": row["risk_score"],
        "risk_level": level,
        "provider_block": block,
        "payee_masked": row["payee_masked"],
        "amount": row["amount"],
        "txn_type": row["txn_type"],
        **explain.render(level, signals, row["playbook_id"], lang),
        "scores": json.loads(row["scores_json"]),
        "thresholds": {"amber": settings.amber_threshold, "red": settings.red_threshold},
        "model_version": row["model_version"],
        "can_proceed": can_proceed,
        "requires_acknowledgement": level == "AMBER",
        "outcome": row["outcome"],
        "scenario_id": row["scenario_id"],
        "created_at": row["created_at"],
        "simulated": True,
    }


@router.post("/assess", status_code=201)
def assess(body: AssessRequest, request: Request, user: CurrentUser = Depends(get_current_user),
           db: sqlite3.Connection = Depends(get_db)):
    settings = request.app.state.settings
    request.app.state.limiter.check(f"assess:{user.user_id}", settings.rate_limit_assess)
    zone = ZoneInfo(settings.timezone)
    payment = PaymentInput(
        vpa=body.payee_vpa, payee_name=body.payee_name, amount=body.amount,
        txn_type=body.txn_type, note=body.note, message=body.message,
        hour=datetime.now(zone).hour, **body.context.model_dump())
    assessment_id = run_assessment(request, db, user.user_id, payment,
                                   load_history(db, user.user_id, zone))
    return view(request, assessments.fetch(db, assessment_id, user.user_id), body.language)


@router.get("/assessments/{assessment_id}")
def get_assessment(assessment_id: str, request: Request, lang: Language = "en",
                   user: CurrentUser = Depends(get_current_user),
                   db: sqlite3.Connection = Depends(get_db)):
    owner = None if user.role in ("analyst", "admin") else user.user_id
    return view(request, assessments.fetch(db, assessment_id, owner), lang)


@router.post("/assessments/{assessment_id}/outcome")
def set_outcome(assessment_id: str, body: OutcomeRequest, request: Request,
                user: CurrentUser = Depends(get_current_user),
                db: sqlite3.Connection = Depends(get_db)):
    """What the user did. PROCEEDED records a SIMULATED payment only."""
    settings = request.app.state.settings
    request.app.state.limiter.check(f"write:{user.user_id}", settings.rate_limit_write)
    row = assessments.fetch(db, assessment_id, user.user_id)
    if row["outcome"] is not None:
        raise AppError(409, "An outcome is already recorded for this assessment")
    if body.outcome == "PROCEEDED":
        reputation = load_reputation(db, row["payee_vpa"])
        if row["provider_block"] or reputation.status == "BLOCKLISTED":
            raise AppError(403, "The payment provider blocks this payee", code="PROVIDER_BLOCKED")
        if row["risk_level"] == "RED" or reputation.confirmed_reports:
            raise AppError(403, "A high-risk payment cannot proceed here", code="HIGH_RISK")
        if datetime.now(timezone.utc) - datetime.fromisoformat(row["created_at"]) > ASSESSMENT_LIFETIME:
            raise AppError(409, "This check has expired. Check the payment again", code="EXPIRED")
        if row["risk_level"] == "AMBER":
            if not settings.amber_direct_proceed:
                raise AppError(403, "Direct proceed is disabled for warnings", code="WARNING_BLOCKED")
            if not body.acknowledged_warning:
                raise AppError(409, "Confirm that you have read the warning", code="ACK_REQUIRED")
    try:
        with db:
            db.execute("INSERT INTO outcomes VALUES (?, ?, ?)",
                       (assessment_id, body.outcome, now_iso()))
            if body.outcome == "PROCEEDED":
                assessments.add_history(db, row)
    except sqlite3.IntegrityError:
        raise AppError(409, "An outcome is already recorded for this assessment") from None
    return {"assessment_id": assessment_id, "outcome": body.outcome, "simulated": True,
            "message": "No real money moved. PayPause only simulates payments."}
