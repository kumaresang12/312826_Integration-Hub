-- ============================================================================
-- stamp_alembic_head.sql
-- ----------------------------------------------------------------------------
-- Purpose: the manual SQL equivalent of `alembic stamp head` for cognee.
--
-- WHEN to run this:
--   You started the cognee server with SKIP_RELATIONAL_MIGRATIONS=true (or
--   COGNEE_SKIP_ALEMBIC_MIGRATIONS=true). That skip path still ran
--   Base.metadata.create_all(), so on a FRESH database the full current schema
--   (cognee 1.1.0) already exists. The ONLY thing missing is the Alembic
--   "version stamp" row that records which migration the DB is at.
--
--   Run this once (e.g. in pgAdmin, connected to your cognee_db) to record
--   that the schema is already at HEAD. After this, a future
--   `alembic upgrade head` sees the DB is current and does nothing — it will
--   NOT try to re-create the tables create_all() already made.
--
-- WHEN *NOT* to run this:
--   If you have an OLD, already-populated cognee DB created by an EARLIER
--   cognee version and you need to MIGRATE it forward, do NOT stamp. Instead
--   run the real migrations via the launcher with the skip flag OFF
--   (SKIP_RELATIONAL_MIGRATIONS=false), which executes the tested in-process
--   alembic runner. Stamping an out-of-date schema would hide the fact that
--   columns/tables are missing.
--
-- HEAD revision below (24f5d4f64d0d = add_session_lifecycle_tables) is the
-- single leaf of cognee 1.1.0's LINEAR migration chain. If you upgrade the
-- cognee package, re-derive HEAD (the revision that is never any other
-- migration's down_revision) and update the value below.
-- ============================================================================

-- 1. Ensure the alembic bookkeeping table exists (alembic's standard shape).
CREATE TABLE IF NOT EXISTS alembic_version (
    version_num VARCHAR(32) NOT NULL,
    CONSTRAINT alembic_version_pkc PRIMARY KEY (version_num)
);

-- 2. Record HEAD as the current version (idempotent: clear any old stamp first).
DELETE FROM alembic_version;
INSERT INTO alembic_version (version_num) VALUES ('24f5d4f64d0d');

-- 3. Verify.
SELECT version_num AS stamped_head FROM alembic_version;
