# Demo script and checklist

Owner: Member 2. About three minutes. Rehearse with a timer.

## Before you start

- [ ] Stop the app. Delete `data/paypause.db` for a clean run (erases all accounts).
- [ ] `.env` contains `PAYPAUSE_DEMO_CONSOLE=1`.
- [ ] `python -m backend.seed --username demo --history`
- [ ] `python -m backend.seed --username admin --role admin`
- [ ] `python -m pytest` passes.
- [ ] `uvicorn backend.main:app`, then open http://127.0.0.1:8000
- [ ] Sign in as `demo`. Under **Trusted people**, add a made-up contact, verify
      with the shown code and record consent.
- [ ] Second window (private), signed in as `admin`, on **Operations**.

## Script

| Time | Do | Say |
|---|---|---|
| 0:00 | **Pay**: `asha.verma@okdemo`, ₹250 | "A normal payment to someone I know: Green, no friction." |
| 0:20 | **Pay**: `cashback.offers@okdemo`, name `Cashback Desk`, ₹4999, "Someone sent me a collect request", message `Congratulations you won a cashback! Accept the request to receive it.` | "Red. It says why, in plain words." |
| 0:40 | Point at the playbook card | "It names the likely scam: a fake refund or collect request." |
| 0:55 | **Ask a trusted person** → open guardian page → **Talk to me** → back, **Check for an answer** | "My trusted person can advise. They have no approve button." |
| 1:25 | **Emergency override** → tick both → **Record my request** → **Send for authorization** | "Two separate confirmations. Nothing is paid yet." |
| 1:55 | **Success** (demo console) | "I am now playing the provider. Only its signed result marks this paid." |
| 2:10 | **History** → **Demo: mark delivered**, then **Incident summary** | "A record with the recipient hidden. My trusted person was told after success, not before." |
| 2:30 | Open **Recovery steps**; point at the 1930 box | "If money is lost: call 1930 and report. We do not promise recovery." |
| 2:45 | Admin window: **Operations** (reload) | "Staff see risk levels and scam patterns." |

## Say clearly

- Payments, provider, messages and verification are **simulated**.
- Models are trained on **synthetic data**.
- No bank, UPI or NPCI integration. No guarantee of preventing fraud or
  recovering money.

## Safety checklist

- [ ] Only made-up names, numbers, handles and amounts.
- [ ] The simulated banner is visible.
- [ ] No real message is sent to anyone.
- [ ] "Paid" appears only after the Success button.

## If something goes wrong

- "Demo console is off": check `.env`, restart.
- No notification: the contact must be consented **before** pressing Success.
- "Already has an override": run the payment check again.

## Likely questions

- **Can a scammer make the victim override?** They can coach them. That is why
  there are two confirmations, a guardian option and a repeat caution. A provider
  block can never be overridden.
- **Can the guardian release the money?** No. There is no such action.
- **Is delivery real?** No. It is a simulation with signed receipts.
