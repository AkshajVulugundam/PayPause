"""Payee reputation and suspicious-payment reports."""
import sqlite3

from fastapi import APIRouter, Depends, Request

from backend.api.assess import load_reputation
from backend.core import assessments
from backend.core.auth import CurrentUser, get_current_user, require_role
from backend.core.db import get_db, now_iso
from backend.core.errors import AppError
from backend.core.schemas import ReportRequest, ReportReview, ReputationLookup, ReputationUpdate
from backend.core.security import mask_vpa, new_id, redact

router = APIRouter(prefix="/v1", tags=["reputation"])
staff = require_role("analyst", "admin")
admin = require_role("admin")


def _limit(request: Request, user: CurrentUser) -> None:
    request.app.state.limiter.check(f"write:{user.user_id}",
                                    request.app.state.settings.rate_limit_write)


@router.post("/reputation/lookup")  # POST keeps UPI IDs out of URLs and access logs
def lookup(body: ReputationLookup, request: Request, user: CurrentUser = Depends(get_current_user),
           db: sqlite3.Connection = Depends(get_db)):
    _limit(request, user)
    rep = load_reputation(db, body.payee_vpa)
    return {"payee_masked": mask_vpa(body.payee_vpa), "status": rep.status or "UNKNOWN",
            "confirmed_reports": rep.confirmed_reports, "pending_reports": rep.pending_reports,
            "simulated": True}


@router.put("/reputation")
def set_reputation(body: ReputationUpdate, user: CurrentUser = Depends(admin),
                   db: sqlite3.Connection = Depends(get_db)):
    """BLOCKLISTED simulates a provider block. NONE removes the entry."""
    with db:
        if body.status == "NONE":
            db.execute("DELETE FROM payee_reputation WHERE payee_vpa = ?", (body.payee_vpa,))
        else:
            db.execute("INSERT OR REPLACE INTO payee_reputation VALUES (?, ?, ?, ?, ?)",
                       (body.payee_vpa, body.status, redact(body.note), user.user_id, now_iso()))
    return {"payee_masked": mask_vpa(body.payee_vpa), "status": body.status}


@router.get("/reputation")
def list_reputation(_: CurrentUser = Depends(staff), db: sqlite3.Connection = Depends(get_db)):
    rows = db.execute("SELECT payee_vpa, status, note, updated_at FROM payee_reputation "
                      "ORDER BY updated_at DESC LIMIT 200").fetchall()
    return {"items": [{"payee_masked": mask_vpa(r["payee_vpa"]), "status": r["status"],
                       "note": r["note"], "updated_at": r["updated_at"]} for r in rows]}


@router.post("/reports", status_code=201)
def create_report(body: ReportRequest, request: Request,
                  user: CurrentUser = Depends(get_current_user),
                  db: sqlite3.Connection = Depends(get_db)):
    _limit(request, user)
    if body.assessment_id:
        row = assessments.fetch(db, body.assessment_id, user.user_id)
        if row["payee_vpa"] != body.payee_vpa:
            raise AppError(422, "The UPI ID does not match that assessment")
    report_id = new_id()
    try:
        with db:
            db.execute(
                "INSERT INTO reports (report_id, user_id, payee_vpa, payee_masked, category, "
                "description, assessment_id, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                (report_id, user.user_id, body.payee_vpa, mask_vpa(body.payee_vpa), body.category,
                 redact(body.description), body.assessment_id, now_iso()))
            if body.assessment_id:
                db.execute("INSERT OR IGNORE INTO outcomes VALUES (?, 'REPORTED', ?)",
                           (body.assessment_id, now_iso()))
    except sqlite3.IntegrityError:
        raise AppError(409, "You have already reported this UPI ID") from None
    return {"report_id": report_id, "status": "PENDING",
            "message": "Saved in PayPause only. To report fraud officially, call 1930 "
                       "or visit cybercrime.gov.in."}


def _public(row) -> dict:
    return {key: row[key] for key in ("report_id", "payee_masked", "category", "description",
                                      "status", "created_at", "reviewed_at")}


@router.get("/reports/mine")
def my_reports(user: CurrentUser = Depends(get_current_user),
               db: sqlite3.Connection = Depends(get_db)):
    rows = db.execute("SELECT * FROM reports WHERE user_id = ? ORDER BY created_at DESC LIMIT 100",
                      (user.user_id,)).fetchall()
    return {"items": [_public(r) for r in rows]}


@router.get("/reports")
def all_reports(_: CurrentUser = Depends(staff), db: sqlite3.Connection = Depends(get_db)):
    rows = db.execute("SELECT * FROM reports ORDER BY (status = 'PENDING') DESC, created_at DESC "
                      "LIMIT 100").fetchall()
    return {"items": [_public(r) for r in rows]}


@router.post("/reports/{report_id}/review")
def review(report_id: str, body: ReportReview, user: CurrentUser = Depends(staff),
           db: sqlite3.Connection = Depends(get_db)):
    row = db.execute("SELECT user_id FROM reports WHERE report_id = ?", (report_id,)).fetchone()
    if row is None:
        raise AppError(404, "Report not found")
    if row["user_id"] == user.user_id:
        raise AppError(403, "You cannot review your own report")
    with db:
        changed = db.execute(
            "UPDATE reports SET status = ?, reviewed_by = ?, reviewed_at = ? "
            "WHERE report_id = ? AND status = 'PENDING'",
            (body.status, user.user_id, now_iso(), report_id)).rowcount
    if not changed:
        raise AppError(409, "This report has already been reviewed")
    return {"report_id": report_id, "status": body.status}
