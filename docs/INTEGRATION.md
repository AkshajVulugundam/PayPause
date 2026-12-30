# Integration with Member 2

Based on `master` at commit 2869205. No Member 2 file was changed.

## What Member 1 provides

| Need | Where |
|---|---|
| Signed-in user | `backend.core.auth.get_current_user` (`user_id`, `username`, `role`), `require_role` |
| Masking | `backend.core.security.mask_vpa` |
| Database per request | `backend.core.db.get_db` (sqlite3, foreign keys on) |
| Errors | raise `backend.core.errors.AppError(status, message)` |
| Assessment for overrides | `backend.core.assessments.assessment_for_safety(db, id, user_id)` |
| `get_assessment` for `history.list_history` | `functools.partial(assessment_record, db)` |
| Payments for `baseline.build_baseline` | `successful_payments(db, user_id)` |
| After an override completes | `record_override_completion(db, id, user_id)` |

Convert safety exceptions (`OverrideError`, `ContactError`, ...) to `AppError`
in the safety API, otherwise they become a 500.

## Adding the safety API and pages

- Create `backend/safety/api.py` exposing `router`; `backend/main.py` mounts it
  automatically. Routes such as `/v1/recovery-pack` belong there.
- Create `frontend/safety/safety.js`; the page loads it automatically:

```js
window.PayPause.onWarning = (assessment) => {
  if (assessment.provider_block) return;      // no override
  const slot = window.PayPause.slot();        // element under the result
  // window.PayPause.api(path, {method, body}) sends the bearer token
};
```

The page policy is `script-src 'self'; style-src 'self'`: keep scripts and
stylesheets in files. `frontend/shared/help1930.js` is already shown on RED
results.

`backend.safety.baseline.SERVER_FIELDS`: `/v1/assess` rejects these and any
other unknown field, and works them out from the server's own history.

## Open issues found in Member 2's files (not changed)

1. `backend/safety/contacts.py`, `_audit`: the insert has **6** placeholders but
   `audit_events` has 5 columns and 5 values are passed. Adding, verifying,
   changing or revoking a contact raises `sqlite3.OperationalError`.
2. `backend/safety/guardian.py` is a near-copy of `contacts.py` (contact
   functions, no guardian request logic).
3. No safety API or safety pages exist yet, so override, guardian, history and
   recovery cannot be used from the app.
4. `locales/te.safety.json` and the help box support Telugu; the core interface
   is English and Hindi only, so Telugu cannot be selected.
