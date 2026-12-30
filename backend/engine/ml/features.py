"""Feature engineering shared by training and inference."""
import math

from backend.engine import behaviour
from backend.engine.types import History, PaymentInput, Reputation, Signal, noisy_or

FEATURES = [
    "log_amount", "log_amount_ratio", "has_history", "new_payee", "is_collect",
    "on_call", "unknown_caller", "screen_sharing", "new_device", "odd_hour",
    "velocity", "nlp_score", "lookalike_score", "confirmed_reports", "pending_reports",
]


def extract(p: PaymentInput, history: History, rep: Reputation,
            signals: list[Signal]) -> list[float]:
    def source_score(name):
        return noisy_or(s.points for s in signals if s.source == name) / 100

    values = {
        "log_amount": math.log1p(p.amount),
        "log_amount_ratio": math.log(behaviour.amount_ratio(p.amount, history) + 1e-6),
        "has_history": float(bool(history.amounts)),
        "new_payee": float(p.vpa not in history.payees),
        "is_collect": float(p.txn_type == "COLLECT"),
        "on_call": float(p.on_call),
        "unknown_caller": float(p.on_call and p.caller_known is False),
        "screen_sharing": float(p.screen_sharing),
        "new_device": float(p.new_device),
        "odd_hour": float(behaviour.is_odd_hour(p.hour, history)),
        "velocity": float(min(history.recent_count, 10)),
        "nlp_score": source_score("nlp"),
        "lookalike_score": source_score("lookalike"),
        "confirmed_reports": float(min(rep.confirmed_reports, 5)),
        "pending_reports": float(min(rep.pending_reports, 5)),
    }
    return [values[name] for name in FEATURES]
