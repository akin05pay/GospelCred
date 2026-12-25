-- Executar apenas em homologação, após provisionar um login exclusivo sem privilégios.
BEGIN;
DO $$
DECLARE
    tab text;
    target text;
    actor constant text := 'gc_portal_staging';
BEGIN
    IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname=actor AND NOT
        (rolsuper OR rolbypassrls OR rolcreatedb OR rolcreaterole OR rolreplication))
        OR EXISTS (SELECT FROM pg_auth_members WHERE member=actor::regrole)
        OR EXISTS (SELECT FROM pg_class WHERE relnamespace='gc_private'::regnamespace AND relowner=actor::regrole)
        OR EXISTS (SELECT FROM pg_namespace WHERE nspname='gc_private' AND nspowner=actor::regrole)
    THEN RAISE EXCEPTION 'Revisar o papel dedicado do portal'; END IF;
    GRANT USAGE ON SCHEMA gc_private TO gc_portal_staging;
    FOREACH tab IN ARRAY ARRAY['profiles','notifications','quotas','sessions','cases','audit','memberships'] LOOP
        target := format('gc_private.%I',tab);
        EXECUTE format('GRANT SELECT ON %s TO %I',target,actor);
        EXECUTE format('CREATE POLICY portal_read ON %s FOR SELECT TO %I USING (true)',target,actor);
        IF tab <> 'memberships' THEN
            EXECUTE format('GRANT INSERT ON %s TO %I',target,actor);
            EXECUTE format('CREATE POLICY portal_add ON %s FOR INSERT TO %I WITH CHECK (true)',target,actor);
        END IF;
        IF tab NOT IN ('memberships','audit') THEN
            EXECUTE format('GRANT UPDATE ON %s TO %I',target,actor);
            EXECUTE format('CREATE POLICY portal_change ON %s FOR UPDATE TO %I USING (true) WITH CHECK (true)',target,actor);
        END IF;
    END LOOP;
END $$;
COMMIT;
