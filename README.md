# PayPause

**Pause. Understand. Then pay.**

PayPause checks a payment *before* the user makes it, gives a 0-100 risk score
(GREEN, AMBER, RED) and explains why in English or Hindi.

> **Everything here is a demo.** No UPI or bank system is contacted and no money
> moves. Payees, directory entries, scenarios and training data are fictitious.

## Run it

Python 3.11 or newer.

```bash
python -m venv .venv
source .venv/bin/activate            # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
python -m backend.seed --username admin --role admin     # asks for a password
python -m backend.seed --username demo --history         # user with past payments
uvicorn backend.main:app
```

Open http://127.0.0.1:8000 (API reference: `/docs`). Accounts created on the
sign-in screen are ordinary users; analyst and admin roles come only from `seed`.

## Test and retrain

```bash
python -m pytest
python -m backend.engine.ml.train
```

## Try it

1. Sign in as `demo`, open **Scenarios** and run the eight cases.
2. On **Pay**, enter `freshmart.st0re@okdemo` to see lookalike detection.
3. Switch to हिन्दी on a result screen.
4. Sign in as `admin` to see **Operations** and review reports.

## Layout

| Path | Owner | What |
|---|---|---|
| `backend/core/` | Member 1 | config, database, auth, errors, rate limits, schemas |
| `backend/engine/` | Member 1 | rules, lookalike, NLP, behaviour, fusion, explanations, ML |
| `backend/api/`, `backend/main.py` | Member 1 | HTTP APIs and app |
| `frontend/` (top level) | Member 1 | payment, result, simulator, report, dashboard |
| `migrations/001_core_tables.sql` | Member 1 | core tables |
| `backend/safety/`, `frontend/shared/`, `locales/`, `migrations/002_*` | Member 2 | safety, recovery |

## Further reading

- [API](docs/API.md)
- [How detection works, security and limitations](docs/DETECTION.md)
- [Integration with Member 2, including open issues](docs/INTEGRATION.md)
- [Model card](backend/engine/ml/artifacts/MODEL_CARD.md)
