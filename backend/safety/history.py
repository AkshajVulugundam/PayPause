import csv
import io
import secrets
import sqlite3
from collections.abc import Callable
from datetime import datetime, timezone
from xml.sax.saxutils import escape

from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer

FIELDS = (
    "reference", "created_at", "status", "amount", "masked_payee",
    "risk_score", "risk_level", "reasons", "playbook",
    "verified_recipient_at", "understood_risk_at", "notifications",
)


def _record(db, row, get_assessment, mask_vpa) -> dict:
    override_id, assessment_id, state, created_at, first, second = row
    a = get_assessment(assessment_id)  # Member 1's repository function
    notes = db.execute(
        "SELECT state FROM notifications WHERE override_id = ?", (override_id,)
    ).fetchall()
    return {
        "reference": override_id,
        "created_at": created_at,
        "status": state,
        "amount": a["amount"],
        "masked_payee": mask_vpa(a["payee_vpa"]),
        "risk_score": a["risk_score"],
        "risk_level": a["risk_level"],
        "reasons": "; ".join(str(r) for r in a["reasons"]),
        "playbook": (a.get("playbook") or {}).get("name", ""),
        "verified_recipient_at": first or "",
        "understood_risk_at": second or "",
        "notifications": ", ".join(n[0] for n in notes),
    }


def list_history(
    db: sqlite3.Connection,
    get_assessment: Callable[[str], dict],
    mask_vpa: Callable[[str], str],
    *,
    user_id: str | None,
    status: str | None = None,
    risk_level: str | None = None,
    playbook: str | None = None,
    date_from: str | None = None,
    date_to: str | None = None,
    page: int = 1,
    page_size: int | None = 20,
) -> list[dict]:
    """Newest first. Dates are YYYY-MM-DD (UTC).

    user_id=None means ALL users: only for the role-checked operations view.
    page_size=None returns everything (used for exports).
    """
    sql = (
        "SELECT o.override_id, o.assessment_id, o.state, o.created_at, "
        "d.verified_recipient_at, d.understood_risk_at "
        "FROM overrides o LEFT JOIN declarations d USING (override_id) WHERE 1=1"
    )
    values = []
    for condition, value in (
        ("o.user_id = ?", user_id),
        ("o.state = ?", status),
        ("substr(o.created_at, 1, 10) >= ?", date_from),
        ("substr(o.created_at, 1, 10) <= ?", date_to),
    ):
        if value is not None:
            sql += f" AND {condition}"
            values.append(value)

    rows = db.execute(sql + " ORDER BY o.created_at DESC", values).fetchall()
    records = [_record(db, row, get_assessment, mask_vpa) for row in rows]
    # These two live in Member 1's table, so they are filtered here.
    if risk_level:
        records = [r for r in records if r["risk_level"] == risk_level]
    if playbook:
        records = [r for r in records if r["playbook"] == playbook]

    if page_size is None:
        return records
    start = (max(page, 1) - 1) * page_size
    return records[start:start + page_size]


def log_export(db, user_id: str, kind: str) -> None:
    """Every export is written to the permanent log."""
    with db:
        db.execute(
            "INSERT INTO audit_events VALUES (?, ?, ?, ?, ?)",
            (secrets.token_urlsafe(16), user_id, f"EXPORT_{kind}", "history",
             datetime.now(timezone.utc).isoformat()),
        )


def _safe_cell(value) -> str:
    """Stop spreadsheet programs from running text as a formula."""
    text = str(value)
    return "'" + text if text.startswith(("=", "+", "-", "@", "\t", "\r")) else text


def to_csv(records: list[dict]) -> str:
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(FIELDS)
    for record in records:
        writer.writerow(_safe_cell(record[field]) for field in FIELDS)
    return output.getvalue()


def to_pdf(records: list[dict]) -> bytes:
    """English-only PDF. The built-in font cannot draw Hindi."""
    styles = getSampleStyleSheet()
    story = [
        Paragraph("PayPause emergency payment history", styles["Title"]),
        Paragraph("DEMO MODE: all payments are simulated.", styles["Normal"]),
    ]
    for record in records:
        story.append(Spacer(1, 14))
        for field in FIELDS:
            label = field.replace("_", " ").capitalize()
            line = f"<b>{label}:</b> {escape(str(record[field]))}"
            story.append(Paragraph(line, styles["Normal"]))

    output = io.BytesIO()
    SimpleDocTemplate(output, pagesize=A4).build(story)
    return output.getvalue()