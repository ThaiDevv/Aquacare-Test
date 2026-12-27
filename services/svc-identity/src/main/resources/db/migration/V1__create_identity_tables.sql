-- V1__create_identity_tables.sql
-- Task: OOP-26 [S2-04] | Service: svc-identity | Schema: identity_schema
-- Refs: SRS FR-AUTH-001, NFR-SEC-001, NFR-SEC-003, NFR-SEC-004, SRS B.2 ERD, OOP-25

CREATE TABLE IF NOT EXISTS identity_schema.users (
    id                    UUID         PRIMARY KEY,
    email                 VARCHAR(254) NOT NULL,
    full_name             VARCHAR(120) NOT NULL,
    role                  VARCHAR(32)  NOT NULL,
    password_hash         TEXT         NOT NULL,
    locked                BOOLEAN      NOT NULL DEFAULT FALSE,
    failed_login_attempts INTEGER      NOT NULL DEFAULT 0,
    locked_until          TIMESTAMPTZ  NULL,
    created_at            TIMESTAMPTZ  NOT NULL DEFAULT NOW(),
    updated_at            TIMESTAMPTZ  NOT NULL DEFAULT NOW(),
    CONSTRAINT chk_users_email_not_blank CHECK (length(trim(email)) > 0),
    CONSTRAINT chk_users_full_name_not_blank CHECK (length(trim(full_name)) > 0),
    CONSTRAINT chk_users_role CHECK (
        role IN ('CUSTOMER', 'ADMIN', 'WAREHOUSE', 'DELIVERY', 'MAINTENANCE', 'SUPPORT')
    ),
    CONSTRAINT chk_users_password_argon2id CHECK (password_hash LIKE '$argon2id$%'),
    CONSTRAINT chk_users_failed_login_attempts CHECK (failed_login_attempts >= 0)
);

CREATE UNIQUE INDEX IF NOT EXISTS uq_users_email_lower
    ON identity_schema.users (LOWER(email));

CREATE TABLE IF NOT EXISTS identity_schema.refresh_tokens (
    id             UUID        PRIMARY KEY,
    user_id        UUID        NOT NULL,
    token_hash     CHAR(64)    NOT NULL,
    expires_at     TIMESTAMPTZ NOT NULL,
    revoked_at     TIMESTAMPTZ NULL,
    replaced_by_id UUID        NULL,
    created_at     TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT fk_refresh_tokens_user FOREIGN KEY (user_id)
        REFERENCES identity_schema.users (id) ON DELETE CASCADE,
    CONSTRAINT fk_refresh_tokens_replaced_by FOREIGN KEY (replaced_by_id)
        REFERENCES identity_schema.refresh_tokens (id) ON DELETE SET NULL,
    CONSTRAINT uq_refresh_tokens_token_hash UNIQUE (token_hash),
    CONSTRAINT chk_refresh_tokens_hash_sha256 CHECK (token_hash ~ '^[0-9a-f]{64}$')
);

CREATE INDEX IF NOT EXISTS idx_refresh_tokens_user_id
    ON identity_schema.refresh_tokens (user_id);

-- audit_logs is append-only (NFR-SEC-004).
-- user_id is intentionally a logical UUID reference (no hard FK) so AuditEventConsumer
-- does not dead-letter valid audit events emitted for actors not stored in this DB instance.
CREATE TABLE IF NOT EXISTS identity_schema.audit_logs (
    id             UUID         PRIMARY KEY,
    event_id       UUID         NULL,
    user_id        UUID         NULL,
    action_code    VARCHAR(64)  NOT NULL,
    correlation_id VARCHAR(128) NOT NULL,
    detail         JSONB        NOT NULL DEFAULT '{}'::jsonb,
    logged_at      TIMESTAMPTZ  NOT NULL DEFAULT NOW(),
    CONSTRAINT uq_audit_logs_event_id UNIQUE (event_id),
    CONSTRAINT chk_audit_logs_action_code CHECK (
        action_code IN (
            'LOGIN',
            'MAC_BOUND',
            'MAC_UNBOUND',
            'SENSOR_DISABLED',
            'OTA_RELEASED',
            'OTA_TRIGGERED',
            'SERIAL_PACKED',
            'ORDER_APPROVED',
            'EMERGENCY_FEED',
            'SAFETY_PROFILE_CHANGED'
        )
    ),
    CONSTRAINT chk_audit_logs_correlation_id_not_blank CHECK (length(trim(correlation_id)) > 0),
    CONSTRAINT chk_audit_logs_detail_object CHECK (jsonb_typeof(detail) = 'object')
);

CREATE INDEX IF NOT EXISTS idx_audit_logs_logged_at
    ON identity_schema.audit_logs (logged_at DESC);

CREATE INDEX IF NOT EXISTS idx_audit_logs_user_action_logged_at
    ON identity_schema.audit_logs (user_id, action_code, logged_at DESC);

-- Immutability guard: block UPDATE, DELETE, and TRUNCATE on audit_logs even if broad DML grants are re-applied.
CREATE OR REPLACE FUNCTION identity_schema.prevent_audit_log_mutation()
RETURNS TRIGGER
LANGUAGE plpgsql
AS $$
BEGIN
    RAISE EXCEPTION 'identity_schema.audit_logs is append-only; % is forbidden', TG_OP
        USING ERRCODE = '42501';
END;
$$;

DROP TRIGGER IF EXISTS trg_audit_logs_no_update_delete ON identity_schema.audit_logs;
CREATE TRIGGER trg_audit_logs_no_update_delete
    BEFORE UPDATE OR DELETE ON identity_schema.audit_logs
    FOR EACH ROW
    EXECUTE FUNCTION identity_schema.prevent_audit_log_mutation();

DROP TRIGGER IF EXISTS trg_audit_logs_no_truncate ON identity_schema.audit_logs;
CREATE TRIGGER trg_audit_logs_no_truncate
    BEFORE TRUNCATE ON identity_schema.audit_logs
    FOR EACH STATEMENT
    EXECUTE FUNCTION identity_schema.prevent_audit_log_mutation();

-- Least-privilege runtime grants for svc_identity (SRS SW-002, NFR-SEC-004).
DO $$
BEGIN
    IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'svc_identity') THEN
        GRANT SELECT, INSERT, UPDATE, DELETE ON TABLE
            identity_schema.users,
            identity_schema.refresh_tokens
        TO svc_identity;

        REVOKE ALL ON TABLE identity_schema.audit_logs FROM PUBLIC;
        REVOKE UPDATE, DELETE, TRUNCATE ON TABLE identity_schema.audit_logs FROM svc_identity;
        GRANT SELECT, INSERT ON TABLE identity_schema.audit_logs TO svc_identity;

        GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA identity_schema TO svc_identity;
    END IF;
END $$;

-- Defense-in-depth: revoke any Flyway metadata table in identity_schema from runtime role.
DO $$
DECLARE
    tbl RECORD;
BEGIN
    IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'svc_identity') THEN
        FOR tbl IN
            SELECT tablename
              FROM pg_tables
             WHERE schemaname = 'identity_schema'
               AND tablename LIKE 'flyway%'
        LOOP
            BEGIN
                EXECUTE format(
                    'REVOKE ALL ON TABLE identity_schema.%I FROM svc_identity',
                    tbl.tablename
                );
            EXCEPTION WHEN insufficient_privilege THEN
                NULL;
            END;
        END LOOP;
    END IF;
END $$;
