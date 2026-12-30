from dataclasses import dataclass, field


@dataclass(frozen=True)
class PaymentInput:
    vpa: str
    amount: float
    payee_name: str = ""
    txn_type: str = "PAY"
    note: str = ""
    message: str = ""
    on_call: bool = False
    caller_known: bool | None = None
    screen_sharing: bool = False
    new_device: bool = False
    hour: int = 12          # local hour, 0-23


@dataclass(frozen=True)
class History:
    """The user's earlier completed (simulated) payments."""
    amounts: tuple[float, ...] = ()
    payees: frozenset[str] = frozenset()
    hours: tuple[int, ...] = ()
    recent_count: int = 0   # completed payments in the last hour


@dataclass(frozen=True)
class Reputation:
    status: str | None = None      # BLOCKLISTED, VERIFIED or None
    confirmed_reports: int = 0
    pending_reports: int = 0


@dataclass(frozen=True)
class Signal:
    code: str
    source: str             # rules, lookalike, nlp, behaviour, reputation, ml
    points: int             # 0-100 strength of this single signal
    params: dict = field(default_factory=dict)


def noisy_or(points) -> float:
    """Combine independent evidence: rises with each signal, never exceeds 100."""
    remaining = 1.0
    for p in points:
        remaining *= 1 - min(max(p, 0), 100) / 100
    return 100 * (1 - remaining)
