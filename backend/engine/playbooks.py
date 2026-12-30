"""Match the signals against known scam patterns. First match wins."""

PLAYBOOKS = [
    ("DIGITAL_ARREST", lambda c: "NLP_THREAT" in c and bool(
        c & {"NLP_AUTHORITY", "RULE_UNKNOWN_CALLER", "RULE_IMPERSONATING_NAME"})),
    ("REMOTE_ACCESS", lambda c: bool(c & {"NLP_REMOTE_ACCESS", "RULE_SCREEN_SHARING"})),
    ("REFUND_COLLECT", lambda c: "NLP_PAY_TO_RECEIVE" in c or (
        "RULE_COLLECT_REQUEST" in c and "NLP_PRIZE" in c)),
    ("KYC_SUSPENSION", lambda c: "NLP_KYC" in c),
    ("LOOKALIKE_PAYEE", lambda c: "LOOKALIKE_PAYEE" in c),
    ("PRIZE_ADVANCE_FEE", lambda c: "NLP_PRIZE" in c),
    ("INVESTMENT_JOB", lambda c: "NLP_INVESTMENT_JOB" in c),
    ("IMPERSONATION", lambda c: "RULE_IMPERSONATING_NAME" in c or (
        "NLP_AUTHORITY" in c and "RULE_UNKNOWN_CALLER" in c)),
    ("ACCOUNT_TAKEOVER", lambda c: "BEH_NEW_DEVICE" in c and bool(
        c & {"BEH_VELOCITY", "BEH_ODD_HOUR", "BEH_AMOUNT_SPIKE"})),
    ("UNKNOWN_COLLECT", lambda c: "RULE_COLLECT_REQUEST" in c),
]


def match(codes: set[str]) -> str | None:
    return next((name for name, fits in PLAYBOOKS if fits(codes)), None)
