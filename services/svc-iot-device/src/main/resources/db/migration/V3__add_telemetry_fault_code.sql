-- V3__add_telemetry_fault_code.sql
-- Task: OOP-38 [S3-07] | Service: svc-iot-device | Schema: iot_device_schema
-- Refs: SRS FR-MON-001, OOP-38 (LOI-02-02, TON-02-07)

ALTER TABLE iot_device_schema.telemetry_logs
    ALTER COLUMN measured_value DROP NOT NULL,
    ADD COLUMN IF NOT EXISTS fault_code VARCHAR(64) NULL;

ALTER TABLE iot_device_schema.telemetry_logs
    DROP CONSTRAINT IF EXISTS chk_telemetry_logs_measured_value_finite,
    ADD CONSTRAINT chk_telemetry_logs_measured_value_finite CHECK (
        measured_value IS NULL OR measured_value NOT IN (
            'NaN'::DOUBLE PRECISION,
            'Infinity'::DOUBLE PRECISION,
            '-Infinity'::DOUBLE PRECISION
        )
    ),
    DROP CONSTRAINT IF EXISTS chk_telemetry_logs_value_or_fault,
    ADD CONSTRAINT chk_telemetry_logs_value_or_fault CHECK (
        measured_value IS NOT NULL OR fault_code IS NOT NULL
    ),
    DROP CONSTRAINT IF EXISTS chk_telemetry_logs_fault_code_not_blank,
    ADD CONSTRAINT chk_telemetry_logs_fault_code_not_blank CHECK (
        fault_code IS NULL OR length(trim(fault_code)) > 0
    );

DROP INDEX IF EXISTS iot_device_schema.idx_telemetry_logs_pond_channel_recorded_at;

CREATE INDEX idx_telemetry_logs_pond_channel_recorded_at
    ON iot_device_schema.telemetry_logs (logical_pond_id, channel_code, recorded_at DESC)
    INCLUDE (measured_value, is_offline_synced, fault_code);
