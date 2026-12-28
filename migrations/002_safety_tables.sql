CREATE TABLE IF NOT EXISTS trusted_contacts (
    contact_id   TEXT PRIMARY KEY,
    user_id      TEXT NOT NULL,
    name         TEXT NOT NULL,
    channel      TEXT NOT NULL CHECK (channel IN ('SMS', 'PUSH', 'EMAIL')),
    destination  TEXT NOT NULL,
    created_at   TEXT NOT NULL,
    verified_at  TEXT,
    consented_at TEXT,
    revoked_at   TEXT
);

CREATE TABLE IF NOT EXISTS guardian_requests (
    request_id    TEXT PRIMARY KEY,
    assessment_id TEXT NOT NULL REFERENCES assessments(assessment_id),
    contact_id    TEXT NOT NULL REFERENCES trusted_contacts(contact_id),
    amount        REAL,           -- empty if the user chose not to share it
    masked_payee  TEXT NOT NULL,  -- never store the full payee ID here
    state         TEXT NOT NULL DEFAULT 'PENDING'
                  CHECK (state IN ('PENDING','TALK_TO_ME','CANNOT_VERIFY','EXPIRED')),
    created_at    TEXT NOT NULL,
    responded_at  TEXT
);

CREATE TABLE IF NOT EXISTS overrides (
    override_id   TEXT PRIMARY KEY,
    assessment_id TEXT NOT NULL REFERENCES assessments(assessment_id),
    user_id       TEXT NOT NULL,
    state         TEXT NOT NULL DEFAULT 'DRAFT'
                  CHECK (state IN ('DRAFT','REQUEST_RECORDED','AWAITING_AUTHORIZATION',
                                   'COMPLETED','DECLINED','EXPIRED','CANCELLED')),
    created_at    TEXT NOT NULL,
    updated_at    TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS declarations (
    override_id         TEXT PRIMARY KEY REFERENCES overrides(override_id),
    terms_version       TEXT NOT NULL,
    verified_recipient_at TEXT,   -- empty until the user ticks it
    understood_risk_at    TEXT    -- empty until the user ticks it
);

CREATE TABLE IF NOT EXISTS payment_events (
    event_id    TEXT PRIMARY KEY,   -- same event twice is rejected
    override_id TEXT NOT NULL REFERENCES overrides(override_id),
    result      TEXT NOT NULL CHECK (result IN ('SUCCESS','DECLINE','PENDING')),
    received_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS notifications (
    notification_id TEXT PRIMARY KEY,
    override_id     TEXT NOT NULL REFERENCES overrides(override_id),
    contact_id      TEXT NOT NULL REFERENCES trusted_contacts(contact_id),
    state           TEXT NOT NULL DEFAULT 'NOT_ELIGIBLE'
                    CHECK (state IN ('NOT_ELIGIBLE','QUEUED','SENT_TO_PROVIDER',
                                     'DELIVERED','FAILED','RETRIED')),
    receipt_id      TEXT,
    updated_at      TEXT NOT NULL,
    UNIQUE (override_id, contact_id),
    CHECK (state <> 'DELIVERED' OR receipt_id IS NOT NULL)
);

CREATE TABLE IF NOT EXISTS audit_events (
    audit_id   TEXT PRIMARY KEY,
    user_id    TEXT NOT NULL,
    action     TEXT NOT NULL,
    subject_id TEXT NOT NULL,
    created_at TEXT NOT NULL
);

CREATE TRIGGER IF NOT EXISTS audit_no_update BEFORE UPDATE ON audit_events
BEGIN SELECT RAISE(ABORT, 'audit rows cannot be changed'); END;

CREATE TRIGGER IF NOT EXISTS audit_no_delete BEFORE DELETE ON audit_events
BEGIN SELECT RAISE(ABORT, 'audit rows cannot be deleted'); END;