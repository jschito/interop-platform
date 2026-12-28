SELECT
    rolname AS username,
    rolsuper AS is_superuser,
    rolcreaterole AS can_create_role,
    rolcreatedb AS can_create_db,
    rolcanlogin AS can_login,
    rolreplication AS is_replication_role
FROM pg_roles
ORDER BY rolname;

----

/*SELECT rolname
FROM pg_roles
WHERE rolname ~ '^iat_(0[1-9]|1[0-9]|2[0-9]|30)$'
ORDER BY rolname;*/

----

/*DO $$
DECLARE
    r record;
BEGIN
    FOR r IN
        SELECT rolname
        FROM pg_roles
        WHERE rolname ~ '^iat_(0[1-9]|1[0-9]|2[0-9]|30)$'
    LOOP
        -- EITHER reassign any owned objects to a safe owner:
        EXECUTE format('REASSIGN OWNED BY %I TO postgres;', r.rolname);
        -- THEN remove their privileges on objects:
        EXECUTE format('DROP OWNED BY %I;', r.rolname);
        -- Finally drop the role:
        EXECUTE format('DROP ROLE IF EXISTS %I;', r.rolname);
    END LOOP;
END $$;*/
