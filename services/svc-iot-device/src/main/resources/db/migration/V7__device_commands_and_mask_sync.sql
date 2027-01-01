-- V7__device_commands_and_mask_sync.sql
-- Task: OOP-41 [S3-02] | Service: svc-iot-device | Schema: iot_device_schema
-- Refs: SRS FR-DEV-001, FR-POND-003, NFR-PERF-001, contracts/asyncapi.yaml v0.2.3

ALTER TABLE iot_device_schema.device_runtime_states
    ADD COLUMN IF NOT EXISTS desired_adc_mask      SMALLINT NOT NULL DEFAULT 15,
    ADD COLUMN IF NOT EXISTS mask_sync_status      VARCHAR(16) NOT NULL DEFAULT 'SYNCED',
    ADD COLUMN IF NOT EXISTS mask_updated_at       TIMESTAMPTZ NULL,
    ADD COLUMN IF NOT EXISTS ph_mask_updated_at    TIMESTAMPTZ NULL,
    ADD COLUMN IF NOT EXISTS tds_mask_updated_at   TIMESTAMPTZ NULL,
    ADD COLUMN IF NOT EXISTS temp_mask_updated_at  TIMESTAMPTZ NULL,
    ADD COLUMN IF NOT EXISTS level_mask_updated_at TIMESTAMPTZ NULL;

ALTER TABLE iot_device_schema.device_runtime_states
    DROP CONSTRAINT IF EXISTS chk_device_runtime_states_desired_adc_mask,
    ADD CONSTRAINT chk_device_runtime_states_desired_adc_mask CHECK (
        desired_adc_mask BETWEEN 0 AND 15
    ),
    DROP CONSTRAINT IF EXISTS chk_device_runtime_states_mask_sync_status,
    ADD CONSTRAINT chk_device_runtime_states_mask_sync_status CHECK (
        mask_sync_status IN ('SYNCED', 'PENDING_SYNC')
    );

CREATE TABLE IF NOT EXISTS iot_device_schema.device_commands (
    command_id      VARCHAR(64)  PRIMARY KEY,
    device_mac      VARCHAR(17)  NOT NULL,
    logical_pond_id UUID         NOT NULL,
    command_type    VARCHAR(16)  NOT NULL,
    relay_code      VARCHAR(16)  NULL,
    desired_on      BOOLEAN      NULL,
    desired_mask    SMALLINT     NULL,
    status          VARCHAR(24)  NOT NULL,
    detail          VARCHAR(255) NULL,
    idempotency_key UUID         NULL,
    actor_user_id   UUID         NULL,
    correlation_id  VARCHAR(128) NOT NULL,
    created_at      TIMESTAMPTZ  NOT NULL DEFAULT NOW(),
    expires_at      TIMESTAMPTZ  NOT NULL,
    completed_at    TIMESTAMPTZ  NULL,
    CONSTRAINT chk_device_commands_mac_format CHECK (
        device_mac ~ '^[0-9A-F]{12}$'
    ),
    CONSTRAINT chk_device_commands_type CHECK (
        command_type IN ('RELAY', 'SET_MASK')
    ),
    CONSTRAINT chk_device_commands_relay_code CHECK (
        relay_code IS NULL OR relay_code IN ('PUMP', 'AERATOR')
    ),
    CONSTRAINT chk_device_commands_desired_mask CHECK (
        desired_mask IS NULL OR desired_mask BETWEEN 0 AND 15
    ),
    CONSTRAINT chk_device_commands_status CHECK (
        status IN ('PENDING', 'APPLIED', 'REJECTED_LOCAL', 'DUPLICATE', 'TIMEOUT', 'SUPERSEDED')
    ),
    CONSTRAINT chk_device_commands_payload_shape CHECK (
        (command_type = 'RELAY' AND relay_code IS NOT NULL AND desired_on IS NOT NULL AND desired_mask IS NULL)
        OR (command_type = 'SET_MASK' AND desired_mask IS NOT NULL AND relay_code IS NULL AND desired_on IS NULL)
    )
);

CREATE UNIQUE INDEX IF NOT EXISTS uq_device_commands_relay_idempotency
    ON iot_device_schema.device_commands (logical_pond_id, relay_code, idempotency_key)
    WHERE idempotency_key IS NOT NULL AND command_type = 'RELAY';

CREATE INDEX IF NOT EXISTS idx_device_commands_pending_expires
    ON iot_device_schema.device_commands (expires_at ASC)
    WHERE status = 'PENDING';

CREATE INDEX IF NOT EXISTS idx_device_commands_mac_type_pending
    ON iot_device_schema.device_commands (device_mac, command_type)
    WHERE status = 'PENDING';

CREATE TABLE IF NOT EXISTS iot_device_schema.command_processed_events (
    event_id     UUID         PRIMARY KEY,
    event_type   VARCHAR(100) NOT NULL,
    processed_at TIMESTAMPTZ  NOT NULL DEFAULT NOW(),
    CONSTRAINT chk_command_processed_events_type_not_blank CHECK (
        length(trim(event_type)) > 0
    )
);

-- Hộp thư chờ bền vững (inbox/pending) cho SensorMaskChanged đến trước MacBound:
-- đảm bảo không mất SET_MASK vào DLQ khi MacBound đến muộn hoặc service restart, và giữ
-- device_runtime_states luôn nhất quán với threshold_projection.
CREATE TABLE IF NOT EXISTS iot_device_schema.pending_mask_events (
    event_id         UUID         PRIMARY KEY,
    logical_pond_id  UUID         NOT NULL,
    device_mac       VARCHAR(17)  NOT NULL,
    channel_code     VARCHAR(16)  NOT NULL,
    sampling_enabled BOOLEAN      NOT NULL,
    correlation_id   VARCHAR(128) NOT NULL,
    occurred_at      TIMESTAMPTZ  NOT NULL,
    received_at      TIMESTAMPTZ  NOT NULL DEFAULT NOW(),
    CONSTRAINT chk_pending_mask_events_mac_format CHECK (
        device_mac ~ '^[0-9A-F]{12}$'
    ),
    CONSTRAINT chk_pending_mask_events_channel CHECK (
        channel_code IN ('PH', 'TDS', 'TEMP', 'LEVEL')
    )
);

CREATE INDEX IF NOT EXISTS idx_pending_mask_events_mac_pond_occurred
    ON iot_device_schema.pending_mask_events (device_mac, logical_pond_id, occurred_at ASC);

DO $$
BEGIN
    IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'svc_iot_device') THEN
        GRANT SELECT, INSERT, UPDATE, DELETE ON TABLE
            iot_device_schema.device_commands,
            iot_device_schema.command_processed_events,
            iot_device_schema.pending_mask_events
        TO svc_iot_device;
    END IF;
END $$;
