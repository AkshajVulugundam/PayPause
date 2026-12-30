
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
    "reference",
    "created_at",
    "status",
    "amount",
    "masked_payee",
    "risk_score",
    "risk_level",
    "reasons",
    "playbook",
    "verified_recipient_at",
    "understood_risk_at",
    "notifications",
)

MAX_PAGE_SIZE = 100
MAX_PAGE = 1_000_000


def _record(db, row, get_assessment, mask_vpa) -> dict:
    override_id, assessment_id, state, created_at, first, second = row

    a = get_assessment(assessment_id)

    if not isinstance(a, dict):
        raise ValueError("Assessment lookup returned invalid data")

    required = ("amount", "payee_vpa", "risk_score", "risk_level", "reasons")
    if any(field not in a for field in required):
        raise ValueError("Assessment lookup returned incomplete data")

    notes = db.execute(
        "SELECT state FROM notifications WHERE override_id = ? "
        "ORDER BY updated_at",
        (override_id,),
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
    """Newest first.

    Dates are YYYY-MM-DD (UTC).
    user_id=None is reserved for role-checked operations access.
    page_size=None returns every matching record for exports.
    """

    if user_id is not None and (
        not isinstance(user_id, str) or not user_id.strip()
    ):
        raise ValueError("Invalid user ID")

    if not isinstance(page, int) or isinstance(page, bool) or page < 1:
        raise ValueError("Page must be a positive integer")

    if page > MAX_PAGE:
        raise ValueError("Page exceeds the maximum allowed value")

    if page_size is not None:
        if (
            not isinstance(page_size, int)
            or isinstance(page_size, bool)
            or not 1 <= page_size <= MAX_PAGE_SIZE
        ):
            raise ValueError(
                f"Page size must be between 1 and {MAX_PAGE_SIZE}"
            )

    for date_value in (date_from, date_to):
        if date_value is not None:
            try:
                datetime.strptime(date_value, "%Y-%m-%d")
            except (TypeError, ValueError):
                raise ValueError("Dates must use YYYY-MM-DD format") from None

    if date_from and date_to and date_from > date_to:
        raise ValueError("Start date cannot be after end date")

    sql = (
        "SELECT o.override_id, o.assessment_id, o.state, o.created_at, "
        "d.verified_recipient_at, d.understood_risk_at "
        "FROM overrides o "
        "JOIN assessments a "
        "ON a.assessment_id = o.assessment_id "
        "AND a.user_id = o.user_id "
        "LEFT JOIN declarations d USING (override_id) "
        "WHERE 1=1"
    )

    values = []

    if user_id is not None:
        sql += " AND o.user_id = ?"
        values.append(user_id)

    if status is not None:
        sql += " AND o.state = ?"
        values.append(status)

    if risk_level is not None:
        sql += " AND a.risk_level = ?"
        values.append(risk_level)

    if playbook is not None:
        sql += " AND a.playbook_id = ?"
        values.append(playbook)

    if date_from is not None:
        sql += " AND substr(o.created_at, 1, 10) >= ?"
        values.append(date_from)

    if date_to is not None:
        sql += " AND substr(o.created_at, 1, 10) <= ?"
        values.append(date_to)

    sql += " ORDER BY o.created_at DESC, o.override_id DESC"

    if page_size is not None:
        sql += " LIMIT ? OFFSET ?"
        values.extend((page_size, (page - 1) * page_size))

    rows = db.execute(sql, values).fetchall()

    return [
        _record(db, row, get_assessment, mask_vpa)
        for row in rows
    ]


def log_export(db, user_id: str, kind: str) -> None:
    """Every export is written to the permanent audit log."""

    if kind not in ("CSV", "PDF"):
        raise ValueError("Unsupported export type")

    with db:
        db.execute(
            "INSERT INTO audit_events VALUES (?, ?, ?, ?, ?)",
            (
                secrets.token_urlsafe(16),
                user_id,
                f"EXPORT_{kind}",
                "history",
                datetime.now(timezone.utc).isoformat(),
            ),
        )


def _safe_cell(value) -> str:
    """Stop spreadsheet programs from executing text as a formula."""

    text = str(value)

    if text.startswith(("=", "+", "-", "@", "\t", "\r")):
        return "'" + text

    return text


def to_csv(records: list[dict]) -> str:
    output = io.StringIO()
    writer = csv.writer(output)

    writer.writerow(FIELDS)

    for record in records:
        writer.writerow(
            _safe_cell(record[field])
            for field in FIELDS
        )

    return output.getvalue()


def to_pdf(records: list[dict]) -> bytes:
    """Generate an English-language PDF history report."""

    styles = getSampleStyleSheet()

    story = [
        Paragraph(
            "PayPause emergency payment history",
            styles["Title"],
        ),
        Paragraph(
            "DEMO MODE: all payments are simulated.",
            styles["Normal"],
        ),
    ]

    for record in records:
        story.append(Spacer(1, 14))

        for field in FIELDS:
            label = field.replace("_", " ").capitalize()

            line = (
                f"<b>{escape(label)}:</b> "
                f"{escape(str(record[field]))}"
            )

            story.append(
                Paragraph(line, styles["Normal"])
            )

    output = io.BytesIO()

    SimpleDocTemplate(
        output,
        pagesize=A4,
    ).build(story)

    return output.getvalue()
