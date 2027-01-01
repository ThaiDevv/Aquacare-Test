CREATE TABLE pond_config_schema.sensor_patch_results (
    actor_id UUID NOT NULL,
    pond_id UUID NOT NULL REFERENCES pond_config_schema.ponds(id) ON DELETE CASCADE,
    channel_code VARCHAR(16) NOT NULL,
    request_key UUID NOT NULL,
    request_body JSONB NOT NULL,
    result JSONB NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    PRIMARY KEY (actor_id, pond_id, channel_code, request_key)
);

DO $$
BEGIN
    IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'svc_pond_config') THEN
        GRANT SELECT, INSERT ON pond_config_schema.sensor_patch_results TO svc_pond_config;
    END IF;
END $$;
