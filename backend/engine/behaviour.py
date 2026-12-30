"""Compare a payment with the user's own habits."""
from statistics import median

from backend.engine.types import History, PaymentInput, Signal

MIN_HISTORY = 3


def amount_ratio(amount: float, history: History) -> float:
    """Amount divided by the user's median. 1.0 when there is too little history."""
    if len(history.amounts) < MIN_HISTORY:
        return 1.0
    return amount / max(median(history.amounts), 1.0)


def is_odd_hour(hour: int, history: History) -> bool:
    return 0 <= hour < 5 and hour not in history.hours


def check(p: PaymentInput, history: History) -> list[Signal]:
    signals = []

    def add(code, points, **params):
        signals.append(Signal(code, "behaviour", points, params))

    ratio = amount_ratio(p.amount, history)
    if ratio >= 3 and p.amount >= 1000:
        points = 55 if ratio >= 10 else 40 if ratio >= 5 else 25
        add("BEH_AMOUNT_SPIKE", points, ratio=round(ratio, 1))
    if history.payees and p.vpa not in history.payees:
        add("BEH_NEW_PAYEE", 10)
    if is_odd_hour(p.hour, history):
        add("BEH_ODD_HOUR", 15)
    if history.recent_count >= 3:
        add("BEH_VELOCITY", 25, count=history.recent_count)
    if p.new_device:
        add("BEH_NEW_DEVICE", 25)
    return signals
