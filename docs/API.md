# API

All routes except health, config, register and login need
`Authorization: Bearer <token>`. Errors always look like:

```json
{"error": {"code": "NOT_FOUND", "message": "Assessment not found", "details": null}}
```

| Method and path | Who | Purpose |
|---|---|---|
| POST `/v1/auth/register`, `/v1/auth/login` | anyone | get a token |
| GET `/v1/auth/me` | signed in | current user |
| POST `/v1/assess` | signed in | score a payment |
| GET `/v1/assessments/{id}?lang=en\|hi` | owner, analyst, admin | read a result |
| POST `/v1/assessments/{id}/outcome` | owner | PROCEEDED, CANCELLED, REPORTED |
| POST `/v1/reputation/lookup` | signed in | payee status and report counts |
| GET `/v1/reputation` | analyst, admin | list entries |
| PUT `/v1/reputation` | admin | BLOCKLISTED, VERIFIED, NONE |
| POST `/v1/reports`, GET `/v1/reports/mine` | signed in | report a payee |
| GET `/v1/reports`, POST `/v1/reports/{id}/review` | analyst, admin | review reports |
| GET `/v1/ops/summary?days=14&include_simulator=false` | analyst, admin | dashboard data |
| GET `/v1/ops/model` | analyst, admin | saved training metrics |
| GET `/v1/simulator/scenarios`, POST `.../{id}/run` | signed in | demo scenarios |
| GET `/v1/health`, `/v1/config` | anyone | status and public settings |

## Assess

```json
{"payee_vpa": "name@bank", "payee_name": "", "amount": 500, "txn_type": "PAY",
 "note": "", "message": "", "language": "en",
 "context": {"on_call": false, "caller_known": null,
             "screen_sharing": false, "new_device": false}}
```

The response has `assessment_id`, `risk_score`, `risk_level`, `provider_block`,
`payee_masked`, `explanation`, `signals`, `recommended_actions`, `playbook`,
`scores`, `thresholds`, `can_proceed`, `requires_acknowledgement`, `outcome`
and `simulated: true`.

## Outcome rules

`PROCEEDED` is refused when the payee is blocked, the level is RED, reports have
since been confirmed, or the check is older than 10 minutes. AMBER needs
`acknowledged_warning: true`. An outcome can be recorded once.
