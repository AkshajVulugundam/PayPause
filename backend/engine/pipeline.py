"""Run every detector on one payment."""
from dataclasses import dataclass

from backend.engine import behaviour, fusion, lookalike, nlp, playbooks, rules
from backend.engine.directory import OFFICIAL_PAYEES
from backend.engine.ml.features import extract
from backend.engine.ml.inference import Model
from backend.engine.types import History, PaymentInput, Reputation, Signal, noisy_or

ML_EXPLAIN_AT = 0.6
_DEFAULT = object()


@dataclass(frozen=True)
class Result:
    score: int
    level: str
    provider_block: bool
    signals: list[Signal]
    scores: dict
    playbook: str | None
    model_version: str | None


def collect_signals(p: PaymentInput, history: History, rep: Reputation,
                    verified: frozenset[str] = frozenset()) -> list[Signal]:
    official = set(OFFICIAL_PAYEES) | set(verified)
    if rep.status == "VERIFIED":
        official.add(p.vpa)
    trusted = official | set(history.payees)
    return (rules.check(p, history, rep, trusted)
            + lookalike.check(p.vpa, trusted)
            + nlp.analyse(f"{p.message}\n{p.note}")
            + behaviour.check(p, history))


def analyse(p: PaymentInput, history: History, rep: Reputation, amber: int = 30, red: int = 70,
            model: Model | None = None, verified: frozenset[str] = frozenset()) -> Result:
    signals = collect_signals(p, history, rep, verified)
    probability = model.predict(extract(p, history, rep, signals)) if model else None
    score, block = fusion.fuse(signals, probability, amber, red)

    rules_only, _ = fusion.fuse(signals, None, amber, red)
    if probability is not None and probability >= ML_EXPLAIN_AT and signals and score > rules_only:
        signals = signals + [Signal("ML_PATTERN", "ml", score - rules_only)]

    scores = {name: round(noisy_or(s.points for s in signals
                                   if s.source in sources))
              for name, sources in (("rules", ("rules", "reputation")), ("lookalike", ("lookalike",)),
                                    ("nlp", ("nlp",)), ("behaviour", ("behaviour",)))}
    scores["ml_probability"] = None if probability is None else round(probability, 3)

    level = fusion.classify(score, amber, red)
    playbook = None if level == "GREEN" else playbooks.match({s.code for s in signals})
    return Result(score, level, block, signals, scores, playbook,
                  model.version if model else None)
