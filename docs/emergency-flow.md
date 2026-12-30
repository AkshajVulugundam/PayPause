# Emergency flow

Owner: Member 2. **Every payment, provider and message here is SIMULATED.**

## What it is for

After an Amber or Red warning, a user who still intends to pay can record an
override request. It is a request, not an approval: only the provider's result
can complete it.

## When it is offered

| Condition | Offered? |
|---|---|
| Amber or Red, no provider block | Yes |
| Green | No |
| Provider block or blocklisted payee | No |
| User already cancelled, reported or paid | No |
| Another override is running or completed for this payment | No |

`provider_block` is read again from the server at final confirmation. A missing
value counts as blocked.

## Steps

| Step | State | API |
|---|---|---|
| Start | DRAFT | `POST /v1/emergency-overrides` |
| Tick confirmation 1, then 2 (each time saved) | DRAFT | `POST .../declarations` |
| Submit | REQUEST_RECORDED | `POST .../submit` |
| Final verification | AWAITING_AUTHORIZATION | `POST .../confirm` |
| Provider result | COMPLETED or DECLINED | `POST /v1/payment-events` |

The user may cancel at any point before the provider result (CANCELLED).
PENDING leaves the state unchanged. EXPIRED is allowed by the state rules, but
**nothing sets it yet**.

Confirmations (terms version `2026-12-v1`):

1. I initiated this payment and independently verified the recipient.
2. I understand the fraud warning and the potential risk of proceeding.

## Provider events

Signed with HMAC-SHA256 over the timestamp and body (`X-Timestamp`,
`X-Signature`). A bad or older-than-5-minutes signature returns 401. A repeated
event ID changes nothing. Set `PAYPAUSE_PROVIDER_SECRET` to keep one secret
across processes.

## After success

The payment is added to the user's history, and one message is queued for each
verified, consented contact.

`NOT_ELIGIBLE → QUEUED → SENT_TO_PROVIDER → DELIVERED or FAILED`, and
`FAILED → RETRIED → SENT_TO_PROVIDER` (at most 3 retries). DELIVERED needs a
signed receipt.

## Trusted Guardian

Optional, on Red warnings. The contact gets a link showing the masked recipient
(and the amount only if the user chose to share it) with two answers: **Talk to
me** and **I cannot verify this**. The answer is advice. It cannot approve,
unlock or block anything. A request can be answered for 10 minutes.

## Repeated requests

The third and later requests within 24 hours show a caution on screen. They are
not blocked.

## Limits of the demo

- After a page reload, the screen cannot resume an override in progress.
- With `PAYPAUSE_DEMO_CONSOLE=1`, the user presses the provider's Success,
  Decline or Pending button themselves. Never enable it outside a demo.
- The operations endpoint exists (`GET /v1/ops/emergency-payments`), but the
  dashboard has no emergency tab yet.
