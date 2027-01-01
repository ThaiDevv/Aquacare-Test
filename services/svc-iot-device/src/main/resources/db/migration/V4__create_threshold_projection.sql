-- V4__create_threshold_projection.sql
-- Task: OOP-43 [S3-10] | Service: svc-iot-device | Schema: iot_device_schema
-- Refs: SRS FR-MON-002, FR-POND-003, FR-POND-004, SRS B.2 ERD (THRESHOLD_PROJECTION)

CREATE TABLE IF NOT EXISTS iot_device_schema.threshold_projection (
    logical_pond_id      UUID             NOT NULL,
    channel_code         VARCHAR(16)      NOT NULL,
    min_threshold        DOUBLE PRECISION NULL,
    max_threshold        DOUBLE PRECISION NULL,
    hold_seconds         INTEGER          NULL,
    is_sampling_enabled  BOOLEAN          NOT NULL DEFAULT TRUE,
    threshold_updated_at TIMESTAMPTZ      NULL,
    sampling_updated_at  TIMESTAMPTZ      NULL,
    breach_state         VARCHAR(16)      NOT NULL DEFAULT 'NORMAL',
    pending_since        TIMESTAMPTZ      NULL,
    last_evaluated_at    TIMESTAMPTZ      NULL,
    updated_at           TIMESTAMPTZ      NOT NULL DEFAULT NOW(),
    PRIMARY KEY (logical_pond_id, channel_code),
    CONSTRAINT chk_threshold_projection_channel_code CHECK (
        channel_code IN ('PH', 'TDS', 'TEMP', 'LEVEL')
    ),
    CONSTRAINT chk_threshold_projection_rule_complete CHECK (
        (min_threshold IS NULL AND max_threshold IS NULL AND hold_seconds IS NULL)
        OR (min_threshold IS NOT NULL AND max_threshold IS NOT NULL AND hold_seconds IS NOT NULL)
    ),
    CONSTRAINT chk_threshold_projection_finite CHECK (
        (min_threshold IS NULL OR min_threshold NOT IN (
            'NaN'::DOUBLE PRECISION, 'Infinity'::DOUBLE PRECISION, '-Infinity'::DOUBLE PRECISION
        ))
        AND (max_threshold IS NULL OR max_threshold NOT IN (
            'NaN'::DOUBLE PRECISION, 'Infinity'::DOUBLE PRECISION, '-Infinity'::DOUBLE PRECISION
        ))
    ),
    CONSTRAINT chk_threshold_projection_range CHECK (
        min_threshold IS NULL OR min_threshold < max_threshold
    ),
    CONSTRAINT chk_threshold_projection_hold_seconds CHECK (
        hold_seconds IS NULL OR hold_seconds >= 0
    ),
    CONSTRAINT chk_threshold_projection_breach_state CHECK (
        breach_state IN ('NORMAL', 'BREACHED')
    )
);

DO $$
BEGIN
    IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'svc_iot_device') THEN
        GRANT SELECT, INSERT, UPDATE, DELETE ON TABLE
            iot_device_schema.threshold_projection
        TO svc_iot_device;
    END IF;
END $$;
