# Detection, security and limitations

## Pipeline

1. **Rules** and **reputation**: collect request, unknown caller, screen sharing,
   official-sounding name on an unverified ID, blocklist, reports.
2. **Lookalike**: character swaps (0/o, rn/m), edit distance and bait words,
   compared with a demo directory, admin-verified IDs and your past payees.
3. **Message patterns**: English, Hinglish and Hindi regular expressions.
4. **Behaviour**: amount against your median, new payee, odd hour, velocity,
   new device.
5. **Model**: logistic regression on 15 features.
6. **Fusion**: signals combine with noisy-OR. The model can only raise a score,
   cannot warn without a visible signal and cannot by itself make a result RED.
   Confirmed reports force RED; a blocklisted payee gives 100 and a block.

Thresholds come from `PAYPAUSE_AMBER_THRESHOLD` and `PAYPAUSE_RED_THRESHOLD`.
Their evaluation is in the model card.

## Security

- scrypt password hashes; signed, expiring tokens; role read from the database.
- Other users' assessments return 404.
- UPI IDs are masked in responses; reputation lookup uses POST.
- Pasted messages and notes are analysed and discarded. Report text has IDs and
  long numbers removed.
- Input limits, 32 KB body limit, rate limits, content security policy.

## Limitations

- Call, screen-sharing and new-device flags are **self-declared**. A web page
  cannot detect them, and a scammer could tell a victim to leave them unticked.
- Message detection is pattern matching and will miss new wording.
- The model has seen synthetic data only. See the model card.
- Full payee IDs are stored unencrypted in the local SQLite file.
- Rate limits are in memory (one process). Tokens cannot be revoked before
  expiry. Serve over HTTPS if it leaves your laptop.
- Anyone can file a report; pending reports raise risk only slightly and need an
  analyst to confirm them.
