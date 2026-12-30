"""Operations dashboard: aggregates computed from this database only."""
import json
import sqlite3
from collections import Counter
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Depends, Query, Request

from backend.core.auth import CurrentUser, require_role
from backend.core.db import get_db
from backend.engine import explain
from backend.engine.ml.inference import MODEL_PATH

router = APIRouter(prefix="/v1/ops", tags=["operations"])
staff = require_role("analyst", "admin")


@router.get("/summary")
def summary(request: Request, days: int = Query(14, ge=1, le=90),
            include_simulator: bool = False,
            _: CurrentUser = Depends(staff), db: sqlite3.Connection = Depends(get_db)):
    zone = ZoneInfo(request.app.state.settings.timezone)
    today = datetime.now(zone).date()
    first = today - timedelta(days=days - 1)
    since = datetime.combine(first, datetime.min.time(), zone).astimezone(timezone.utc).isoformat()
    rows = db.execute(
        "SELECT a.assessment_id, a.payee_masked, a.amount, a.risk_score, a.risk_level, "
        "a.signals_json, a.playbook_id, a.created_at, a.scenario_id, o.outcome "
        "FROM assessments a LEFT JOIN outcomes o USING (assessment_id) "
        "WHERE a.created_at >= ? AND (? OR a.scenario_id IS NULL) ORDER BY a.created_at DESC",
        (since, include_simulator)).fetchall()

    levels = Counter(r["risk_level"] for r in rows)
    daily = {(first + timedelta(days=i)).isoformat(): {"GREEN": 0, "AMBER": 0, "RED": 0}
             for i in range(days)}
    signals = Counter()
    for r in rows:
        day = datetime.fromisoformat(r["created_at"]).astimezone(zone).date().isoformat()
        if day in daily:
            daily[day][r["risk_level"]] += 1
        signals.update(s["code"] for s in json.loads(r["signals_json"]))
    playbooks = Counter(r["playbook_id"] for r in rows if r["playbook_id"])

    return {
        "period_days": days,
        "include_simulator": include_simulator,
        "total": len(rows),
        "levels": {lv: levels[lv] for lv in ("GREEN", "AMBER", "RED")},
        "average_score": round(sum(r["risk_score"] for r in rows) / len(rows), 1) if rows else None,
        "outcomes": dict(Counter(r["outcome"] or "NONE" for r in rows)),
        "amount_cancelled_after_warning": round(sum(
            r["amount"] for r in rows
            if r["risk_level"] != "GREEN" and r["outcome"] in ("CANCELLED", "REPORTED")), 2),
        "daily": [{"date": d, **v} for d, v in daily.items()],
        "top_signals": [{"code": c, "title": explain.SIGNALS[c][0], "title_hi": explain.SIGNALS[c][2],
                         "count": n} for c, n in signals.most_common(8)],
        "playbooks": [{"id": p, "name": explain.PLAYBOOK_TEXT[p][0],
                       "name_hi": explain.PLAYBOOK_TEXT[p][2], "count": n}
                      for p, n in playbooks.most_common(8)],
        "reports": dict(db.execute("SELECT status, COUNT(*) FROM reports GROUP BY status").fetchall()),
        "recent_high_risk": [
            {k: r[k] for k in ("assessment_id", "payee_masked", "amount", "risk_score",
                               "outcome", "created_at", "scenario_id")}
            for r in rows if r["risk_level"] == "RED"][:10],
    }


@router.get("/model")
def model_info(_: CurrentUser = Depends(staff)):
    """Offline metrics saved by the training run (synthetic data)."""
    path = MODEL_PATH.parent / "metrics.json"
    if not path.is_file():
        return {"available": False}
    return {"available": True, "synthetic_data_only": True,
            "metrics": json.loads(path.read_text(encoding="utf-8"))}
