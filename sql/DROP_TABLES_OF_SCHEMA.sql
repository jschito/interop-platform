DO $$
DECLARE
    r RECORD;
BEGIN
    FOR r IN
        SELECT tablename
        FROM pg_tables
        WHERE schemaname = 'kgs_26'
    LOOP
        EXECUTE format('DROP TABLE IF EXISTS %I.%I CASCADE', 'kgs_26', r.tablename);
    END LOOP;
END$$;


