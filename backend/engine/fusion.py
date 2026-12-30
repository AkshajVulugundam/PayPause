"""Combine all evidence into one 0-100 score and a level."""
from backend.engine.types import Signal, noisy_or

ML_WEIGHT = 0.35   # share of the gap by which the model may raise the score


def classify(score: int, amber: int, red: int) -> str:
    return "RED" if score >= red else "AMBER" if score >= amber else "GREEN"


def fuse(signals: list[Signal], ml_probability: float | None,
         amber: int, red: int) -> tuple[int, bool]:
    """Return (score, provider_block).

    * Signals combine with noisy-OR.
    * The model can only raise a score, never hide rule evidence.
    * With no signal at all the model cannot leave GREEN (a warning needs a
      reason we can show), and it cannot by itself turn GREEN into RED.
    * Confirmed reports force RED; a blocklisted payee forces 100 and a block.
    """
    codes = {s.code for s in signals}
    rules_score = noisy_or(s.points for s in signals)
    score = rules_score
    if ml_probability is not None:
        score += ML_WEIGHT * max(0.0, ml_probability * 100 - rules_score)
    if not signals:
        score = min(score, amber - 1)
    elif rules_score < amber:
        score = min(score, red - 1)

    if "REP_CONFIRMED_REPORTS" in codes or (
            {"RULE_COLLECT_REQUEST", "NLP_PAY_TO_RECEIVE"} <= codes):
        score = max(score, red)
    if "REP_BLOCKLISTED" in codes:
        return 100, True
    return int(min(100, round(score))), False
