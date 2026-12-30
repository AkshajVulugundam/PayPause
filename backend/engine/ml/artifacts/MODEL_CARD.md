# PayPause model card (lr-synthetic-1)

**Trained and evaluated on synthetic data only.** These numbers measure how well
the model recovers patterns written into our own generator, by the same team
that wrote the rules. They say nothing about real-world accuracy.

## Model
Logistic regression (C=0.1), 15 features, stored as plain JSON.
Data: 12000 rows, seed 42, split 60/20/20 by synthetic user, 2% label noise.

## Test results
| Scorer | Precision | Recall | F1 | False-positive rate |
|---|---|---|---|---|
| logistic_regression | 0.967 | 0.824 | 0.89 | 0.011 |
| random_forest_reference | 0.978 | 0.835 | 0.901 | 0.008 |
| rules_only_flagged_at_30 | 0.733 | 0.856 | 0.79 | 0.129 |
| full_engine_flagged_at_30 | 0.732 | 0.864 | 0.793 | 0.131 |
| full_engine_red_at_70 | 0.986 | 0.625 | 0.765 | 0.004 |

Confusion matrix, full engine, flagged means score >= 30:

| | Not flagged | Flagged |
|---|---|---|
| Genuine | 1438 | 217 |
| Fraud | 93 | 593 |

## False positives by case type
- large_legit: 99 of 120
- legit_collect: 40 of 92
- benign_message: 26 of 125
- call_with_friend: 20 of 107
- new_merchant: 13 of 276
- new_phone: 4 of 82
- routine: 4 of 767
- late_night: 3 of 78
- digital_arrest: 3 of 3
- remote_access: 2 of 2
- lookalike: 1 of 1
- fake_collect: 1 of 1
- prize_scam: 1 of 1

## False negatives by case type
- quiet_scam: 38 of 43
- lookalike: 13 of 99
- new_merchant: 11 of 12
- prize_scam: 10 of 67
- routine: 8 of 8
- legit_collect: 4 of 6
- call_with_friend: 3 of 3
- kyc_scam: 2 of 74
- account_takeover: 1 of 101
- digital_arrest: 1 of 108
- late_night: 1 of 1
- new_phone: 1 of 1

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
| 20 | 0.625 | 0.86 | 0.724 |
| 25 | 0.625 | 0.86 | 0.724 |
| 30 | 0.712 | 0.854 | 0.777 |
| 35 | 0.762 | 0.838 | 0.798 |
| 40 | 0.817 | 0.832 | 0.824 |
| 50 | 0.874 | 0.788 | 0.828 |
| 60 | 0.931 | 0.715 | 0.809 |
| 70 | 0.988 | 0.63 | 0.769 |
| 80 | 0.988 | 0.48 | 0.646 |

The defaults (AMBER 30, RED 70) are a product choice: AMBER only asks the user
to check, RED is kept for strong evidence. Both are configurable.

## Largest weights (standardised features)
- nlp_score: 1.52
- new_payee: 1.38
- lookalike_score: 1.02
- unknown_caller: 0.76
- velocity: 0.49
- pending_reports: 0.49
- screen_sharing: 0.47
- log_amount_ratio: 0.41

## Limitations
- No real transactions, devices, calls or messages were used.
- Call, screen-sharing and device flags are self-declared in this web demo.
- Not evaluated for fairness across users or languages.
- Must not be used to approve or block real payments.
