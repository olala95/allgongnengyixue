-- P0-A08 legacy Consent baseline: READ-ONLY METADATA ONLY.
-- Run only with a dedicated read-only database role approved by M01/M00.
-- Never run this against production with an administrator account.
-- This script does not read consent/grant row contents and performs no DDL/DML.

SET default_transaction_read_only = on;
SET statement_timeout = '30s';
SET lock_timeout = '2s';
BEGIN READ ONLY;

SELECT
    current_database() AS database_name,
    version() AS server_version,
    current_user AS current_role,
    session_user AS session_role,
    current_setting('transaction_read_only') AS transaction_read_only,
    clock_timestamp() AS captured_at;

-- Table presence and schema.
SELECT
    table_schema,
    table_name,
    table_type
FROM information_schema.tables
WHERE table_name IN ('m01_consents', 'm01_subject_grants')
ORDER BY table_schema, table_name;

-- Exact column/type/nullability/default/generated-column metadata.
SELECT
    table_schema,
    table_name,
    ordinal_position,
    column_name,
    data_type,
    udt_schema,
    udt_name,
    character_maximum_length,
    numeric_precision,
    numeric_scale,
    is_nullable,
    column_default,
    is_identity,
    identity_generation,
    is_generated,
    generation_expression
FROM information_schema.columns
WHERE table_name IN ('m01_consents', 'm01_subject_grants')
ORDER BY table_schema, table_name, ordinal_position;

-- PK/FK/UNIQUE/CHECK and other table constraints.
SELECT
    ns.nspname AS table_schema,
    cls.relname AS table_name,
    con.conname AS constraint_name,
    con.contype AS constraint_type,
    pg_get_constraintdef(con.oid, true) AS constraint_definition,
    con.convalidated AS is_validated
FROM pg_constraint con
JOIN pg_class cls ON cls.oid = con.conrelid
JOIN pg_namespace ns ON ns.oid = cls.relnamespace
WHERE cls.relname IN ('m01_consents', 'm01_subject_grants')
ORDER BY ns.nspname, cls.relname, con.conname;

-- Indexes.
SELECT
    schemaname,
    tablename,
    indexname,
    indexdef
FROM pg_indexes
WHERE tablename IN ('m01_consents', 'm01_subject_grants')
ORDER BY schemaname, tablename, indexname;

-- Triggers (definitions only; no trigger execution).
SELECT
    ns.nspname AS table_schema,
    cls.relname AS table_name,
    trg.tgname AS trigger_name,
    trg.tgenabled AS enabled_state,
    pg_get_triggerdef(trg.oid, true) AS trigger_definition
FROM pg_trigger trg
JOIN pg_class cls ON cls.oid = trg.tgrelid
JOIN pg_namespace ns ON ns.oid = cls.relnamespace
WHERE NOT trg.tgisinternal
  AND cls.relname IN ('m01_consents', 'm01_subject_grants')
ORDER BY ns.nspname, cls.relname, trg.tgname;

-- RLS flags and policies.
SELECT
    ns.nspname AS table_schema,
    cls.relname AS table_name,
    cls.relrowsecurity AS row_level_security_enabled,
    cls.relforcerowsecurity AS force_row_level_security
FROM pg_class cls
JOIN pg_namespace ns ON ns.oid = cls.relnamespace
WHERE cls.relkind IN ('r', 'p')
  AND cls.relname IN ('m01_consents', 'm01_subject_grants')
ORDER BY ns.nspname, cls.relname;

SELECT
    schemaname,
    tablename,
    policyname,
    permissive,
    roles,
    cmd,
    qual,
    with_check
FROM pg_policies
WHERE tablename IN ('m01_consents', 'm01_subject_grants')
ORDER BY schemaname, tablename, policyname;

-- Grants and ownership metadata.
SELECT
    table_schema,
    table_name,
    grantee,
    privilege_type,
    is_grantable,
    with_hierarchy
FROM information_schema.role_table_grants
WHERE table_name IN ('m01_consents', 'm01_subject_grants')
ORDER BY table_schema, table_name, grantee, privilege_type;

SELECT
    ns.nspname AS table_schema,
    cls.relname AS table_name,
    pg_get_userbyid(cls.relowner) AS table_owner,
    cls.relkind AS relation_kind
FROM pg_class cls
JOIN pg_namespace ns ON ns.oid = cls.relnamespace
WHERE cls.relname IN ('m01_consents', 'm01_subject_grants')
ORDER BY ns.nspname, cls.relname;

-- Approximate row counts only. No row values are read.
SELECT
    schemaname,
    relname AS table_name,
    n_live_tup AS approximate_live_rows,
    n_dead_tup AS approximate_dead_rows,
    last_analyze,
    last_autoanalyze
FROM pg_stat_user_tables
WHERE relname IN ('m01_consents', 'm01_subject_grants')
ORDER BY schemaname, relname;

-- Locate Alembic version tables. If present, the authorized DB Owner may run
-- SELECT version_num FROM <discovered_schema>.alembic_version separately.
-- This avoids assuming that the version table is in public.
SELECT
    table_schema,
    table_name
FROM information_schema.tables
WHERE table_name = 'alembic_version'
ORDER BY table_schema;

-- Installed extension metadata may affect the baseline and must be recorded.
SELECT
    extname,
    extversion,
    n.nspname AS extension_schema
FROM pg_extension e
JOIN pg_namespace n ON n.oid = e.extnamespace
ORDER BY extname;

COMMIT;

-- Required operator follow-up:
-- 1. Confirm the connecting role is read-only and no write statement was run.
-- 2. For each discovered Alembic version table, capture its revision identifiers.
-- 3. Do not query Consent/Grant payloads or export individual user rows.
-- 4. Store output with database alias, version, capture time, script SHA and reviewer.
-- 5. This report is evidence for a CR; it is not migration approval.
