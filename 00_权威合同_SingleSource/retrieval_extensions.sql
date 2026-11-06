-- LEGACY_DISABLED: RETAINED FOR AUDIT ONLY; NEVER EXECUTE.
-- Canonical candidate entry is m16_retrieval_extensions.sql.
-- This file targeted the legacy m16_knowledge_chunks corpus and is not a
-- deployment path for the current m16_kb_canonical_chunks model.
-- Owner approval and synthetic PG16 extension validation are still required.
DO $$
BEGIN
 RAISE EXCEPTION 'LEGACY_DISABLED: use the approved M16 canonical deployment process; this file must never be executed';
END $$;
