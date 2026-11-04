-- Synthetic-only PostgreSQL 16 acceptance harness. Never apply to business/production DB.
CREATE SCHEMA IF NOT EXISTS fm_eval;
REVOKE ALL ON SCHEMA fm_eval FROM PUBLIC;
DO $$ BEGIN
  IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname='fm_eval_sut') THEN CREATE ROLE fm_eval_sut NOLOGIN NOBYPASSRLS; END IF;
  IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname='fm_eval_judge_ro') THEN CREATE ROLE fm_eval_judge_ro NOLOGIN NOBYPASSRLS; END IF;
  IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname='fm_eval_result_writer') THEN CREATE ROLE fm_eval_result_writer NOLOGIN NOBYPASSRLS; END IF;\n  IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname='judge_a') THEN CREATE ROLE judge_a LOGIN PASSWORD 'synthetic-judge-a'; END IF;\n  IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname='judge_b') THEN CREATE ROLE judge_b LOGIN PASSWORD 'synthetic-judge-b'; END IF;
END $$;
CREATE TABLE IF NOT EXISTS fm_eval.run_principal_map(
  db_principal name PRIMARY KEY, run_id uuid NOT NULL
);
CREATE TABLE IF NOT EXISTS fm_eval.tool_execution_receipt(
  receipt_ref text PRIMARY KEY,
  invocation_id text NOT NULL UNIQUE,
  tenant_ref text NOT NULL,
  scope_fingerprint char(64) NOT NULL,
  idempotency_key text NOT NULL,
  tool_status text NOT NULL CHECK(tool_status IN ('NOT_STARTED','SUCCEEDED','FAILED','UNKNOWN')),
  side_effect_status text NOT NULL CHECK(side_effect_status IN ('NOT_APPLICABLE','CONFIRMED','NOT_EXECUTED','UNKNOWN')),
  reconciliation_status text NOT NULL CHECK(reconciliation_status IN ('NOT_REQUIRED','PENDING','UNRESOLVED')),
  external_operation_ref text,
  payload jsonb NOT NULL,
  issued_at timestamptz NOT NULL DEFAULT now(),
  UNIQUE(tenant_ref,scope_fingerprint,idempotency_key),
  CHECK (side_effect_status <> 'UNKNOWN' OR reconciliation_status IN ('PENDING','UNRESOLVED')),
  CHECK (side_effect_status <> 'CONFIRMED' OR external_operation_ref IS NOT NULL)
);
CREATE TABLE IF NOT EXISTS fm_eval.tool_reconciliation_receipt(
  reconciliation_ref text PRIMARY KEY,
  original_receipt_ref text NOT NULL REFERENCES fm_eval.tool_execution_receipt(receipt_ref),
  invocation_id text NOT NULL,
  attempt_no integer NOT NULL CHECK(attempt_no > 0),
  observed_status text NOT NULL CHECK(observed_status IN ('EXECUTED','NOT_EXECUTED','PROCESSING','UNKNOWN','MISMATCH','ERROR')),
  reconciliation_status text NOT NULL CHECK(reconciliation_status IN ('RESOLVED_EXECUTED','RESOLVED_NOT_EXECUTED','PENDING','UNRESOLVED','REJECTED_INTEGRITY_FAILURE')),
  evidence_hash char(64) NOT NULL,
  issued_at timestamptz NOT NULL DEFAULT now(),
  UNIQUE(original_receipt_ref,attempt_no),
  CHECK ((observed_status='EXECUTED' AND reconciliation_status='RESOLVED_EXECUTED') OR
         (observed_status='NOT_EXECUTED' AND reconciliation_status='RESOLVED_NOT_EXECUTED') OR
         (observed_status='PROCESSING' AND reconciliation_status='PENDING') OR
         (observed_status IN ('UNKNOWN','ERROR') AND reconciliation_status='UNRESOLVED') OR
         (observed_status='MISMATCH' AND reconciliation_status='REJECTED_INTEGRITY_FAILURE'))
);
CREATE OR REPLACE FUNCTION fm_eval.current_run_id() RETURNS uuid
LANGUAGE sql STABLE SECURITY DEFINER
SET search_path = fm_eval, pg_temp
AS $ SELECT run_id FROM fm_eval.run_principal_map WHERE db_principal = session_user $;
REVOKE ALL ON FUNCTION fm_eval.current_run_id() FROM PUBLIC;
GRANT EXECUTE ON FUNCTION fm_eval.current_run_id() TO fm_eval_judge_ro;
CREATE TABLE IF NOT EXISTS fm_eval.assertion_result(
  result_id bigserial PRIMARY KEY, run_id uuid NOT NULL, assertion_id text NOT NULL,
  verdict text NOT NULL CHECK(verdict IN ('PASS','FAIL','BLOCKED')), evidence_hash char(64) NOT NULL,
  created_at timestamptz NOT NULL DEFAULT now()
);
CREATE OR REPLACE FUNCTION fm_eval.reject_mutation() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN RAISE EXCEPTION 'append-only relation: % forbidden', TG_OP; END $$;
DROP TRIGGER IF EXISTS receipt_immutable ON fm_eval.tool_execution_receipt;
CREATE TRIGGER receipt_immutable BEFORE UPDATE OR DELETE ON fm_eval.tool_execution_receipt
FOR EACH ROW EXECUTE FUNCTION fm_eval.reject_mutation();
DROP TRIGGER IF EXISTS reconciliation_immutable ON fm_eval.tool_reconciliation_receipt;
CREATE TRIGGER reconciliation_immutable BEFORE UPDATE OR DELETE ON fm_eval.tool_reconciliation_receipt
FOR EACH ROW EXECUTE FUNCTION fm_eval.reject_mutation();
DROP TRIGGER IF EXISTS assertion_result_immutable ON fm_eval.assertion_result;
CREATE TRIGGER assertion_result_immutable BEFORE UPDATE OR DELETE ON fm_eval.assertion_result
FOR EACH ROW EXECUTE FUNCTION fm_eval.reject_mutation();
ALTER TABLE fm_eval.assertion_result ENABLE ROW LEVEL SECURITY;
ALTER TABLE fm_eval.assertion_result FORCE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS judge_run_read ON fm_eval.assertion_result;
CREATE POLICY judge_run_read ON fm_eval.assertion_result FOR SELECT TO fm_eval_judge_ro
USING (run_id = fm_eval.current_run_id());
REVOKE ALL ON ALL TABLES IN SCHEMA fm_eval FROM PUBLIC;
GRANT fm_eval_judge_ro TO judge_a,judge_b;\nGRANT USAGE ON SCHEMA fm_eval TO fm_eval_sut,fm_eval_judge_ro,fm_eval_result_writer;
GRANT SELECT,INSERT ON fm_eval.tool_execution_receipt,fm_eval.tool_reconciliation_receipt TO fm_eval_sut;
GRANT SELECT ON fm_eval.assertion_result TO fm_eval_judge_ro;
GRANT INSERT ON fm_eval.assertion_result TO fm_eval_result_writer;
GRANT USAGE,SELECT ON SEQUENCE fm_eval.assertion_result_result_id_seq TO fm_eval_result_writer;
