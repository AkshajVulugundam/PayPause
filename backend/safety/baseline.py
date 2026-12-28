from collections import Counter
from datetime import datetime, timedelta, timezone
from statistics import median

IST = timezone(timedelta(hours=5, minutes=30))

MIN_HISTORY = 3  # fewer payments than this is too little to judge (proposed)

# Values the client must not be able to set. ASSUMPTION: check these names
# against Member 1's /v1/assess request.
SERVER_FIELDS = ("average_amount", "usual_hours", "is_new_payee")


def build_baseline(payments: list[dict]) -> dict:
    """Summarise a user's past SUCCESSFUL payments.

    Each payment needs: amount, payee_vpa and created_at (ISO-8601 with
    a timezone).
    """
    hours = Counter(
        datetime.fromisoformat(p["created_at"]).astimezone(IST).hour
        for p in payments
    )
    enough = len(payments) >= MIN_HISTORY
    return {
        "payment_count": len(payments),
        # Median: one very large payment does not distort it.
        "average_amount": median(p["amount"] for p in payments) if enough else None,
        "usual_hours": sorted(h for h, n in hours.items() if n >= 2) if enough else [],
        "known_payees": {p["payee_vpa"].strip().lower() for p in payments},
    }


def apply_baseline(request: dict, baseline: dict) -> dict:
    """Return a copy of the request using only server-worked values."""
    clean = {k: v for k, v in request.items() if k not in SERVER_FIELDS}
    payee = request["payee_vpa"].strip().lower()
    clean["is_new_payee"] = payee not in baseline["known_payees"]
    clean["average_amount"] = baseline["average_amount"]
    clean["usual_hours"] = baseline["usual_hours"]
    return clean