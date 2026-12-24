-- db/init/sql/init-schemas-roles.sql
-- Task: OOP-3 [S1-04] | Refs: SRS CON-MICRO-001, SW-002, SW-ENV-003, NFR-SEC-002
-- Idempotent bootstrap for BOTH Supabase PostgreSQL 15+ and Docker (pgvector/pgvector:pg15).
-- MUST be invoked via db/init/01-init-schemas-roles.sh (or with pre-computed SCRAM-SHA-256 verifiers).
-- Plaintext passwords are explicitly rejected so raw secrets never appear in SQL or server logs.

\set ON_ERROR_STOP on

-- 1. Read pre-computed SCRAM-SHA-256 verifiers and optional migration role from environment variables
\set scram_identity ''
\set scram_pond_config ''
\set scram_iot_device ''
\set scram_feeding_vision ''
\set scram_ai_rag ''
\set scram_commerce_ops ''
\set scram_notification ''
\set migrator_role ''

\getenv scram_identity DB_SCRAM_IDENTITY
\getenv scram_pond_config DB_SCRAM_POND_CONFIG
\getenv scram_iot_device DB_SCRAM_IOT_DEVICE
\getenv scram_feeding_vision DB_SCRAM_FEEDING_VISION
\getenv scram_ai_rag DB_SCRAM_AI_RAG
\getenv scram_commerce_ops DB_SCRAM_COMMERCE_OPS
\getenv scram_notification DB_SCRAM_NOTIFICATION
\getenv migrator_role DB_MIGRATOR_ROLE

BEGIN;

-- Suppress server SQL statement logging for this transaction when running as superuser (Docker/self-hosted PG)
-- so even SCRAM verifiers are omitted from server logs under log_statement=all.
-- On non-superuser managed Postgres (e.g. Supabase), skips cleanly; plaintext still never enters SQL.
DO $$
BEGIN
    IF current_setting('is_superuser') = 'on' THEN
        EXECUTE 'SET LOCAL log_statement = ''none''';
        EXECUTE 'SET LOCAL log_min_duration_statement = -1';
    END IF;
END $$;

SELECT count(*) AS loaded_role_verifiers
  FROM (VALUES
      (set_config('aquacare.scram_identity',       :'scram_identity',       true)),
      (set_config('aquacare.scram_pond_config',    :'scram_pond_config',    true)),
      (set_config('aquacare.scram_iot_device',     :'scram_iot_device',     true)),
      (set_config('aquacare.scram_feeding_vision', :'scram_feeding_vision', true)),
      (set_config('aquacare.scram_ai_rag',         :'scram_ai_rag',         true)),
      (set_config('aquacare.scram_commerce_ops',   :'scram_commerce_ops',   true)),
      (set_config('aquacare.scram_notification',   :'scram_notification',   true))
  ) AS gucs(val);

SELECT set_config('aquacare.migrator_role', :'migrator_role', true) IS NOT NULL AS migrator_cfg_loaded;

-- 2. Enable pgvector extension idempotently (matches Supabase 'extensions' schema convention)
DO $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_extension WHERE extname = 'vector') THEN
        IF NOT EXISTS (SELECT 1 FROM pg_namespace WHERE nspname = 'extensions') THEN
            CREATE SCHEMA extensions;
        END IF;
        CREATE EXTENSION vector WITH SCHEMA extensions;
    END IF;
END $$;

-- 3. Create 7 login roles, 7 isolated business schemas, and dedicated flyway_admin schema
DO $$
DECLARE
    cfg             RECORD;
    tbl             RECORD;
    other_role      TEXT;
    v_verifier      TEXT;
    v_migrator      TEXT;
    v_db            TEXT := current_database();
    v_vector_schema TEXT;
    all_roles       TEXT[] := ARRAY[
        'svc_identity',
        'svc_pond_config',
        'svc_iot_device',
        'svc_feeding_vision',
        'svc_ai_rag',
        'svc_commerce_ops',
        'svc_notification'
    ];
    supabase_roles  TEXT[] := ARRAY['anon', 'authenticated', 'service_role'];
BEGIN
    SELECT n.nspname
      INTO v_vector_schema
      FROM pg_extension e
      JOIN pg_namespace n ON n.oid = e.extnamespace
     WHERE e.extname = 'vector';

    IF v_vector_schema IS NULL THEN
        RAISE EXCEPTION 'Extension "vector" (pgvector) failed to initialize';
    END IF;

    -- Validate optional dedicated Flyway migration role (if different from bootstrap user)
    v_migrator := nullif(trim(regexp_replace(coalesce(current_setting('aquacare.migrator_role', true), ''), E'\\r$', '')), '');
    IF v_migrator IS NOT NULL THEN
        IF v_migrator = ANY(supabase_roles) OR v_migrator = ANY(all_roles) OR lower(v_migrator) = 'public' THEN
            RAISE EXCEPTION 'Configured DB_MIGRATOR_ROLE "%" cannot be a service, PostgREST, or PUBLIC role', v_migrator;
        END IF;
        IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = v_migrator) THEN
            RAISE EXCEPTION 'Configured DB_MIGRATOR_ROLE "%" does not exist in pg_roles', v_migrator;
        END IF;
    END IF;

    -- Tighten schema public so service roles cannot inherit CREATE from PUBLIC
    BEGIN
        EXECUTE 'REVOKE CREATE ON SCHEMA public FROM PUBLIC';
    EXCEPTION WHEN insufficient_privilege THEN
        NULL;
    END;

    -- 3.1 Create or update all 7 least-privilege login roles using SCRAM-SHA-256 verifiers only
    FOR cfg IN
        SELECT * FROM (VALUES
            ('svc_identity',       'aquacare.scram_identity',       'DB_SCRAM_IDENTITY'),
            ('svc_pond_config',    'aquacare.scram_pond_config',    'DB_SCRAM_POND_CONFIG'),
            ('svc_iot_device',     'aquacare.scram_iot_device',     'DB_SCRAM_IOT_DEVICE'),
            ('svc_feeding_vision', 'aquacare.scram_feeding_vision', 'DB_SCRAM_FEEDING_VISION'),
            ('svc_ai_rag',         'aquacare.scram_ai_rag',         'DB_SCRAM_AI_RAG'),
            ('svc_commerce_ops',   'aquacare.scram_commerce_ops',   'DB_SCRAM_COMMERCE_OPS'),
            ('svc_notification',   'aquacare.scram_notification',   'DB_SCRAM_NOTIFICATION')
        ) AS r(role_name, scram_guc, env_name)
    LOOP
        v_verifier := regexp_replace(coalesce(current_setting(cfg.scram_guc, true), ''), E'\\r$', '');
        IF length(trim(v_verifier)) = 0 THEN
            RAISE EXCEPTION 'Missing or empty SCRAM verifier % for role %', cfg.env_name, cfg.role_name;
        END IF;

        IF v_verifier !~ '^SCRAM-SHA-256\$[0-9]+:[A-Za-z0-9+/]+=*\$[A-Za-z0-9+/]+=*:[A-Za-z0-9+/]+=*$' THEN
            RAISE EXCEPTION 'Invalid verifier format in % for role %: only pre-computed SCRAM-SHA-256 verifiers are accepted (run db/init/01-init-schemas-roles.sh)', cfg.env_name, cfg.role_name;
        END IF;

        IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = cfg.role_name) THEN
            EXECUTE format(
                'CREATE ROLE %I WITH LOGIN NOCREATEDB NOCREATEROLE NOINHERIT PASSWORD %L',
                cfg.role_name, v_verifier
            );
        ELSE
            IF current_setting('is_superuser') = 'on' THEN
                EXECUTE format(
                    'ALTER ROLE %I WITH LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT PASSWORD %L',
                    cfg.role_name, v_verifier
                );
            ELSE
                EXECUTE format(
                    'ALTER ROLE %I WITH LOGIN NOCREATEDB NOCREATEROLE NOINHERIT PASSWORD %L',
                    cfg.role_name, v_verifier
                );
            END IF;
        END IF;

        IF (SELECT rolsuper FROM pg_roles WHERE rolname = cfg.role_name) THEN
            RAISE EXCEPTION 'Service role % must not be a superuser', cfg.role_name;
        END IF;

        BEGIN
            EXECUTE format('GRANT CONNECT ON DATABASE %I TO %I', v_db, cfg.role_name);
        EXCEPTION WHEN insufficient_privilege THEN
            NULL;
        END;

        BEGIN
            EXECUTE format('REVOKE CREATE ON SCHEMA public FROM %I', cfg.role_name);
        EXCEPTION WHEN insufficient_privilege THEN
            NULL;
        END;

        -- Verify effective CREATE privilege on schema public (catches inheritance from PUBLIC)
        IF has_schema_privilege(cfg.role_name, 'public', 'CREATE') THEN
            RAISE EXCEPTION
                'Role % still has effective CREATE privilege on schema public (inherited from PUBLIC). Run "REVOKE CREATE ON SCHEMA public FROM PUBLIC;" as schema public owner and retry.',
                cfg.role_name;
        END IF;
    END LOOP;

    -- 3.2 Create dedicated admin-only Flyway metadata schema (keeps flyway history out of service schemas)
    EXECUTE 'CREATE SCHEMA IF NOT EXISTS flyway_admin';
    EXECUTE 'REVOKE ALL ON SCHEMA flyway_admin FROM PUBLIC';
    FOREACH other_role IN ARRAY supabase_roles LOOP
        IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = other_role) THEN
            EXECUTE format('REVOKE ALL ON SCHEMA flyway_admin FROM %I', other_role);
        END IF;
    END LOOP;
    FOREACH other_role IN ARRAY all_roles LOOP
        EXECUTE format('REVOKE ALL ON SCHEMA flyway_admin FROM %I', other_role);
        BEGIN
            EXECUTE format('REVOKE ALL ON ALL TABLES IN SCHEMA flyway_admin FROM %I', other_role);
            EXECUTE format('REVOKE ALL ON ALL SEQUENCES IN SCHEMA flyway_admin FROM %I', other_role);
        EXCEPTION WHEN insufficient_privilege THEN
            NULL;
        END;
    END LOOP;
    IF v_migrator IS NOT NULL AND v_migrator <> current_user THEN
        EXECUTE format('GRANT USAGE, CREATE ON SCHEMA flyway_admin TO %I', v_migrator);
    END IF;

    -- 3.3 Create 7 isolated business schemas and enforce strict SRS SW-002 per-schema grants
    FOR cfg IN
        SELECT * FROM (VALUES
            ('identity_schema',       'svc_identity',       false),
            ('pond_config_schema',    'svc_pond_config',    false),
            ('iot_device_schema',     'svc_iot_device',     false),
            ('feeding_vision_schema', 'svc_feeding_vision', false),
            ('ai_rag_schema',         'svc_ai_rag',         true),
            ('commerce_ops_schema',   'svc_commerce_ops',   false),
            ('notification_schema',   'svc_notification',   false)
        ) AS t(schema_name, role_name, needs_pgvector)
    LOOP
        EXECUTE format('CREATE SCHEMA IF NOT EXISTS %I', cfg.schema_name);
        EXECUTE format('REVOKE ALL ON SCHEMA %I FROM PUBLIC', cfg.schema_name);

        -- Strip Supabase PostgREST roles (anon, authenticated, service_role) from microservice schemas
        FOREACH other_role IN ARRAY supabase_roles LOOP
            IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = other_role) THEN
                EXECUTE format('REVOKE ALL ON SCHEMA %I FROM %I', cfg.schema_name, other_role);
                BEGIN
                    EXECUTE format('REVOKE ALL ON ALL TABLES IN SCHEMA %I FROM %I', cfg.schema_name, other_role);
                    EXECUTE format('REVOKE ALL ON ALL SEQUENCES IN SCHEMA %I FROM %I', cfg.schema_name, other_role);
                EXCEPTION WHEN insufficient_privilege THEN
                    NULL;
                END;
            END IF;
        END LOOP;

        -- Explicitly revoke any cross-schema privileges from the other 6 service roles
        FOREACH other_role IN ARRAY all_roles LOOP
            IF other_role <> cfg.role_name THEN
                EXECUTE format('REVOKE ALL ON SCHEMA %I FROM %I', cfg.schema_name, other_role);
                BEGIN
                    EXECUTE format('REVOKE ALL ON ALL TABLES IN SCHEMA %I FROM %I', cfg.schema_name, other_role);
                    EXECUTE format('REVOKE ALL ON ALL SEQUENCES IN SCHEMA %I FROM %I', cfg.schema_name, other_role);
                EXCEPTION WHEN insufficient_privilege THEN
                    NULL;
                END;
            END IF;
        END LOOP;

        -- Strict SRS SW-002 grant: ONLY USAGE on schema + DML on business tables + USAGE/SELECT on sequences (NO CREATE)
        EXECUTE format('REVOKE CREATE ON SCHEMA %I FROM %I', cfg.schema_name, cfg.role_name);
        EXECUTE format('GRANT USAGE ON SCHEMA %I TO %I', cfg.schema_name, cfg.role_name);

        -- Grant DML on existing business tables while revoking any Flyway history tables in the schema
        FOR tbl IN
            SELECT tablename
              FROM pg_tables
             WHERE schemaname = cfg.schema_name
        LOOP
            BEGIN
                IF tbl.tablename LIKE 'flyway%' THEN
                    EXECUTE format('REVOKE ALL ON TABLE %I.%I FROM %I', cfg.schema_name, tbl.tablename, cfg.role_name);
                ELSE
                    EXECUTE format(
                        'GRANT SELECT, INSERT, UPDATE, DELETE ON TABLE %I.%I TO %I',
                        cfg.schema_name, tbl.tablename, cfg.role_name
                    );
                END IF;
            EXCEPTION WHEN insufficient_privilege THEN
                NULL;
            END;
        END LOOP;

        BEGIN
            EXECUTE format(
                'GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA %I TO %I',
                cfg.schema_name, cfg.role_name
            );
        EXCEPTION WHEN insufficient_privilege THEN
            NULL;
        END;

        -- Automatically grant DML + sequence usage on future tables migrated by the bootstrap role
        EXECUTE format(
            'ALTER DEFAULT PRIVILEGES IN SCHEMA %I GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO %I',
            cfg.schema_name, cfg.role_name
        );
        EXECUTE format(
            'ALTER DEFAULT PRIVILEGES IN SCHEMA %I GRANT USAGE, SELECT ON SEQUENCES TO %I',
            cfg.schema_name, cfg.role_name
        );

        -- Also configure schema DDL + default privileges for an explicit dedicated migration role if provided
        IF v_migrator IS NOT NULL AND v_migrator <> current_user THEN
            EXECUTE format('GRANT USAGE, CREATE ON SCHEMA %I TO %I', cfg.schema_name, v_migrator);
            BEGIN
                EXECUTE format(
                    'ALTER DEFAULT PRIVILEGES FOR ROLE %I IN SCHEMA %I GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO %I',
                    v_migrator, cfg.schema_name, cfg.role_name
                );
                EXECUTE format(
                    'ALTER DEFAULT PRIVILEGES FOR ROLE %I IN SCHEMA %I GRANT USAGE, SELECT ON SEQUENCES TO %I',
                    v_migrator, cfg.schema_name, cfg.role_name
                );
            EXCEPTION WHEN insufficient_privilege THEN
                RAISE EXCEPTION
                    'Current role "%" lacks membership in DB_MIGRATOR_ROLE "%" to set ALTER DEFAULT PRIVILEGES FOR ROLE. Run "GRANT %I TO %I;" first, or run bootstrap and Flyway under the same role.',
                    current_user, v_migrator, v_migrator, current_user;
            END;
        END IF;

        -- Lock default search_path to own schema (+ pgvector schema only for svc_ai_rag)
        IF cfg.needs_pgvector THEN
            BEGIN
                EXECUTE format('GRANT USAGE ON SCHEMA %I TO %I', v_vector_schema, cfg.role_name);
            EXCEPTION WHEN insufficient_privilege THEN
                NULL;
            END;
            EXECUTE format('ALTER ROLE %I SET search_path = %I, %I', cfg.role_name, cfg.schema_name, v_vector_schema);
        ELSE
            EXECUTE format('ALTER ROLE %I SET search_path = %I', cfg.role_name, cfg.schema_name);
        END IF;

        -- Final effective CREATE check on own schema
        IF has_schema_privilege(cfg.role_name, cfg.schema_name, 'CREATE') THEN
            RAISE EXCEPTION 'Role % unexpectedly retains effective CREATE privilege on schema %', cfg.role_name, cfg.schema_name;
        END IF;
    END LOOP;
END $$;

COMMIT;
