-- Member 1 core tables. Must run before 002, which references assessments.

CREATE TABLE IF NOT EXISTS users (
    user_id       TEXT PRIMARY KEY,
    username      TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    role          TEXT NOT NULL DEFAULT 'user'
                  CHECK (role IN ('user','analyst','admin')),
    created_at    TEXT NOT NULL
);

-- Pasted scam messages and payment notes are deliberately NOT stored.
CREATE TABLE IF NOT EXISTS assessments (
    assessment_id  TEXT PRIMARY KEY,
    user_id        TEXT NOT NULL,
    payee_vpa      TEXT NOT NULL,     -- needed for history; never returned unmasked
    payee_masked   TEXT NOT NULL,
    amount         REAL NOT NULL CHECK (amount > 0),
    txn_type       TEXT NOT NULL CHECK (txn_type IN ('PAY','COLLECT')),
    risk_score     INTEGER NOT NULL CHECK (risk_score BETWEEN 0 AND 100),
    risk_level     TEXT NOT NULL CHECK (risk_level IN ('GREEN','AMBER','RED')),
    provider_block INTEGER NOT NULL DEFAULT 0 CHECK (provider_block IN (0,1)),
    signals_json   TEXT NOT NULL,
    scores_json    TEXT NOT NULL,
    playbook_id    TEXT,
    model_version  TEXT,
    new_device     INTEGER NOT NULL DEFAULT 0,
    scenario_id    TEXT,              -- set only for simulator runs
    created_at     TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_assessments_user ON assessments(user_id, created_at);
CREATE INDEX IF NOT EXISTS idx_assessments_time ON assessments(created_at);

CREATE TABLE IF NOT EXISTS outcomes (
    assessment_id TEXT PRIMARY KEY REFERENCES assessments(assessment_id),
    outcome       TEXT NOT NULL CHECK (outcome IN ('PROCEEDED','CANCELLED','REPORTED')),
    created_at    TEXT NOT NULL
);

-- Completed (SIMULATED) payments: the baseline for behaviour analysis.
CREATE TABLE IF NOT EXISTS payment_history (
    history_id    TEXT PRIMARY KEY,
    user_id       TEXT NOT NULL,
    payee_vpa     TEXT NOT NULL,
    amount        REAL NOT NULL,
    paid_at       TEXT NOT NULL,
    assessment_id TEXT UNIQUE
);
CREATE INDEX IF NOT EXISTS idx_history_user ON payment_history(user_id, paid_at);

CREATE TABLE IF NOT EXISTS payee_reputation (
    payee_vpa  TEXT PRIMARY KEY,
    status     TEXT NOT NULL CHECK (status IN ('BLOCKLISTED','VERIFIED')),
    note       TEXT,
    updated_by TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS reports (
    report_id     TEXT PRIMARY KEY,
    user_id       TEXT NOT NULL,
    payee_vpa     TEXT NOT NULL,
    payee_masked  TEXT NOT NULL,
    category      TEXT NOT NULL,
    description   TEXT NOT NULL DEFAULT '',  -- redacted before saving
    assessment_id TEXT REFERENCES assessments(assessment_id),
    status        TEXT NOT NULL DEFAULT 'PENDING'
                  CHECK (status IN ('PENDING','CONFIRMED','REJECTED')),
    created_at    TEXT NOT NULL,
    reviewed_by   TEXT,
    reviewed_at   TEXT,
    UNIQUE (user_id, payee_vpa)
);
CREATE INDEX IF NOT EXISTS idx_reports_payee ON reports(payee_vpa, status);
