"""Train and evaluate on SYNTHETIC data.

    python -m backend.engine.ml.train

Writes model.json, metrics.json, MODEL_CARD.md and synthetic_sample.csv.
"""
import csv
import json
from collections import Counter

import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import confusion_matrix, f1_score, precision_score, recall_score
from sklearn.preprocessing import StandardScaler

from backend.engine import fusion
from backend.engine.ml.features import FEATURES, extract
from backend.engine.ml.inference import MODEL_PATH, Model
from backend.engine.ml.synthetic import generate
from backend.engine.pipeline import analyse, collect_signals

OUT = MODEL_PATH.parent
SEED, ROWS, VERSION = 42, 12_000, "lr-synthetic-1"


def split(cases):
    """60/20/20 by synthetic user, so no user appears in two sets."""
    groups = sorted({c.group for c in cases})
    np.random.default_rng(SEED).shuffle(groups)
    a, b = int(len(groups) * 0.6), int(len(groups) * 0.8)
    sets = [set(groups[:a]), set(groups[a:b]), set(groups[b:])]
    return [[c for c in cases if c.group in s] for s in sets]


def matrix(cases):
    x = [extract(c.payment, c.history, c.reputation,
                 collect_signals(c.payment, c.history, c.reputation)) for c in cases]
    return np.array(x), np.array([c.label for c in cases])


def scores(truth, predicted) -> dict:
    tn, fp, fn, tp = confusion_matrix(truth, predicted, labels=[0, 1]).ravel()
    return {"precision": round(float(precision_score(truth, predicted, zero_division=0)), 3),
            "recall": round(float(recall_score(truth, predicted, zero_division=0)), 3),
            "f1": round(float(f1_score(truth, predicted, zero_division=0)), 3),
            "false_positive_rate": round(float(fp / max(fp + tn, 1)), 3),
            "false_negative_rate": round(float(fn / max(fn + tp, 1)), 3),
            "confusion_matrix": {"tn": int(tn), "fp": int(fp), "fn": int(fn), "tp": int(tp)}}


def by_kind(cases, predicted) -> dict:
    wrong_fp = Counter(c.kind for c, y in zip(cases, predicted) if y and not c.label)
    wrong_fn = Counter(c.kind for c, y in zip(cases, predicted) if not y and c.label)
    genuine = Counter(c.kind for c in cases if not c.label)
    fraud = Counter(c.kind for c in cases if c.label)
    return {
        "false_positives": {k: f"{wrong_fp[k]} of {genuine[k]}" for k, _ in wrong_fp.most_common()},
        "false_negatives": {k: f"{wrong_fn[k]} of {fraud[k]}" for k, _ in wrong_fn.most_common()},
    }


def main() -> None:
    cases = generate(ROWS, SEED)
    train, valid, test = split(cases)
    (xtr, ytr), (xva, yva), (xte, yte) = matrix(train), matrix(valid), matrix(test)
    scaler = StandardScaler().fit(xtr)

    best = None
    for c in (0.01, 0.1, 1.0, 10.0):
        lr = LogisticRegression(C=c, max_iter=2000, random_state=SEED).fit(scaler.transform(xtr), ytr)
        f1 = f1_score(yva, lr.predict(scaler.transform(xva)))
        if best is None or f1 > best[0]:
            best = (f1, c, lr)
    _, c, lr = best
    forest = RandomForestClassifier(n_estimators=150, min_samples_leaf=5, random_state=SEED,
                                    n_jobs=1).fit(xtr, ytr)

    model_data = {"version": VERSION, "features": FEATURES, "mean": scaler.mean_.tolist(),
                  "scale": scaler.scale_.tolist(), "coef": lr.coef_[0].tolist(),
                  "intercept": float(lr.intercept_[0]), "trained_on": "SYNTHETIC data only"}
    model = Model(model_data)

    def engine_scores(subset, use_model):
        return np.array([analyse(k.payment, k.history, k.reputation,
                                 model=model if use_model else None).score for k in subset])

    fused_va = engine_scores(valid, True)
    sweep = [{"threshold": t, **{k: v for k, v in scores(yva, fused_va >= t).items()
                                 if k != "confusion_matrix"}}
             for t in (20, 25, 30, 35, 40, 50, 60, 70, 80)]

    fused_te, rules_te = engine_scores(test, True), engine_scores(test, False)
    levels = Counter((fusion.classify(int(s), 30, 70), int(y)) for s, y in zip(fused_te, yte))
    ml_pred = lr.predict(scaler.transform(xte))
    metrics = {
        "data": {"source": "SYNTHETIC (backend/engine/ml/synthetic.py)", "seed": SEED,
                 "rows": ROWS, "split_by_user": {"train": len(train), "validation": len(valid),
                                                 "test": len(test)},
                 "test_fraud_share": round(float(yte.mean()), 3)},
        "selected_model": {"type": "logistic regression", "C": c},
        "validation_f1": round(float(best[0]), 3),
        "test": {
            "logistic_regression": scores(yte, ml_pred),
            "random_forest_reference": scores(yte, forest.predict(xte)),
            "rules_only_flagged_at_30": scores(yte, rules_te >= 30),
            "full_engine_flagged_at_30": scores(yte, fused_te >= 30),
            "full_engine_red_at_70": scores(yte, fused_te >= 70),
            "full_engine_levels": {lv: {"genuine": levels[(lv, 0)], "fraud": levels[(lv, 1)]}
                                   for lv in ("GREEN", "AMBER", "RED")},
        },
        "error_analysis_full_engine_at_30": by_kind(test, fused_te >= 30),
        "validation_threshold_sweep": sweep,
    }

    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "model.json").write_text(json.dumps(model_data, indent=1), encoding="utf-8")
    (OUT / "metrics.json").write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    write_card(metrics, model_data)
    with (OUT / "synthetic_sample.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["data_origin", "kind", "label_fraud", *FEATURES])
        for case, row in zip(train[:200], xtr[:200]):
            writer.writerow(["SYNTHETIC", case.kind, case.label, *[round(float(v), 4) for v in row]])
    print(json.dumps(metrics, indent=2))


def write_card(m: dict, model: dict) -> None:
    rows = "\n".join(
        f"| {name} | {r['precision']} | {r['recall']} | {r['f1']} | {r['false_positive_rate']} |"
        for name, r in m["test"].items() if "precision" in r)
    cm = m["test"]["full_engine_flagged_at_30"]["confusion_matrix"]
    weights = sorted(zip(model["features"], model["coef"]), key=lambda t: -abs(t[1]))
    errors = m["error_analysis_full_engine_at_30"]
    sweep = "\n".join(f"| {s['threshold']} | {s['precision']} | {s['recall']} | {s['f1']} |"
                      for s in m["validation_threshold_sweep"])

    def listing(d):
        return "\n".join(f"- {k}: {v}" for k, v in d.items()) or "- none"

    (OUT / "MODEL_CARD.md").write_text(f"""# PayPause model card ({model['version']})

**Trained and evaluated on synthetic data only.** These numbers measure how well
the model recovers patterns written into our own generator, by the same team
that wrote the rules. They say nothing about real-world accuracy.

## Model
Logistic regression (C={m['selected_model']['C']}), {len(model['features'])} features, stored as plain JSON.
Data: {m['data']['rows']} rows, seed {m['data']['seed']}, split 60/20/20 by synthetic user, 2% label noise.

## Test results
| Scorer | Precision | Recall | F1 | False-positive rate |
|---|---|---|---|---|
{rows}

Confusion matrix, full engine, flagged means score >= 30:

| | Not flagged | Flagged |
|---|---|---|
| Genuine | {cm['tn']} | {cm['fp']} |
| Fraud | {cm['fn']} | {cm['tp']} |

## False positives by case type
{listing(errors['false_positives'])}

## False negatives by case type
{listing(errors['false_negatives'])}

At the flag threshold the full engine is noticeably less precise than logistic
regression alone, and only slightly better than rules alone. That is because the
rules deliberately ask the user to check large payments and collect requests,
and the model is only allowed to raise a score, never to lower it. We keep that
behaviour so every warning has a visible reason.

A "genuine" case type among the false negatives, or a fraud type among the false
positives, comes from the deliberate 2% label noise.

`quiet_scam` cases carry almost no signal by construction, so many are missed.
Large genuine payments (rent, fees) and unexpected but genuine collect requests
are the expected false alarms.

## Threshold sweep (validation set, full engine)
| Threshold | Precision | Recall | F1 |
|---|---|---|---|
{sweep}

The defaults (AMBER 30, RED 70) are a product choice: AMBER only asks the user
to check, RED is kept for strong evidence. Both are configurable.

## Largest weights (standardised features)
{listing(dict((k, round(v, 2)) for k, v in weights[:8]))}

## Limitations
- No real transactions, devices, calls or messages were used.
- Call, screen-sharing and device flags are self-declared in this web demo.
- Not evaluated for fairness across users or languages.
- Must not be used to approve or block real payments.
""", encoding="utf-8")


if __name__ == "__main__":
    main()
