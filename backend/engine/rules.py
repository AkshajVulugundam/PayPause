"""Deterministic rules about the request, its context and the payee's record."""
import re

from backend.engine.types import History, PaymentInput, Reputation, Signal

_AUTHORITY_NAME = re.compile(
    r"\b(police|cbi|rbi|income tax|customs|court|government|govt|bank|customer care|"
    r"support|helpdesk|refund|kyc)\b|पुलिस|अदालत|बैंक")
LARGE_FIRST_PAYMENT = 50_000


def check(p: PaymentInput, history: History, rep: Reputation, trusted: set[str]) -> list[Signal]:
    signals = []

    def add(code, points, source="rules", **params):
        signals.append(Signal(code, source, points, params))

    if rep.status == "BLOCKLISTED":
        add("REP_BLOCKLISTED", 100, "reputation")
    if rep.confirmed_reports:
        add("REP_CONFIRMED_REPORTS", 70, "reputation", count=rep.confirmed_reports)
    if rep.pending_reports:
        add("REP_PENDING_REPORTS", min(10 + 5 * rep.pending_reports, 25), "reputation",
            count=rep.pending_reports)

    if p.txn_type == "COLLECT":
        add("RULE_COLLECT_REQUEST", 10 if p.vpa in trusted else 30)
    if p.on_call and p.caller_known is False:
        add("RULE_UNKNOWN_CALLER", 35)
    elif p.on_call and p.caller_known is None and p.vpa not in history.payees:
        add("RULE_ON_CALL", 10)
    if p.screen_sharing:
        add("RULE_SCREEN_SHARING", 55)
    if p.vpa not in trusted and _AUTHORITY_NAME.search(p.payee_name.lower()):
        add("RULE_IMPERSONATING_NAME", 35)
    if not history.amounts and p.amount >= LARGE_FIRST_PAYMENT:
        add("RULE_LARGE_NO_HISTORY", 30)
    return signals
