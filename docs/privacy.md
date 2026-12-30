# Privacy and consent

Owner: Member 2. This describes a hackathon prototype. It has had **no legal or
security review** and must not hold real people's data.

## What the safety features store

| Data | Why | Shown as |
|---|---|---|
| Contact name, channel, phone or email | To message a trusted person | Last 4 characters only |
| Verification, consent and removal times | To decide who may be messaged | Status |
| Guardian requests | To record the answer | Masked recipient; amount only if shared |
| Override requests and confirmation times | Record of the user's decision | History |
| Provider events | To apply each result once | Not shown |
| Notification status | To show delivery honestly | History |
| Audit events | Record of actions and exports | Contact changes are shown to the user |

The core `assessments` and `payment_history` tables hold the full payee ID, which
history and exports mask. UPI PINs, OTPs and card details are never asked for.

## Consent rules

- A contact must be verified and consent recorded before any message or guardian
  request.
- Changing the number or email clears both.
- Removing a contact takes effect immediately and expires pending requests.
- Changes appear under **Recent changes**.
- The default notification contains no amount and no recipient.

## Who can see what

- Users see only their own records and exports, after signing in.
- Analysts and admins can read all emergency records, masked.
- **Anyone holding a guardian link can view it and, while pending, answer it.**
  The link stays viewable after it expires.

## Known gaps (not built)

- **Consent is simulated:** the user presses "They have agreed". The contact does
  not confirm it themselves, so this does not prevent misuse.
- Phone numbers and emails are **not encrypted** in the database.
- No retention period or deletion: removed contacts stay stored.
- No expiry or separate attempt limit for verification codes (only the general
  write rate limit).
- No correction process for inaccurate records.

A real service would need all of these, plus legal review.
