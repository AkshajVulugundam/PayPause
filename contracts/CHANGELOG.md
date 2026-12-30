# Contract changes

Proposed by Member 2. Needs both members' approval.

- Notification states: added `RETRIED → SENT_TO_PROVIDER`.
- Override responses include `repeated` (true or false).
- Added `GET /v1/trusted-contacts/changes` and
  `GET /v1/emergency-payments/{reference}/summary`.
- Overrides are created as DRAFT first; confirmations are separate calls.
- Guardian page is `/safety/guardian.html`, not `/guardian` as planned.
- Frontend files are in `frontend/safety/`, not `frontend/app/`.
