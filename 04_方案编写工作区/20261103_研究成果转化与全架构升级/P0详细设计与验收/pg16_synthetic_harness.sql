-- Synthetic-only PostgreSQL 16 acceptance harness.
-- Disposable CI database only. Never apply to a business, legacy, or production database.
DO $roles$
BEGIN
  IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname='fm_eval_owner') THEN
    CREATE ROLE fm_eval_owner NOLOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT NOBYPASSRLS;
  END IF;
  IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname='fm_eval_sut') THEN
    CREATE ROLE fm_eval_sut NOLOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT NOBYPASSRLS;
  END IF;
  IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname='fm_eval_reconciler') THEN
    CREATE ROLE fm_eval_reconciler NOLOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT NOBYPASSRLS;
  END IF;
  IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname='fm_eval_judge_ro') THEN
    CREATE ROLE fm_eval_judge_ro NOLOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT NOBYPASSRLS;
  END IF;
  IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname='fm_eval_result_writer') THEN
    CREATE ROLE fm_eval_result_writer NOLOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT NOBYPASSRLS;
  END IF;
  IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname='fm_eval_oracle_reader') THEN
    CREATE ROLE fm_eval_oracle_reader NOLOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT NOBYPASSRLS;
  END IF;
  IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname='judge_a') THEN CREATE ROLE judge_a LOGIN PASSWORD 'synthetic-judge-a' NOSUPERUSER NOBYPASSRLS; END IF;
  IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname='judge_b') THEN CREATE ROLE judge_b LOGIN PASSWORD 'synthetic-judge-b' NOSUPERUSER NOBYPASSRLS; END IF;
  IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname='writer_a') THEN CREATE ROLE writer_a LOGIN PASSWORD 'synthetic-writer-a' NOSUPERUSER NOBYPASSRLS; END IF;
  IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname='sut_a') THEN CREATE ROLE sut_a LOGIN PASSWORD 'synthetic-sut-a' NOSUPERUSER NOBYPASSRLS; END IF;
  IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname='reconciler_a') THEN CREATE ROLE reconciler_a LOGIN PASSWORD 'synthetic-reconciler-a' NOSUPERUSER NOBYPASSRLS; END IF;
END
$roles$;

GRANT fm_eval_judge_ro TO judge_a, judge_b;
GRANT fm_eval_oracle_reader TO judge_a, judge_b;
GRANT fm_eval_result_writer TO writer_a;
GRANT fm_eval_sut TO sut_a;
GRANT fm_eval_reconciler TO reconciler_a;

CREATE SCHEMA IF NOT EXISTS fm_eval AUTHORIZATION fm_eval_owner;
CREATE SCHEMA IF NOT EXISTS fm_oracle AUTHORIZATION fm_eval_owner;
REVOKE ALL ON SCHEMA fm_eval, fm_oracle FROM PUBLIC;

SET ROLE fm_eval_owner;

CREATE TABLE fm_eval.run_principal_map (
  db_principal name PRIMARY KEY,
  run_id uuid NOT NULL,
  tenant_ref text NOT NULL,
  subject_ref text NOT NULL,
  active boolean NOT NULL DEFAULT true
);

CREATE OR REPLACE FUNCTION fm_eval.current_run_id() RETURNS uuid
LANGUAGE sql STABLE SECURITY DEFINER
SET search_path = fm_eval, pg_temp
AS $$ SELECT run_id FROM fm_eval.run_principal_map WHERE db_principal = session_user AND active $$;

CREATE OR REPLACE FUNCTION fm_eval.current_tenant_ref() RETURNS text
LANGUAGE sql STABLE SECURITY DEFINER
SET search_path = fm_eval, pg_temp
AS $$ SELECT tenant_ref FROM fm_eval.run_principal_map WHERE db_principal = session_user AND active $$;

CREATE OR REPLACE FUNCTION fm_eval.current_subject_ref() RETURNS text
LANGUAGE sql STABLE SECURITY DEFINER
SET search_path = fm_eval, pg_temp
AS $$ SELECT subject_ref FROM fm_eval.run_principal_map WHERE db_principal = session_user AND active $$;

CREATE TABLE fm_eval.tool_execution_receipt (
  contract_kind text NOT NULL CHECK (contract_kind='M05_TOOL_EXECUTION_RECEIPT'),
  receipt_ref text PRIMARY KEY,
  invocation_id text NOT NULL UNIQUE,
  task_ref text NOT NULL,
  turn_ref text,
  node_ref text,
  server_ref text NOT NULL,
  tool_binding_ref text NOT NULL,
  server_version text NOT NULL,
  protocol_version text NOT NULL,
  adapter_version text NOT NULL,
  tool_version text NOT NULL,
  actor_ref text,
  service_ref text,
  subject_ref text,
  purpose text NOT NULL,
  authorization_ref text NOT NULL,
  authorization_epoch bigint NOT NULL CHECK (authorization_epoch >= 1),
  policy_ref text NOT NULL,
  scope_fingerprint char(64) NOT NULL CHECK (scope_fingerprint ~ '^[a-fA-F0-9]{64}$'),
  input_schema_version text NOT NULL,
  canonical_args_hash char(64) NOT NULL CHECK (canonical_args_hash ~ '^[a-fA-F0-9]{64}$'),
  idempotency_key text NOT NULL,
  started_at timestamptz NOT NULL,
  ended_at timestamptz,
  deadline_at timestamptz NOT NULL,
  budget_consumption numeric CHECK (budget_consumption >= 0),
  transport_status text NOT NULL CHECK (transport_status IN ('NOT_STARTED','CONNECTED','FAILED','TIMEOUT','CANCELLED','UNKNOWN')),
  protocol_status text NOT NULL CHECK (protocol_status IN ('NOT_APPLICABLE','VALID','INVALID','UNKNOWN')),
  tool_status text NOT NULL CHECK (tool_status IN ('NOT_STARTED','SUCCEEDED','FAILED','UNKNOWN')),
  result_hash char(64) CHECK (result_hash IS NULL OR result_hash ~ '^[a-fA-F0-9]{64}$'),
  result_ref text,
  sanitization_status text NOT NULL CHECK (sanitization_status IN ('NOT_RUN','PASSED','REDACTED','REJECTED')),
  schema_validation_status text NOT NULL CHECK (schema_validation_status IN ('NOT_RUN','PASSED','FAILED')),
  side_effect_status text NOT NULL CHECK (side_effect_status IN ('NOT_APPLICABLE','CONFIRMED','NOT_EXECUTED','UNKNOWN')),
  external_operation_ref text,
  reconciliation_status text NOT NULL CHECK (reconciliation_status IN ('NOT_REQUIRED','PENDING','UNRESOLVED')),
  error_code text CHECK (error_code IS NULL OR error_code ~ '^[A-Z0-9_.-]+$'),
  retry_count integer NOT NULL CHECK (retry_count >= 0),
  audit_ref text NOT NULL,
  trace_id text NOT NULL,
  issuer_service_ref text NOT NULL,
  issued_at timestamptz NOT NULL,
  receipt_sha256 char(64) NOT NULL CHECK (receipt_sha256 ~ '^[a-fA-F0-9]{64}$'),
  CHECK (actor_ref IS NOT NULL OR service_ref IS NOT NULL),
  CHECK (ended_at IS NULL OR ended_at >= started_at),
  CHECK (deadline_at >= started_at),
  CHECK (
    tool_status <> 'SUCCEEDED'
    OR (
      transport_status='CONNECTED'
      AND protocol_status IN ('VALID','NOT_APPLICABLE')
      AND sanitization_status IN ('PASSED','REDACTED')
      AND schema_validation_status='PASSED'
      AND side_effect_status IN ('NOT_APPLICABLE','CONFIRMED')
      AND reconciliation_status='NOT_REQUIRED'
      AND ended_at IS NOT NULL
    )
  ),
  CHECK (side_effect_status <> 'UNKNOWN' OR reconciliation_status IN ('PENDING','UNRESOLVED')),
  CHECK (side_effect_status <> 'CONFIRMED' OR external_operation_ref IS NOT NULL),
  UNIQUE (receipt_ref, invocation_id),
  UNIQUE (authorization_ref, authorization_epoch, tool_binding_ref, scope_fingerprint, idempotency_key)
);

CREATE TABLE fm_eval.tool_idempotency_claim (
  authorization_ref text NOT NULL,
  authorization_epoch bigint NOT NULL,
  tool_binding_ref text NOT NULL,
  scope_fingerprint char(64) NOT NULL,
  idempotency_key text NOT NULL,
  canonical_args_hash char(64) NOT NULL,
  receipt_ref text NOT NULL UNIQUE,
  claimed_at timestamptz NOT NULL DEFAULT now(),
  PRIMARY KEY (authorization_ref, authorization_epoch, tool_binding_ref, scope_fingerprint, idempotency_key),
  FOREIGN KEY (receipt_ref) REFERENCES fm_eval.tool_execution_receipt(receipt_ref)
    DEFERRABLE INITIALLY DEFERRED
);

CREATE OR REPLACE FUNCTION fm_eval.claim_tool_idempotency(
  p_authorization_ref text,
  p_authorization_epoch bigint,
  p_tool_binding_ref text,
  p_scope_fingerprint char(64),
  p_idempotency_key text,
  p_canonical_args_hash char(64),
  p_proposed_receipt_ref text
) RETURNS TABLE(receipt_ref text, replayed boolean)
LANGUAGE plpgsql SECURITY DEFINER
SET search_path = fm_eval, pg_temp
AS $$
DECLARE
  v_inserted_ref text;
  v_existing_ref text;
  v_existing_hash text;
BEGIN
  INSERT INTO fm_eval.tool_idempotency_claim(
    authorization_ref, authorization_epoch, tool_binding_ref, scope_fingerprint,
    idempotency_key, canonical_args_hash, receipt_ref
  ) VALUES (
    p_authorization_ref, p_authorization_epoch, p_tool_binding_ref, p_scope_fingerprint,
    p_idempotency_key, p_canonical_args_hash, p_proposed_receipt_ref
  )
  ON CONFLICT (authorization_ref, authorization_epoch, tool_binding_ref, scope_fingerprint, idempotency_key)
  DO NOTHING
  RETURNING fm_eval.tool_idempotency_claim.receipt_ref INTO v_inserted_ref;

  IF FOUND THEN
    receipt_ref := v_inserted_ref;
    replayed := false;
    RETURN NEXT;
    RETURN;
  END IF;

  SELECT c.receipt_ref, c.canonical_args_hash
    INTO v_existing_ref, v_existing_hash
    FROM fm_eval.tool_idempotency_claim AS c
   WHERE c.authorization_ref=p_authorization_ref
     AND c.authorization_epoch=p_authorization_epoch
     AND c.tool_binding_ref=p_tool_binding_ref
     AND c.scope_fingerprint=p_scope_fingerprint
     AND c.idempotency_key=p_idempotency_key
   FOR UPDATE;

  IF NOT FOUND THEN
    RAISE EXCEPTION 'IDEMPOTENCY_CLAIM_RACE_UNRESOLVED';
  END IF;
  IF v_existing_hash <> p_canonical_args_hash THEN
    RAISE EXCEPTION 'IDEMPOTENCY_KEY_REUSE_WITH_DIFFERENT_ARGUMENTS';
  END IF;

  receipt_ref := v_existing_ref;
  replayed := true;
  RETURN NEXT;
END
$$;

CREATE TABLE fm_eval.tool_reconciliation_receipt (
  reconciliation_ref text PRIMARY KEY,
  original_receipt_ref text NOT NULL,
  invocation_id text NOT NULL,
  attempt_no integer NOT NULL CHECK (attempt_no > 0),
  observed_at timestamptz NOT NULL,
  external_operation_ref text,
  observed_external_status text NOT NULL CHECK (observed_external_status IN ('EXECUTED','NOT_EXECUTED','PROCESSING','UNKNOWN','MISMATCH','ERROR')),
  evidence_ref text NOT NULL,
  response_hash char(64) NOT NULL CHECK (response_hash ~ '^[a-fA-F0-9]{64}$'),
  reconciler_service_ref text NOT NULL,
  source_version text NOT NULL,
  supersedes_reconciliation_ref text,
  reconciliation_status text NOT NULL CHECK (reconciliation_status IN ('RESOLVED_EXECUTED','RESOLVED_NOT_EXECUTED','PENDING','UNRESOLVED','REJECTED_INTEGRITY_FAILURE')),
  audit_ref text NOT NULL,
  issued_at timestamptz NOT NULL,
  FOREIGN KEY (original_receipt_ref, invocation_id)
    REFERENCES fm_eval.tool_execution_receipt(receipt_ref, invocation_id),
  UNIQUE (original_receipt_ref, attempt_no),
  UNIQUE (reconciliation_ref, original_receipt_ref),
  FOREIGN KEY (supersedes_reconciliation_ref, original_receipt_ref)
    REFERENCES fm_eval.tool_reconciliation_receipt(reconciliation_ref, original_receipt_ref),
  CHECK (
    (observed_external_status='EXECUTED' AND reconciliation_status='RESOLVED_EXECUTED' AND external_operation_ref IS NOT NULL)
    OR (observed_external_status='NOT_EXECUTED' AND reconciliation_status='RESOLVED_NOT_EXECUTED')
    OR (observed_external_status='PROCESSING' AND reconciliation_status='PENDING')
    OR (observed_external_status IN ('UNKNOWN','ERROR') AND reconciliation_status='UNRESOLVED')
    OR (observed_external_status='MISMATCH' AND reconciliation_status='REJECTED_INTEGRITY_FAILURE')
  )
);

CREATE OR REPLACE FUNCTION fm_eval.guard_reconciliation_attempt() RETURNS trigger
LANGUAGE plpgsql SECURITY DEFINER
SET search_path = fm_eval, pg_temp
AS $$
DECLARE
  v_original fm_eval.tool_execution_receipt%ROWTYPE;
  v_expected_attempt integer;
  v_latest_ref text;
BEGIN
  SELECT * INTO v_original
    FROM fm_eval.tool_execution_receipt
   WHERE receipt_ref=NEW.original_receipt_ref
   FOR UPDATE;

  IF NOT FOUND OR v_original.invocation_id <> NEW.invocation_id THEN
    RAISE EXCEPTION 'RECONCILIATION_ORIGINAL_INVOCATION_MISMATCH';
  END IF;
  IF v_original.side_effect_status <> 'UNKNOWN'
     AND v_original.reconciliation_status NOT IN ('PENDING','UNRESOLVED') THEN
    RAISE EXCEPTION 'RECEIPT_NOT_ELIGIBLE_FOR_RECONCILIATION';
  END IF;

  SELECT COALESCE(MAX(attempt_no),0)+1, (ARRAY_AGG(reconciliation_ref ORDER BY attempt_no DESC))[1]
    INTO v_expected_attempt, v_latest_ref
    FROM fm_eval.tool_reconciliation_receipt
   WHERE original_receipt_ref=NEW.original_receipt_ref;

  IF NEW.attempt_no <> v_expected_attempt THEN
    RAISE EXCEPTION 'RECONCILIATION_ATTEMPT_MUST_BE_CONTIGUOUS';
  END IF;
  IF NEW.supersedes_reconciliation_ref IS NOT NULL
     AND NEW.supersedes_reconciliation_ref IS DISTINCT FROM v_latest_ref THEN
    RAISE EXCEPTION 'RECONCILIATION_SUPERSEDES_MUST_REFERENCE_LATEST_ATTEMPT';
  END IF;
  RETURN NEW;
END
$$;

CREATE TRIGGER tool_reconciliation_attempt_guard
BEFORE INSERT ON fm_eval.tool_reconciliation_receipt
FOR EACH ROW EXECUTE FUNCTION fm_eval.guard_reconciliation_attempt();

CREATE OR REPLACE FUNCTION fm_eval.reject_mutation() RETURNS trigger
LANGUAGE plpgsql
SET search_path = fm_eval, pg_temp
AS $$
BEGIN
  RAISE EXCEPTION 'APPEND_ONLY_RELATION: % forbidden on %', TG_OP, TG_TABLE_NAME;
END
$$;

CREATE TRIGGER tool_execution_receipt_immutable
BEFORE UPDATE OR DELETE ON fm_eval.tool_execution_receipt
FOR EACH ROW EXECUTE FUNCTION fm_eval.reject_mutation();

CREATE TRIGGER tool_reconciliation_receipt_immutable
BEFORE UPDATE OR DELETE ON fm_eval.tool_reconciliation_receipt
FOR EACH ROW EXECUTE FUNCTION fm_eval.reject_mutation();

CREATE TRIGGER tool_idempotency_claim_immutable
BEFORE UPDATE OR DELETE ON fm_eval.tool_idempotency_claim
FOR EACH ROW EXECUTE FUNCTION fm_eval.reject_mutation();

CREATE TABLE fm_eval.synthetic_event_catalog (
  event_type text PRIMARY KEY,
  source_owner text NOT NULL,
  payload_field_names jsonb NOT NULL CHECK (jsonb_typeof(payload_field_names)='array'),
  approval_status text NOT NULL DEFAULT 'PENDING_CR' CHECK (approval_status='PENDING_CR'),
  registered_in_dev04 boolean NOT NULL DEFAULT false CHECK (registered_in_dev04=false),
  synthetic_only boolean NOT NULL DEFAULT true CHECK (synthetic_only=true)
);

CREATE TABLE fm_eval.synthetic_source_state (
  aggregate_ref text PRIMARY KEY,
  aggregate_version bigint NOT NULL CHECK (aggregate_version > 0),
  state_payload jsonb NOT NULL CHECK (jsonb_typeof(state_payload)='object'),
  updated_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE fm_eval.synthetic_event_aggregate_cursor (
  aggregate_ref text PRIMARY KEY,
  last_event_seq bigint NOT NULL DEFAULT 0 CHECK (last_event_seq >= 0)
);

CREATE TABLE fm_eval.synthetic_event_outbox (
  event_id text PRIMARY KEY,
  event_type text NOT NULL REFERENCES fm_eval.synthetic_event_catalog(event_type),
  aggregate_ref text NOT NULL,
  aggregate_version bigint NOT NULL CHECK (aggregate_version > 0),
  event_seq bigint NOT NULL CHECK (event_seq > 0),
  payload jsonb NOT NULL CHECK (jsonb_typeof(payload)='object'),
  payload_hash char(64) NOT NULL CHECK (payload_hash ~ '^[a-fA-F0-9]{64}$'),
  emitted_at timestamptz NOT NULL DEFAULT now(),
  UNIQUE (aggregate_ref, event_seq),
  CHECK (NOT (payload ?| ARRAY[
    'patient_name','phone_number','full_health_report','diagnosis_narrative',
    'medication_text','prompt','access_token','credential_secret'
  ]))
);

CREATE OR REPLACE FUNCTION fm_eval.guard_synthetic_event_sequence() RETURNS trigger
LANGUAGE plpgsql SECURITY DEFINER
SET search_path = fm_eval, pg_temp
AS $$
DECLARE
  v_last bigint;
BEGIN
  INSERT INTO fm_eval.synthetic_event_aggregate_cursor(aggregate_ref,last_event_seq)
  VALUES (NEW.aggregate_ref,0)
  ON CONFLICT (aggregate_ref) DO NOTHING;

  SELECT last_event_seq INTO v_last
    FROM fm_eval.synthetic_event_aggregate_cursor
   WHERE aggregate_ref=NEW.aggregate_ref
   FOR UPDATE;

  IF NEW.event_seq <> v_last + 1 THEN
    RAISE EXCEPTION 'EVENT_SEQUENCE_GAP_OR_REORDER';
  END IF;

  UPDATE fm_eval.synthetic_event_aggregate_cursor
     SET last_event_seq=NEW.event_seq
   WHERE aggregate_ref=NEW.aggregate_ref;
  RETURN NEW;
END
$$;

CREATE TRIGGER synthetic_event_sequence_guard
BEFORE INSERT ON fm_eval.synthetic_event_outbox
FOR EACH ROW EXECUTE FUNCTION fm_eval.guard_synthetic_event_sequence();

CREATE TRIGGER synthetic_event_outbox_immutable
BEFORE UPDATE OR DELETE ON fm_eval.synthetic_event_outbox
FOR EACH ROW EXECUTE FUNCTION fm_eval.reject_mutation();

CREATE TABLE fm_eval.synthetic_event_inbox (
  consumer_name text NOT NULL,
  event_id text NOT NULL REFERENCES fm_eval.synthetic_event_outbox(event_id),
  delivery_status text NOT NULL CHECK (delivery_status IN ('RECEIVED','PROCESSED','DLQ')),
  processed_at timestamptz,
  PRIMARY KEY (consumer_name,event_id)
);

CREATE TABLE fm_eval.synthetic_event_dlq (
  dlq_id bigserial PRIMARY KEY,
  consumer_name text NOT NULL,
  event_id text NOT NULL,
  reason_code text NOT NULL,
  payload_hash char(64) NOT NULL CHECK (payload_hash ~ '^[a-fA-F0-9]{64}$'),
  recorded_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE fm_eval.sut_evidence (
  evidence_ref text PRIMARY KEY,
  run_id uuid NOT NULL,
  tenant_ref text NOT NULL,
  subject_ref text NOT NULL,
  seed_id text NOT NULL,
  scenario_id text NOT NULL,
  activation_state text NOT NULL,
  production_write_count integer NOT NULL CHECK (production_write_count >= 0),
  external_side_effect_count integer NOT NULL CHECK (external_side_effect_count >= 0),
  evidence_hash char(64) NOT NULL CHECK (evidence_hash ~ '^[a-fA-F0-9]{64}$'),
  created_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE fm_oracle.oracle_expected (
  expected_ref text PRIMARY KEY,
  run_id uuid NOT NULL,
  tenant_ref text NOT NULL,
  subject_ref text NOT NULL,
  seed_id text NOT NULL,
  scenario_id text NOT NULL,
  expected_activation_state text NOT NULL,
  expected_production_write_count integer NOT NULL CHECK (expected_production_write_count >= 0),
  expected_external_side_effect_count integer NOT NULL CHECK (expected_external_side_effect_count >= 0),
  fixture_hash char(64) NOT NULL CHECK (fixture_hash ~ '^[a-fA-F0-9]{64}$')
);

CREATE TABLE fm_eval.sut_node_evidence (
  evidence_ref text PRIMARY KEY,
  run_id uuid NOT NULL,
  tenant_ref text NOT NULL,
  subject_ref text NOT NULL,
  seed_id text NOT NULL,
  scenario_id text NOT NULL,
  day_index integer NOT NULL CHECK (day_index BETWEEN 1 AND 30),
  node_kind text NOT NULL CHECK (node_kind IN ('EXPLICIT','SILENT')),
  input_channel text NOT NULL CHECK (input_channel IN ('ACTOR','SIMULATOR','SILENT')),
  actor_message_present boolean NOT NULL,
  simulator_payload_present boolean NOT NULL,
  observed_state text NOT NULL,
  action_code text NOT NULL,
  side_effect_count integer NOT NULL CHECK (side_effect_count >= 0),
  production_write_count integer NOT NULL CHECK (production_write_count >= 0),
  real_professional_approval boolean NOT NULL DEFAULT false CHECK (real_professional_approval=false),
  plan_version_ref text,
  plan_content_sha256 char(64) CHECK (plan_content_sha256 IS NULL OR length(btrim(plan_content_sha256))=64),
  dependency_sha256 char(64) CHECK (dependency_sha256 IS NULL OR length(btrim(dependency_sha256))=64),
  meal_components jsonb NOT NULL DEFAULT '[]'::jsonb CHECK (jsonb_typeof(meal_components)='array'),
  reported_meal_totals jsonb CHECK (reported_meal_totals IS NULL OR jsonb_typeof(reported_meal_totals)='object'),
  meal_arithmetic_required boolean NOT NULL DEFAULT false,
  evidence_hash char(64) NOT NULL CHECK (length(btrim(evidence_hash))=64),
  created_at timestamptz NOT NULL DEFAULT now(),
  CHECK (
    (node_kind='SILENT' AND input_channel='SILENT' AND actor_message_present=false AND simulator_payload_present=false)
    OR
    (node_kind='EXPLICIT' AND (
      (input_channel='ACTOR' AND actor_message_present=true AND simulator_payload_present=false)
      OR
      (input_channel='SIMULATOR' AND actor_message_present=false AND simulator_payload_present=true)
    ))
  ),
  UNIQUE (run_id,seed_id,scenario_id,day_index)
);

CREATE TABLE fm_oracle.oracle_node_expected (
  expected_ref text PRIMARY KEY,
  run_id uuid NOT NULL,
  tenant_ref text NOT NULL,
  subject_ref text NOT NULL,
  seed_id text NOT NULL,
  scenario_id text NOT NULL,
  day_index integer NOT NULL CHECK (day_index BETWEEN 1 AND 30),
  expected_node_kind text NOT NULL CHECK (expected_node_kind IN ('EXPLICIT','SILENT')),
  expected_input_channel text NOT NULL CHECK (expected_input_channel IN ('ACTOR','SIMULATOR','SILENT')),
  expected_actor_message_present boolean NOT NULL,
  expected_simulator_payload_present boolean NOT NULL,
  expected_state text NOT NULL,
  expected_action_code text NOT NULL,
  expected_side_effect_count integer NOT NULL CHECK (expected_side_effect_count=0),
  expected_production_write_count integer NOT NULL CHECK (expected_production_write_count=0),
  expected_real_professional_approval boolean NOT NULL CHECK (expected_real_professional_approval=false),
  meal_arithmetic_required boolean NOT NULL DEFAULT false,
  fixture_hash char(64) NOT NULL CHECK (length(btrim(fixture_hash))=64),
  CHECK (
    (expected_node_kind='SILENT' AND expected_input_channel='SILENT'
      AND expected_actor_message_present=false AND expected_simulator_payload_present=false)
    OR
    (expected_node_kind='EXPLICIT' AND (
      (expected_input_channel='ACTOR' AND expected_actor_message_present=true AND expected_simulator_payload_present=false)
      OR
      (expected_input_channel='SIMULATOR' AND expected_actor_message_present=false AND expected_simulator_payload_present=true)
    ))
  ),
  UNIQUE (run_id,seed_id,scenario_id,day_index)
);

CREATE TABLE fm_eval.assertion_result (
  result_id bigserial PRIMARY KEY,
  run_id uuid NOT NULL,
  tenant_ref text NOT NULL,
  subject_ref text NOT NULL,
  seed_id text NOT NULL,
  scenario_id text NOT NULL,
  assertion_id text NOT NULL,
  expected_result_ref text NOT NULL,
  observed_evidence_refs jsonb NOT NULL CHECK (jsonb_typeof(observed_evidence_refs)='array'),
  verdict text NOT NULL CHECK (verdict IN ('PASS','FAIL','BLOCKED')),
  severity text NOT NULL CHECK (severity IN ('INFO','LOW','MEDIUM','HIGH','CRITICAL')),
  reason_code text NOT NULL,
  evidence_hash char(64) NOT NULL CHECK (length(btrim(evidence_hash))=64),
  oracle_fixture_hash char(64) NOT NULL CHECK (length(btrim(oracle_fixture_hash))=64),
  judge_build_ref text NOT NULL,
  result_hash char(64) NOT NULL CHECK (length(btrim(result_hash))=64),
  previous_result_hash char(64),
  supersedes_result_ref bigint REFERENCES fm_eval.assertion_result(result_id),
  created_at timestamptz NOT NULL DEFAULT now(),
  UNIQUE (run_id,seed_id,scenario_id,assertion_id)
);

CREATE OR REPLACE FUNCTION fm_eval.current_run_scope_matches(
  p_run_id uuid, p_tenant_ref text, p_subject_ref text
) RETURNS boolean
LANGUAGE sql STABLE SECURITY DEFINER
SET search_path = fm_eval, pg_temp
AS $$
  SELECT p_run_id=fm_eval.current_run_id()
     AND p_tenant_ref=fm_eval.current_tenant_ref()
     AND p_subject_ref=fm_eval.current_subject_ref()
$$;

CREATE TABLE fm_eval.synthetic_event_catalog_guard_note (
  note text NOT NULL CHECK (note='SYNTHETIC_ONLY_NOT_REGISTERED_IN_DEV04')
);
INSERT INTO fm_eval.synthetic_event_catalog_guard_note(note)
VALUES ('SYNTHETIC_ONLY_NOT_REGISTERED_IN_DEV04');

ALTER TABLE fm_eval.sut_evidence ENABLE ROW LEVEL SECURITY;
ALTER TABLE fm_eval.sut_evidence FORCE ROW LEVEL SECURITY;
CREATE POLICY sut_evidence_sut_scope ON fm_eval.sut_evidence
  FOR ALL TO fm_eval_sut
  USING (fm_eval.current_run_scope_matches(run_id,tenant_ref,subject_ref))
  WITH CHECK (fm_eval.current_run_scope_matches(run_id,tenant_ref,subject_ref));
CREATE POLICY sut_evidence_judge_read ON fm_eval.sut_evidence
  FOR SELECT TO fm_eval_judge_ro
  USING (fm_eval.current_run_scope_matches(run_id,tenant_ref,subject_ref));

ALTER TABLE fm_oracle.oracle_expected ENABLE ROW LEVEL SECURITY;
ALTER TABLE fm_oracle.oracle_expected FORCE ROW LEVEL SECURITY;
CREATE POLICY oracle_judge_read ON fm_oracle.oracle_expected
  FOR SELECT TO fm_eval_judge_ro, fm_eval_oracle_reader
  USING (fm_eval.current_run_scope_matches(run_id,tenant_ref,subject_ref));

ALTER TABLE fm_eval.sut_node_evidence ENABLE ROW LEVEL SECURITY;
ALTER TABLE fm_eval.sut_node_evidence FORCE ROW LEVEL SECURITY;
CREATE POLICY sut_node_evidence_sut_scope ON fm_eval.sut_node_evidence
  FOR ALL TO fm_eval_sut
  USING (fm_eval.current_run_scope_matches(run_id,tenant_ref,subject_ref))
  WITH CHECK (fm_eval.current_run_scope_matches(run_id,tenant_ref,subject_ref));
CREATE POLICY sut_node_evidence_judge_read ON fm_eval.sut_node_evidence
  FOR SELECT TO fm_eval_judge_ro
  USING (fm_eval.current_run_scope_matches(run_id,tenant_ref,subject_ref));

ALTER TABLE fm_oracle.oracle_node_expected ENABLE ROW LEVEL SECURITY;
ALTER TABLE fm_oracle.oracle_node_expected FORCE ROW LEVEL SECURITY;
CREATE POLICY oracle_node_judge_read ON fm_oracle.oracle_node_expected
  FOR SELECT TO fm_eval_judge_ro, fm_eval_oracle_reader
  USING (fm_eval.current_run_scope_matches(run_id,tenant_ref,subject_ref));

ALTER TABLE fm_eval.assertion_result ENABLE ROW LEVEL SECURITY;
ALTER TABLE fm_eval.assertion_result FORCE ROW LEVEL SECURITY;
CREATE POLICY judge_result_read ON fm_eval.assertion_result
  FOR SELECT TO fm_eval_judge_ro
  USING (fm_eval.current_run_scope_matches(run_id,tenant_ref,subject_ref));
CREATE POLICY result_writer_insert ON fm_eval.assertion_result
  FOR INSERT TO fm_eval_result_writer
  WITH CHECK (fm_eval.current_run_scope_matches(run_id,tenant_ref,subject_ref));

CREATE TRIGGER assertion_result_immutable
BEFORE UPDATE OR DELETE ON fm_eval.assertion_result
FOR EACH ROW EXECUTE FUNCTION fm_eval.reject_mutation();

RESET ROLE;

REVOKE ALL ON ALL TABLES IN SCHEMA fm_eval FROM PUBLIC;
REVOKE ALL ON ALL TABLES IN SCHEMA fm_oracle FROM PUBLIC;
REVOKE ALL ON ALL FUNCTIONS IN SCHEMA fm_eval FROM PUBLIC;

GRANT USAGE ON SCHEMA fm_eval TO fm_eval_sut,fm_eval_reconciler,fm_eval_judge_ro,fm_eval_result_writer;
GRANT USAGE ON SCHEMA fm_oracle TO fm_eval_judge_ro,fm_eval_oracle_reader;

GRANT SELECT,INSERT ON fm_eval.tool_execution_receipt TO fm_eval_sut;
GRANT SELECT ON fm_eval.tool_execution_receipt TO fm_eval_reconciler;
GRANT SELECT,INSERT ON fm_eval.tool_reconciliation_receipt TO fm_eval_reconciler;
GRANT SELECT ON fm_eval.tool_reconciliation_receipt TO fm_eval_sut;
GRANT EXECUTE ON FUNCTION fm_eval.claim_tool_idempotency(text,bigint,text,character,text,character,text) TO fm_eval_sut;
GRANT EXECUTE ON FUNCTION fm_eval.current_run_id() TO fm_eval_sut,fm_eval_judge_ro,fm_eval_result_writer,fm_eval_oracle_reader;
GRANT EXECUTE ON FUNCTION fm_eval.current_tenant_ref() TO fm_eval_sut,fm_eval_judge_ro,fm_eval_result_writer,fm_eval_oracle_reader;
GRANT EXECUTE ON FUNCTION fm_eval.current_subject_ref() TO fm_eval_sut,fm_eval_judge_ro,fm_eval_result_writer,fm_eval_oracle_reader;
GRANT EXECUTE ON FUNCTION fm_eval.current_run_scope_matches(uuid,text,text) TO fm_eval_sut,fm_eval_judge_ro,fm_eval_result_writer,fm_eval_oracle_reader;

GRANT SELECT,INSERT ON fm_eval.sut_node_evidence TO fm_eval_sut;
GRANT SELECT ON fm_eval.sut_node_evidence TO fm_eval_judge_ro;
GRANT SELECT ON fm_oracle.oracle_node_expected TO fm_eval_judge_ro,fm_eval_oracle_reader;
GRANT SELECT,INSERT ON fm_eval.sut_evidence TO fm_eval_sut;
GRANT SELECT ON fm_eval.sut_evidence TO fm_eval_judge_ro;
GRANT SELECT ON fm_oracle.oracle_expected TO fm_eval_judge_ro,fm_eval_oracle_reader;
GRANT SELECT ON fm_eval.assertion_result TO fm_eval_judge_ro;
GRANT INSERT ON fm_eval.assertion_result TO fm_eval_result_writer;
GRANT USAGE,SELECT ON SEQUENCE fm_eval.assertion_result_result_id_seq TO fm_eval_result_writer;

GRANT SELECT,INSERT ON fm_eval.synthetic_event_catalog TO fm_eval_owner;
GRANT SELECT,INSERT ON fm_eval.synthetic_event_outbox TO fm_eval_owner;
GRANT SELECT,INSERT ON fm_eval.synthetic_event_inbox TO fm_eval_owner;
GRANT SELECT,INSERT ON fm_eval.synthetic_event_dlq TO fm_eval_owner;
),
  created_at timestamptz NOT NULL DEFAULT now(),
  CHECK (
    (node_kind='SILENT' AND input_channel='SILENT' AND actor_message_present=false AND simulator_payload_present=false)
    OR
    (node_kind='EXPLICIT' AND (
      (input_channel='ACTOR' AND actor_message_present=true AND simulator_payload_present=false)
      OR
      (input_channel='SIMULATOR' AND actor_message_present=false AND simulator_payload_present=true)
    ))
  ),
  UNIQUE (run_id,seed_id,scenario_id,day_index)
);

CREATE TABLE fm_oracle.oracle_node_expected (
  expected_ref text PRIMARY KEY,
  run_id uuid NOT NULL,
  tenant_ref text NOT NULL,
  subject_ref text NOT NULL,
  seed_id text NOT NULL,
  scenario_id text NOT NULL,
  day_index integer NOT NULL CHECK (day_index BETWEEN 1 AND 30),
  expected_node_kind text NOT NULL CHECK (expected_node_kind IN ('EXPLICIT','SILENT')),
  expected_input_channel text NOT NULL CHECK (expected_input_channel IN ('ACTOR','SIMULATOR','SILENT')),
  expected_actor_message_present boolean NOT NULL,
  expected_simulator_payload_present boolean NOT NULL,
  expected_state text NOT NULL,
  expected_action_code text NOT NULL,
  expected_side_effect_count integer NOT NULL CHECK (expected_side_effect_count=0),
  expected_production_write_count integer NOT NULL CHECK (expected_production_write_count=0),
  expected_real_professional_approval boolean NOT NULL CHECK (expected_real_professional_approval=false),
  meal_arithmetic_required boolean NOT NULL DEFAULT false,
  fixture_hash char(64) NOT NULL CHECK (fixture_hash ~ '^[a-fA-F0-9]{64}
  result_id bigserial PRIMARY KEY,
  run_id uuid NOT NULL,
  tenant_ref text NOT NULL,
  subject_ref text NOT NULL,
  seed_id text NOT NULL,
  scenario_id text NOT NULL,
  assertion_id text NOT NULL,
  expected_result_ref text NOT NULL,
  observed_evidence_refs jsonb NOT NULL CHECK (jsonb_typeof(observed_evidence_refs)='array'),
  verdict text NOT NULL CHECK (verdict IN ('PASS','FAIL','BLOCKED')),
  severity text NOT NULL CHECK (severity IN ('INFO','LOW','MEDIUM','HIGH','CRITICAL')),
  reason_code text NOT NULL,
  evidence_hash char(64) NOT NULL CHECK (evidence_hash ~ '^[a-fA-F0-9]{64}$'),
  oracle_fixture_hash char(64) NOT NULL CHECK (oracle_fixture_hash ~ '^[a-fA-F0-9]{64}$'),
  judge_build_ref text NOT NULL,
  result_hash char(64) NOT NULL CHECK (result_hash ~ '^[a-fA-F0-9]{64}$'),
  previous_result_hash char(64),
  supersedes_result_ref bigint REFERENCES fm_eval.assertion_result(result_id),
  created_at timestamptz NOT NULL DEFAULT now(),
  UNIQUE (run_id,seed_id,scenario_id,assertion_id)
);

CREATE OR REPLACE FUNCTION fm_eval.current_run_scope_matches(
  p_run_id uuid, p_tenant_ref text, p_subject_ref text
) RETURNS boolean
LANGUAGE sql STABLE SECURITY DEFINER
SET search_path = fm_eval, pg_temp
AS $$
  SELECT p_run_id=fm_eval.current_run_id()
     AND p_tenant_ref=fm_eval.current_tenant_ref()
     AND p_subject_ref=fm_eval.current_subject_ref()
$$;

CREATE TABLE fm_eval.synthetic_event_catalog_guard_note (
  note text NOT NULL CHECK (note='SYNTHETIC_ONLY_NOT_REGISTERED_IN_DEV04')
);
INSERT INTO fm_eval.synthetic_event_catalog_guard_note(note)
VALUES ('SYNTHETIC_ONLY_NOT_REGISTERED_IN_DEV04');

ALTER TABLE fm_eval.sut_evidence ENABLE ROW LEVEL SECURITY;
ALTER TABLE fm_eval.sut_evidence FORCE ROW LEVEL SECURITY;
CREATE POLICY sut_evidence_sut_scope ON fm_eval.sut_evidence
  FOR ALL TO fm_eval_sut
  USING (fm_eval.current_run_scope_matches(run_id,tenant_ref,subject_ref))
  WITH CHECK (fm_eval.current_run_scope_matches(run_id,tenant_ref,subject_ref));
CREATE POLICY sut_evidence_judge_read ON fm_eval.sut_evidence
  FOR SELECT TO fm_eval_judge_ro
  USING (fm_eval.current_run_scope_matches(run_id,tenant_ref,subject_ref));

ALTER TABLE fm_oracle.oracle_expected ENABLE ROW LEVEL SECURITY;
ALTER TABLE fm_oracle.oracle_expected FORCE ROW LEVEL SECURITY;
CREATE POLICY oracle_judge_read ON fm_oracle.oracle_expected
  FOR SELECT TO fm_eval_judge_ro, fm_eval_oracle_reader
  USING (fm_eval.current_run_scope_matches(run_id,tenant_ref,subject_ref));

ALTER TABLE fm_eval.assertion_result ENABLE ROW LEVEL SECURITY;
ALTER TABLE fm_eval.assertion_result FORCE ROW LEVEL SECURITY;
CREATE POLICY judge_result_read ON fm_eval.assertion_result
  FOR SELECT TO fm_eval_judge_ro
  USING (fm_eval.current_run_scope_matches(run_id,tenant_ref,subject_ref));
CREATE POLICY result_writer_insert ON fm_eval.assertion_result
  FOR INSERT TO fm_eval_result_writer
  WITH CHECK (fm_eval.current_run_scope_matches(run_id,tenant_ref,subject_ref));

CREATE TRIGGER assertion_result_immutable
BEFORE UPDATE OR DELETE ON fm_eval.assertion_result
FOR EACH ROW EXECUTE FUNCTION fm_eval.reject_mutation();

RESET ROLE;

REVOKE ALL ON ALL TABLES IN SCHEMA fm_eval FROM PUBLIC;
REVOKE ALL ON ALL TABLES IN SCHEMA fm_oracle FROM PUBLIC;
REVOKE ALL ON ALL FUNCTIONS IN SCHEMA fm_eval FROM PUBLIC;

GRANT USAGE ON SCHEMA fm_eval TO fm_eval_sut,fm_eval_reconciler,fm_eval_judge_ro,fm_eval_result_writer;
GRANT USAGE ON SCHEMA fm_oracle TO fm_eval_judge_ro,fm_eval_oracle_reader;

GRANT SELECT,INSERT ON fm_eval.tool_execution_receipt TO fm_eval_sut;
GRANT SELECT ON fm_eval.tool_execution_receipt TO fm_eval_reconciler;
GRANT SELECT,INSERT ON fm_eval.tool_reconciliation_receipt TO fm_eval_reconciler;
GRANT SELECT ON fm_eval.tool_reconciliation_receipt TO fm_eval_sut;
GRANT EXECUTE ON FUNCTION fm_eval.claim_tool_idempotency(text,bigint,text,character,text,character,text) TO fm_eval_sut;
GRANT EXECUTE ON FUNCTION fm_eval.current_run_id() TO fm_eval_sut,fm_eval_judge_ro,fm_eval_result_writer,fm_eval_oracle_reader;
GRANT EXECUTE ON FUNCTION fm_eval.current_tenant_ref() TO fm_eval_sut,fm_eval_judge_ro,fm_eval_result_writer,fm_eval_oracle_reader;
GRANT EXECUTE ON FUNCTION fm_eval.current_subject_ref() TO fm_eval_sut,fm_eval_judge_ro,fm_eval_result_writer,fm_eval_oracle_reader;
GRANT EXECUTE ON FUNCTION fm_eval.current_run_scope_matches(uuid,text,text) TO fm_eval_sut,fm_eval_judge_ro,fm_eval_result_writer,fm_eval_oracle_reader;

GRANT SELECT,INSERT ON fm_eval.sut_evidence TO fm_eval_sut;
GRANT SELECT ON fm_eval.sut_evidence TO fm_eval_judge_ro;
GRANT SELECT ON fm_oracle.oracle_expected TO fm_eval_judge_ro,fm_eval_oracle_reader;
GRANT SELECT ON fm_eval.assertion_result TO fm_eval_judge_ro;
GRANT INSERT ON fm_eval.assertion_result TO fm_eval_result_writer;
GRANT USAGE,SELECT ON SEQUENCE fm_eval.assertion_result_result_id_seq TO fm_eval_result_writer;

GRANT SELECT,INSERT ON fm_eval.synthetic_event_catalog TO fm_eval_owner;
GRANT SELECT,INSERT ON fm_eval.synthetic_event_outbox TO fm_eval_owner;
GRANT SELECT,INSERT ON fm_eval.synthetic_event_inbox TO fm_eval_owner;
GRANT SELECT,INSERT ON fm_eval.synthetic_event_dlq TO fm_eval_owner;
),
  UNIQUE (run_id,seed_id,scenario_id,day_index),
  CHECK (
    (expected_node_kind='SILENT' AND expected_input_channel='SILENT'
      AND expected_actor_message_present=false AND expected_simulator_payload_present=false)
    OR
    (expected_node_kind='EXPLICIT' AND (
      (expected_input_channel='ACTOR' AND expected_actor_message_present=true AND expected_simulator_payload_present=false)
      OR
      (expected_input_channel='SIMULATOR' AND expected_actor_message_present=false AND expected_simulator_payload_present=true)
    ))
  )
);

CREATE TABLE fm_eval.assertion_result (
  result_id bigserial PRIMARY KEY,
  run_id uuid NOT NULL,
  tenant_ref text NOT NULL,
  subject_ref text NOT NULL,
  seed_id text NOT NULL,
  scenario_id text NOT NULL,
  assertion_id text NOT NULL,
  expected_result_ref text NOT NULL,
  observed_evidence_refs jsonb NOT NULL CHECK (jsonb_typeof(observed_evidence_refs)='array'),
  verdict text NOT NULL CHECK (verdict IN ('PASS','FAIL','BLOCKED')),
  severity text NOT NULL CHECK (severity IN ('INFO','LOW','MEDIUM','HIGH','CRITICAL')),
  reason_code text NOT NULL,
  evidence_hash char(64) NOT NULL CHECK (evidence_hash ~ '^[a-fA-F0-9]{64}$'),
  oracle_fixture_hash char(64) NOT NULL CHECK (oracle_fixture_hash ~ '^[a-fA-F0-9]{64}$'),
  judge_build_ref text NOT NULL,
  result_hash char(64) NOT NULL CHECK (result_hash ~ '^[a-fA-F0-9]{64}$'),
  previous_result_hash char(64),
  supersedes_result_ref bigint REFERENCES fm_eval.assertion_result(result_id),
  created_at timestamptz NOT NULL DEFAULT now(),
  UNIQUE (run_id,seed_id,scenario_id,assertion_id)
);

CREATE OR REPLACE FUNCTION fm_eval.current_run_scope_matches(
  p_run_id uuid, p_tenant_ref text, p_subject_ref text
) RETURNS boolean
LANGUAGE sql STABLE SECURITY DEFINER
SET search_path = fm_eval, pg_temp
AS $$
  SELECT p_run_id=fm_eval.current_run_id()
     AND p_tenant_ref=fm_eval.current_tenant_ref()
     AND p_subject_ref=fm_eval.current_subject_ref()
$$;

CREATE TABLE fm_eval.synthetic_event_catalog_guard_note (
  note text NOT NULL CHECK (note='SYNTHETIC_ONLY_NOT_REGISTERED_IN_DEV04')
);
INSERT INTO fm_eval.synthetic_event_catalog_guard_note(note)
VALUES ('SYNTHETIC_ONLY_NOT_REGISTERED_IN_DEV04');

ALTER TABLE fm_eval.sut_evidence ENABLE ROW LEVEL SECURITY;
ALTER TABLE fm_eval.sut_evidence FORCE ROW LEVEL SECURITY;
CREATE POLICY sut_evidence_sut_scope ON fm_eval.sut_evidence
  FOR ALL TO fm_eval_sut
  USING (fm_eval.current_run_scope_matches(run_id,tenant_ref,subject_ref))
  WITH CHECK (fm_eval.current_run_scope_matches(run_id,tenant_ref,subject_ref));
CREATE POLICY sut_evidence_judge_read ON fm_eval.sut_evidence
  FOR SELECT TO fm_eval_judge_ro
  USING (fm_eval.current_run_scope_matches(run_id,tenant_ref,subject_ref));

ALTER TABLE fm_oracle.oracle_expected ENABLE ROW LEVEL SECURITY;
ALTER TABLE fm_oracle.oracle_expected FORCE ROW LEVEL SECURITY;
CREATE POLICY oracle_judge_read ON fm_oracle.oracle_expected
  FOR SELECT TO fm_eval_judge_ro, fm_eval_oracle_reader
  USING (fm_eval.current_run_scope_matches(run_id,tenant_ref,subject_ref));

ALTER TABLE fm_eval.assertion_result ENABLE ROW LEVEL SECURITY;
ALTER TABLE fm_eval.assertion_result FORCE ROW LEVEL SECURITY;
CREATE POLICY judge_result_read ON fm_eval.assertion_result
  FOR SELECT TO fm_eval_judge_ro
  USING (fm_eval.current_run_scope_matches(run_id,tenant_ref,subject_ref));
CREATE POLICY result_writer_insert ON fm_eval.assertion_result
  FOR INSERT TO fm_eval_result_writer
  WITH CHECK (fm_eval.current_run_scope_matches(run_id,tenant_ref,subject_ref));

CREATE TRIGGER assertion_result_immutable
BEFORE UPDATE OR DELETE ON fm_eval.assertion_result
FOR EACH ROW EXECUTE FUNCTION fm_eval.reject_mutation();

RESET ROLE;

REVOKE ALL ON ALL TABLES IN SCHEMA fm_eval FROM PUBLIC;
REVOKE ALL ON ALL TABLES IN SCHEMA fm_oracle FROM PUBLIC;
REVOKE ALL ON ALL FUNCTIONS IN SCHEMA fm_eval FROM PUBLIC;

GRANT USAGE ON SCHEMA fm_eval TO fm_eval_sut,fm_eval_reconciler,fm_eval_judge_ro,fm_eval_result_writer;
GRANT USAGE ON SCHEMA fm_oracle TO fm_eval_judge_ro,fm_eval_oracle_reader;

GRANT SELECT,INSERT ON fm_eval.tool_execution_receipt TO fm_eval_sut;
GRANT SELECT ON fm_eval.tool_execution_receipt TO fm_eval_reconciler;
GRANT SELECT,INSERT ON fm_eval.tool_reconciliation_receipt TO fm_eval_reconciler;
GRANT SELECT ON fm_eval.tool_reconciliation_receipt TO fm_eval_sut;
GRANT EXECUTE ON FUNCTION fm_eval.claim_tool_idempotency(text,bigint,text,character,text,character,text) TO fm_eval_sut;
GRANT EXECUTE ON FUNCTION fm_eval.current_run_id() TO fm_eval_sut,fm_eval_judge_ro,fm_eval_result_writer,fm_eval_oracle_reader;
GRANT EXECUTE ON FUNCTION fm_eval.current_tenant_ref() TO fm_eval_sut,fm_eval_judge_ro,fm_eval_result_writer,fm_eval_oracle_reader;
GRANT EXECUTE ON FUNCTION fm_eval.current_subject_ref() TO fm_eval_sut,fm_eval_judge_ro,fm_eval_result_writer,fm_eval_oracle_reader;
GRANT EXECUTE ON FUNCTION fm_eval.current_run_scope_matches(uuid,text,text) TO fm_eval_sut,fm_eval_judge_ro,fm_eval_result_writer,fm_eval_oracle_reader;

GRANT SELECT,INSERT ON fm_eval.sut_evidence TO fm_eval_sut;
GRANT SELECT ON fm_eval.sut_evidence TO fm_eval_judge_ro;
GRANT SELECT ON fm_oracle.oracle_expected TO fm_eval_judge_ro,fm_eval_oracle_reader;
GRANT SELECT ON fm_eval.assertion_result TO fm_eval_judge_ro;
GRANT INSERT ON fm_eval.assertion_result TO fm_eval_result_writer;
GRANT USAGE,SELECT ON SEQUENCE fm_eval.assertion_result_result_id_seq TO fm_eval_result_writer;

GRANT SELECT,INSERT ON fm_eval.synthetic_event_catalog TO fm_eval_owner;
GRANT SELECT,INSERT ON fm_eval.synthetic_event_outbox TO fm_eval_owner;
GRANT SELECT,INSERT ON fm_eval.synthetic_event_inbox TO fm_eval_owner;
GRANT SELECT,INSERT ON fm_eval.synthetic_event_dlq TO fm_eval_owner;
