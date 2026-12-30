# Submission text

Use only after the whole team has seen each claim work in the running app.

## Short description

PayPause checks a payment before money leaves, explains the likely scam in
simple language, lets users ask someone they trust, and guides quick action if
something goes wrong. This prototype simulates all payments.

## Long description

PayPause is a pre-payment scam-defence prototype. A hybrid engine combines rules,
a behaviour model trained on synthetic data and message analysis into a 0-100
score with Green, Amber or Red guidance, plain-language reasons and a likely scam
pattern. On a risky payment the user can ask a verified trusted contact for
advice, or record an emergency override with two separate confirmations. The
override never bypasses a provider block, and is marked paid only after a signed
(simulated) provider result. Users get a masked history with CSV and PDF export,
status of messages to trusted contacts, and recovery steps with India's 1930
helpline and https://cybercrime.gov.in/.

## Simulated

Payments, payment provider and its events, SMS/push/email delivery, contact
verification and consent, guardian delivery, call-in-progress signal.

## Languages

Core screens: English and Hindi. Safety screens have Telugu text, but only the
guardian page and recovery pack API can show it today.

## Not claimed

No live bank, UPI or NPCI integration, no real message delivery, no guarantee of
fraud prevention or recovery.
