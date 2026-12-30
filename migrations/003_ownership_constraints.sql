
-- PayPause: database-level ownership consistency.
-- Existing data was checked before applying this migration.
-- Reject new or updated records that reference another user's data.

-- Assessments must belong to an existing user.
CREATE TRIGGER assessments_owner_insert
BEFORE INSERT ON assessments
BEGIN
    SELECT CASE WHEN NOT EXISTS (
        SELECT 1 FROM users WHERE user_id = NEW.user_id
    ) THEN RAISE(ABORT, 'assessment user does not exist') END;
END;

CREATE TRIGGER assessments_owner_update
BEFORE UPDATE OF user_id ON assessments
BEGIN
    SELECT CASE WHEN NOT EXISTS (
        SELECT 1 FROM users WHERE user_id = NEW.user_id
    ) THEN RAISE(ABORT, 'assessment user does not exist') END;
END;

-- Trusted contacts must belong to an existing user.
CREATE TRIGGER contacts_owner_insert
BEFORE INSERT ON trusted_contacts
BEGIN
    SELECT CASE WHEN NOT EXISTS (
        SELECT 1 FROM users WHERE user_id = NEW.user_id
    ) THEN RAISE(ABORT, 'contact user does not exist') END;
END;

CREATE TRIGGER contacts_owner_update
BEFORE UPDATE OF user_id ON trusted_contacts
BEGIN
    SELECT CASE WHEN NOT EXISTS (
        SELECT 1 FROM users WHERE user_id = NEW.user_id
    ) THEN RAISE(ABORT, 'contact user does not exist') END;
END;

-- Guardian requests must connect an assessment and contact
-- belonging to the same user.
CREATE TRIGGER guardian_owner_insert
BEFORE INSERT ON guardian_requests
BEGIN
    SELECT CASE WHEN NOT EXISTS (
        SELECT 1
        FROM assessments a
        JOIN trusted_contacts c ON c.contact_id = NEW.contact_id
        WHERE a.assessment_id = NEW.assessment_id
          AND a.user_id = c.user_id
    ) THEN RAISE(ABORT, 'guardian request ownership mismatch') END;
END;

CREATE TRIGGER guardian_owner_update
BEFORE UPDATE OF assessment_id, contact_id ON guardian_requests
BEGIN
    SELECT CASE WHEN NOT EXISTS (
        SELECT 1
        FROM assessments a
        JOIN trusted_contacts c ON c.contact_id = NEW.contact_id
        WHERE a.assessment_id = NEW.assessment_id
          AND a.user_id = c.user_id
    ) THEN RAISE(ABORT, 'guardian request ownership mismatch') END;
END;

-- An override must belong to the assessment owner.
CREATE TRIGGER override_owner_insert
BEFORE INSERT ON overrides
BEGIN
    SELECT CASE WHEN NOT EXISTS (
        SELECT 1 FROM assessments a
        WHERE a.assessment_id = NEW.assessment_id
          AND a.user_id = NEW.user_id
    ) THEN RAISE(ABORT, 'override ownership mismatch') END;
END;

CREATE TRIGGER override_owner_update
BEFORE UPDATE OF assessment_id, user_id ON overrides
BEGIN
    SELECT CASE WHEN NOT EXISTS (
        SELECT 1 FROM assessments a
        WHERE a.assessment_id = NEW.assessment_id
          AND a.user_id = NEW.user_id
    ) THEN RAISE(ABORT, 'override ownership mismatch') END;
END;

-- Notifications must connect an override and contact
-- belonging to the same user.
CREATE TRIGGER notification_owner_insert
BEFORE INSERT ON notifications
BEGIN
    SELECT CASE WHEN NOT EXISTS (
        SELECT 1
        FROM overrides o
        JOIN trusted_contacts c ON c.contact_id = NEW.contact_id
        WHERE o.override_id = NEW.override_id
          AND o.user_id = c.user_id
    ) THEN RAISE(ABORT, 'notification ownership mismatch') END;
END;

CREATE TRIGGER notification_owner_update
BEFORE UPDATE OF override_id, contact_id ON notifications
BEGIN
    SELECT CASE WHEN NOT EXISTS (
        SELECT 1
        FROM overrides o
        JOIN trusted_contacts c ON c.contact_id = NEW.contact_id
        WHERE o.override_id = NEW.override_id
          AND o.user_id = c.user_id
    ) THEN RAISE(ABORT, 'notification ownership mismatch') END;
END;

-- User-linked records must reference existing users.
CREATE TRIGGER audit_user_insert
BEFORE INSERT ON audit_events
WHEN NEW.user_id IS NOT NULL
BEGIN
    SELECT CASE WHEN NOT EXISTS (
        SELECT 1 FROM users WHERE user_id = NEW.user_id
    ) THEN RAISE(ABORT, 'audit user does not exist') END;
END;

CREATE TRIGGER audit_user_update
BEFORE UPDATE OF user_id ON audit_events
WHEN NEW.user_id IS NOT NULL
BEGIN
    SELECT CASE WHEN NOT EXISTS (
        SELECT 1 FROM users WHERE user_id = NEW.user_id
    ) THEN RAISE(ABORT, 'audit user does not exist') END;
END;

CREATE TRIGGER history_user_insert
BEFORE INSERT ON payment_history
BEGIN
    SELECT CASE WHEN NOT EXISTS (
        SELECT 1 FROM users WHERE user_id = NEW.user_id
    ) THEN RAISE(ABORT, 'history user does not exist') END;

    SELECT CASE WHEN NEW.assessment_id IS NOT NULL AND NOT EXISTS (
        SELECT 1 FROM assessments a
        WHERE a.assessment_id = NEW.assessment_id
          AND a.user_id = NEW.user_id
    ) THEN RAISE(ABORT, 'history assessment ownership mismatch') END;
END;

CREATE TRIGGER history_user_update
BEFORE UPDATE OF user_id, assessment_id ON payment_history
BEGIN
    SELECT CASE WHEN NOT EXISTS (
        SELECT 1 FROM users WHERE user_id = NEW.user_id
    ) THEN RAISE(ABORT, 'history user does not exist') END;

    SELECT CASE WHEN NEW.assessment_id IS NOT NULL AND NOT EXISTS (
        SELECT 1 FROM assessments a
        WHERE a.assessment_id = NEW.assessment_id
          AND a.user_id = NEW.user_id
    ) THEN RAISE(ABORT, 'history assessment ownership mismatch') END;
END;

CREATE TRIGGER report_owner_insert
BEFORE INSERT ON reports
BEGIN
    SELECT CASE WHEN NOT EXISTS (
        SELECT 1 FROM users WHERE user_id = NEW.user_id
    ) THEN RAISE(ABORT, 'report user does not exist') END;

    SELECT CASE WHEN NEW.assessment_id IS NOT NULL AND NOT EXISTS (
        SELECT 1 FROM assessments a
        WHERE a.assessment_id = NEW.assessment_id
          AND a.user_id = NEW.user_id
    ) THEN RAISE(ABORT, 'report assessment ownership mismatch') END;

    SELECT CASE WHEN NEW.reviewed_by IS NOT NULL AND NOT EXISTS (
        SELECT 1 FROM users WHERE user_id = NEW.reviewed_by
    ) THEN RAISE(ABORT, 'report reviewer does not exist') END;
END;

CREATE TRIGGER report_owner_update
BEFORE UPDATE OF user_id, assessment_id, reviewed_by ON reports
BEGIN
    SELECT CASE WHEN NOT EXISTS (
        SELECT 1 FROM users WHERE user_id = NEW.user_id
    ) THEN RAISE(ABORT, 'report user does not exist') END;

    SELECT CASE WHEN NEW.assessment_id IS NOT NULL AND NOT EXISTS (
        SELECT 1 FROM assessments a
        WHERE a.assessment_id = NEW.assessment_id
          AND a.user_id = NEW.user_id
    ) THEN RAISE(ABORT, 'report assessment ownership mismatch') END;

    SELECT CASE WHEN NEW.reviewed_by IS NOT NULL AND NOT EXISTS (
        SELECT 1 FROM users WHERE user_id = NEW.reviewed_by
    ) THEN RAISE(ABORT, 'report reviewer does not exist') END;
END;

-- Reputation changes must be attributed to an existing user when supplied.
CREATE TRIGGER reputation_user_insert
BEFORE INSERT ON payee_reputation
WHEN NEW.updated_by IS NOT NULL
BEGIN
    SELECT CASE WHEN NOT EXISTS (
        SELECT 1 FROM users WHERE user_id = NEW.updated_by
    ) THEN RAISE(ABORT, 'reputation updater does not exist') END;
END;

CREATE TRIGGER reputation_user_update
BEFORE UPDATE OF updated_by ON payee_reputation
WHEN NEW.updated_by IS NOT NULL
BEGIN
    SELECT CASE WHEN NOT EXISTS (
        SELECT 1 FROM users WHERE user_id = NEW.updated_by
    ) THEN RAISE(ABORT, 'reputation updater does not exist') END;
END;
