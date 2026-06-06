-- ============================================================================
-- grant_cognee_privileges.sql
-- ----------------------------------------------------------------------------
-- Purpose: fix the cloud startup error
--     asyncpg.exceptions.InsufficientPrivilegeError: permission denied for
--     schema public
--     [SQL: CREATE TABLE alembic_version (...)]
--
-- Why this happens:
--   In PostgreSQL 15+ (AWS RDS / Aurora here) the implicit privilege that used
--   to let ANY user create objects in schema "public" was removed. The cognee
--   application user (cogneeuser) therefore cannot CREATE TABLE in public, so
--   both create_all() (on a fresh DB) and the alembic version table fail.
--
--   Note: there is NO "CREATE TABLE" privilege in Postgres. The ability to
--   create tables is the schema-level CREATE privilege (statement 1 below).
--   The DML set MUST include UPDATE (cognee updates rows constantly), not just
--   INSERT/DELETE/SELECT.
--
-- HOW TO RUN:
--   Connect as the RDS MASTER user (or whichever role OWNS the `cognee`
--   database) to the `cognee` database (NOT the `postgres` maintenance db),
--   then execute this whole script. cogneeuser cannot grant privileges to
--   itself, so it must be a privileged role.
--
--   In pgAdmin: connect with the master user -> expand to the `cognee`
--   database -> Query Tool (title bar must read `cognee`) -> paste -> run.
--
-- Replace `cogneeuser` below if your app DB user has a different name.
-- ============================================================================

-- 1. Let cogneeuser create objects in schema public.
--    THIS is the single grant that fixes the current "permission denied"
--    error. Once cogneeuser can create tables, it OWNS them and automatically
--    has full DML on them, so statements 2-4 are only needed if some tables
--    are owned by a different role.
GRANT USAGE, CREATE ON SCHEMA public TO cogneeuser;

-- 2. DML on all EXISTING tables (UPDATE included on purpose).
GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO cogneeuser;

-- 3. Sequences (covers any auto-increment / identity columns).
GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO cogneeuser;

-- 4. Auto-apply the same privileges to objects created LATER (by the role that
--    runs this script). Keeps grants in sync as cognee evolves its schema.
ALTER DEFAULT PRIVILEGES IN SCHEMA public
    GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO cogneeuser;
ALTER DEFAULT PRIVILEGES IN SCHEMA public
    GRANT USAGE, SELECT ON SEQUENCES TO cogneeuser;

-- ----------------------------------------------------------------------------
-- OPTIONAL (simplest, most robust for a DEDICATED app database): instead of
-- the piecemeal grants above, just make cogneeuser the owner. Then it can do
-- everything (create/alter/drop/DML) with no further grants. Uncomment to use:
--
-- ALTER DATABASE cognee OWNER TO cogneeuser;
-- ALTER SCHEMA public OWNER TO cogneeuser;
-- ----------------------------------------------------------------------------

-- 5. Verify what cogneeuser can now do on schema public.
SELECT
    has_schema_privilege('cogneeuser', 'public', 'CREATE') AS can_create,
    has_schema_privilege('cogneeuser', 'public', 'USAGE')  AS can_use;
