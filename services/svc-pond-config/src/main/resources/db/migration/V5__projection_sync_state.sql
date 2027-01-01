-- V5__projection_sync_state.sql
-- Task: OOP-43 [S3-10] | Service: svc-pond-config | Schema: pond_config_schema
-- Tracks one-time backfill events emitted so ponds created before OOP-43 synchronize both
-- thresholds and disabled sensor flags into svc-iot-device.

CREATE TABLE IF NOT EXISTS pond_config_schema.projection_sync_state (
    sync_name    VARCHAR(64) PRIMARY KEY,
    completed_at TIMESTAMPTZ NULL
);

INSERT INTO pond_config_schema.projection_sync_state (sync_name, completed_at)
VALUES ('iot_threshold_projection_v1', NULL)
ON CONFLICT (sync_name) DO NOTHING;

DO $$
BEGIN
    IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'svc_pond_config') THEN
        GRANT SELECT, INSERT, UPDATE ON TABLE pond_config_schema.projection_sync_state
            TO svc_pond_config;
    END IF;
END $$;
