-- A single ordered JSON array is replaced atomically for each pond.
CREATE TABLE pond_config_schema.dashboard_widgets (
    pond_id UUID PRIMARY KEY REFERENCES pond_config_schema.ponds(id) ON DELETE CASCADE,
    layout JSONB NOT NULL CHECK (jsonb_typeof(layout) = 'array')
);

DO $$
BEGIN
    IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'svc_pond_config') THEN
        GRANT SELECT, INSERT, UPDATE, DELETE ON pond_config_schema.dashboard_widgets
            TO svc_pond_config;
    END IF;
END $$;
