-- Additional independent acceptance harness for Consent HOLD, M16 release gating,
-- and M04/DEV05 CAS + fencing. Synthetic-only; this is NOT a candidate migration.
DO $guard$
BEGIN
  IF current_database() <> 'fm_eval_synthetic' THEN
    RAISE EXCEPTION 'This harness is restricted to the disposable fm_eval_synthetic database';
  END IF;
END
$guard$;

CREATE SCHEMA fm_release_gate AUTHORIZATION fm_eval_owner;

-- P1-F synthetic-only run principals. These are disposable CI identities,
-- not application users and not AUTH03/production identities.
DO $p1f_roles$
BEGIN
  IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname='p1f_synth_a') THEN
    CREATE ROLE p1f_synth_a LOGIN PASSWORD 'p1f-synthetic-a' NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT NOBYPASSRLS;
  END IF;
  IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname='p1f_synth_b') THEN
    CREATE ROLE p1f_synth_b LOGIN PASSWORD 'p1f-synthetic-b' NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT NOBYPASSRLS;
  END IF;
  IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname='p1f_synth_stale') THEN
    CREATE ROLE p1f_synth_stale LOGIN PASSWORD 'p1f-synthetic-stale' NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT NOBYPASSRLS;
  END IF;
  IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname='p1f_synth_unmapped') THEN
    CREATE ROLE p1f_synth_unmapped LOGIN PASSWORD 'p1f-synthetic-unmapped' NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT NOBYPASSRLS;
  END IF;
END
$p1f_roles$;

SET ROLE fm_eval_owner;

-- AUTH03 compatibility remains deliberately fail-closed until Owner/CR and
-- legacy read-only baseline evidence exist. No Consent/Grant tables are created.
CREATE TABLE fm_release_gate.authz_compat_gate (
  singleton boolean PRIMARY KEY DEFAULT true CHECK (singleton),
  baseline_status text NOT NULL CHECK (baseline_status IN ('BLOCKED_BASELINE','APPROVED')),
  owner_approved boolean NOT NULL DEFAULT false,
  cr_approved boolean NOT NULL DEFAULT false,
  allow_sensitive boolean NOT NULL DEFAULT false,
  authorization_epoch bigint NOT NULL DEFAULT 0 CHECK (authorization_epoch >= 0)
);
INSERT INTO fm_release_gate.authz_compat_gate(singleton,baseline_status,owner_approved,cr_approved,allow_sensitive,authorization_epoch)
VALUES (true,'BLOCKED_BASELINE',false,false,false,0);

CREATE FUNCTION fm_release_gate.sensitive_access_allowed(
  p_tenant_ref text, p_subject_ref text, p_purpose text, p_epoch bigint
) RETURNS boolean
LANGUAGE sql STABLE SECURITY DEFINER
SET search_path=fm_release_gate,pg_temp
AS $$
  SELECT COALESCE((
    SELECT baseline_status='APPROVED'
       AND owner_approved
       AND cr_approved
       AND allow_sensitive
       AND authorization_epoch=p_epoch
       AND p_tenant_ref IS NOT NULL
       AND p_subject_ref IS NOT NULL
       AND p_purpose IS NOT NULL
    FROM fm_release_gate.authz_compat_gate
    WHERE singleton=true
  ),false)
$$;

-- M16 retrieval contract simulation: no pgvector, ParadeDB, tokenizer or
-- embedding extension is installed/assumed by this mock harness.
CREATE TABLE fm_release_gate.m16_release (
  tenant_ref text NOT NULL,
  release_ref text NOT NULL,
  release_state text NOT NULL CHECK (release_state IN ('DRAFT','ACTIVE','REVOKED','QUARANTINED')),
  owner_approved boolean NOT NULL DEFAULT false,
  extension_ready boolean NOT NULL DEFAULT false,
  PRIMARY KEY(tenant_ref,release_ref)
);
CREATE TABLE fm_release_gate.m16_chunk (
  tenant_ref text NOT NULL,
  release_ref text NOT NULL,
  chunk_ref text NOT NULL,
  query_key text NOT NULL,
  canonical boolean NOT NULL,
  quarantined boolean NOT NULL,
  evidence_tier text NOT NULL,
  PRIMARY KEY(tenant_ref,release_ref,chunk_ref),
  FOREIGN KEY(tenant_ref,release_ref) REFERENCES fm_release_gate.m16_release(tenant_ref,release_ref)
);
CREATE FUNCTION fm_release_gate.m16_retrieve_status(
  p_tenant_ref text, p_release_ref text, p_query_key text
) RETURNS text
LANGUAGE plpgsql STABLE SECURITY DEFINER
SET search_path=fm_release_gate,pg_temp
AS $$
DECLARE v_release fm_release_gate.m16_release%ROWTYPE;
BEGIN
  SELECT * INTO v_release
  FROM fm_release_gate.m16_release
  WHERE tenant_ref=p_tenant_ref AND release_ref=p_release_ref;
  IF NOT FOUND OR NOT v_release.owner_approved OR v_release.release_state<>'ACTIVE' THEN
    RETURN 'WAIT_RELEASE';
  END IF;
  IF NOT v_release.extension_ready THEN
    RETURN 'WAIT_EXTENSION';
  END IF;
  IF EXISTS (
    SELECT 1 FROM fm_release_gate.m16_chunk c
    WHERE c.tenant_ref=p_tenant_ref
      AND c.release_ref=p_release_ref
      AND c.query_key=p_query_key
      AND c.canonical
      AND NOT c.quarantined
      AND c.evidence_tier IN ('A','B','C')
  ) THEN
    RETURN 'HIT';
  END IF;
  RETURN 'OUT_OF_KB';
END
$$;

-- M00 DEV05 WorkerLease reference model: work_id is distinct from task_ref;
-- claims are CAS guarded and every reclaim increments fencing_token.
CREATE TABLE fm_release_gate.worker_lease (
  tenant_ref text NOT NULL,
  work_id text NOT NULL,
  task_ref text NOT NULL,
  state text NOT NULL CHECK (state IN ('QUEUED','LEASED','RETRY_WAIT','WAITING','FINISHED','CANCELLED','DEAD_LETTERED')),
  state_version bigint NOT NULL DEFAULT 1 CHECK (state_version>0),
  fencing_token bigint NOT NULL DEFAULT 0 CHECK (fencing_token>=0),
  claim_attempt integer NOT NULL DEFAULT 0 CHECK (claim_attempt>=0),
  worker_ref text,
  lease_token uuid,
  lease_until timestamptz,
  heartbeat_at timestamptz,
  checkpoint_ref text,
  checkpoint_version text,
  retry_at timestamptz,
  PRIMARY KEY(tenant_ref,work_id),
  CHECK((checkpoint_ref IS NULL)=(checkpoint_version IS NULL)),
  CHECK(
    (state='LEASED' AND worker_ref IS NOT NULL AND lease_token IS NOT NULL AND lease_until IS NOT NULL AND heartbeat_at IS NOT NULL)
    OR
    (state<>'LEASED' AND worker_ref IS NULL AND lease_token IS NULL AND lease_until IS NULL AND heartbeat_at IS NULL)
  ),
  CHECK((state='RETRY_WAIT' AND retry_at IS NOT NULL) OR (state<>'RETRY_WAIT' AND retry_at IS NULL))
);

CREATE FUNCTION fm_release_gate.claim_worker_lease(
  p_tenant_ref text,p_work_id text,p_expected_state_version bigint,
  p_worker_ref text,p_lease_token uuid,p_ttl_seconds integer
) RETURNS TABLE(state_version bigint,fencing_token bigint,claim_attempt integer)
LANGUAGE plpgsql SECURITY DEFINER
SET search_path=fm_release_gate,pg_temp
AS $$
DECLARE v_row record;
BEGIN
  IF p_ttl_seconds<=0 THEN RAISE EXCEPTION 'INVALID_LEASE_TTL'; END IF;
  UPDATE fm_release_gate.worker_lease w
  SET state='LEASED',
      state_version=w.state_version+1,
      fencing_token=w.fencing_token+1,
      claim_attempt=w.claim_attempt+1,
      worker_ref=p_worker_ref,
      lease_token=p_lease_token,
      lease_until=clock_timestamp()+make_interval(secs=>p_ttl_seconds),
      heartbeat_at=clock_timestamp(),
      retry_at=NULL
  WHERE w.tenant_ref=p_tenant_ref
    AND w.work_id=p_work_id
    AND w.state_version=p_expected_state_version
    AND (
      w.state IN ('QUEUED','RETRY_WAIT')
      OR (w.state='LEASED' AND w.lease_until<=clock_timestamp())
    )
  RETURNING w.state_version,w.fencing_token,w.claim_attempt INTO v_row;
  IF NOT FOUND THEN RAISE EXCEPTION 'LEASE_CAS_REJECTED'; END IF;
  RETURN QUERY SELECT v_row.state_version,v_row.fencing_token,v_row.claim_attempt;
END
$$;

CREATE FUNCTION fm_release_gate.complete_worker_lease(
  p_tenant_ref text,p_work_id text,p_expected_state_version bigint,
  p_fencing_token bigint,p_lease_token uuid
) RETURNS boolean
LANGUAGE plpgsql SECURITY DEFINER
SET search_path=fm_release_gate,pg_temp
AS $$
BEGIN
  UPDATE fm_release_gate.worker_lease w
  SET state='FINISHED',
      state_version=w.state_version+1,
      worker_ref=NULL,
      lease_token=NULL,
      lease_until=NULL,
      heartbeat_at=NULL
  WHERE w.tenant_ref=p_tenant_ref
    AND w.work_id=p_work_id
    AND w.state='LEASED'
    AND w.state_version=p_expected_state_version
    AND w.fencing_token=p_fencing_token
    AND w.lease_token=p_lease_token
    AND w.lease_until>clock_timestamp();
  IF NOT FOUND THEN RAISE EXCEPTION 'STALE_FENCING_TOKEN_OR_LEASE'; END IF;
  RETURN true;
END
$$;

CREATE TABLE fm_release_gate.task_checkpoint (
  tenant_ref text NOT NULL,
  checkpoint_ref text NOT NULL,
  task_ref text NOT NULL,
  snapshot_ref text NOT NULL,
  snapshot_version text NOT NULL,
  worker_work_id text,
  lease_fencing_token bigint,
  created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
  PRIMARY KEY(tenant_ref,checkpoint_ref),
  CHECK((worker_work_id IS NULL AND lease_fencing_token IS NULL)
     OR (worker_work_id IS NOT NULL AND lease_fencing_token IS NOT NULL AND lease_fencing_token>0))
);

CREATE TABLE fm_release_gate.execution_attempt_event (
  tenant_ref text NOT NULL,
  attempt_ref text NOT NULL,
  event_seq bigint NOT NULL CHECK(event_seq>0),
  event_kind text NOT NULL CHECK(event_kind IN ('STARTED','WAITING','SUCCEEDED','FAILED','UNKNOWN','CANCELLED','RECONCILED_SUCCEEDED','RECONCILED_NOT_EXECUTED')),
  external_receipt_ref text,
  occurred_at timestamptz NOT NULL DEFAULT clock_timestamp(),
  PRIMARY KEY(tenant_ref,attempt_ref,event_seq),
  CHECK((event_seq=1 AND event_kind='STARTED') OR (event_seq>1 AND event_kind<>'STARTED'))
);
CREATE FUNCTION fm_release_gate.reject_attempt_event_mutation() RETURNS trigger
LANGUAGE plpgsql
SET search_path=fm_release_gate,pg_temp
AS $$
BEGIN
  RAISE EXCEPTION 'APPEND_ONLY_EXECUTION_ATTEMPT_EVENT';
END
$$;
CREATE TRIGGER execution_attempt_event_immutable
BEFORE UPDATE OR DELETE ON fm_release_gate.execution_attempt_event
FOR EACH ROW EXECUTE FUNCTION fm_release_gate.reject_attempt_event_mutation();

CREATE TABLE fm_release_gate.worker_dead_letter (
  tenant_ref text NOT NULL,
  dead_letter_ref text NOT NULL,
  work_id text NOT NULL,
  task_ref text NOT NULL,
  failure_class text NOT NULL,
  reason_code text NOT NULL,
  payload_sha256 char(64) NOT NULL,
  redacted_diagnostic_ref text,
  created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
  PRIMARY KEY(tenant_ref,dead_letter_ref)
);

-- P1-F L2 reference harness only: synthetic personal facts protected by a
-- session_user-bound principal map and a current authorization epoch barrier.
-- This is NOT an M02 schema, AUTH03 implementation, or production ReadPort.
CREATE TABLE fm_release_gate.p1f_principal_map (
  db_principal name PRIMARY KEY,
  tenant_ref text NOT NULL,
  subject_ref text NOT NULL,
  authorization_epoch bigint NOT NULL CHECK(authorization_epoch>0),
  active boolean NOT NULL DEFAULT true
);
CREATE TABLE fm_release_gate.p1f_epoch_barrier (
  tenant_ref text NOT NULL,
  subject_ref text NOT NULL,
  current_epoch bigint NOT NULL CHECK(current_epoch>0),
  PRIMARY KEY(tenant_ref,subject_ref)
);
INSERT INTO fm_release_gate.p1f_principal_map(db_principal,tenant_ref,subject_ref,authorization_epoch,active)
VALUES
  ('p1f_synth_a','tenant-a','subject-a',7,true),
  ('p1f_synth_b','tenant-b','subject-b',3,true),
  ('p1f_synth_stale','tenant-a','subject-a',6,true);
INSERT INTO fm_release_gate.p1f_epoch_barrier(tenant_ref,subject_ref,current_epoch)
VALUES
  ('tenant-a','subject-a',7),
  ('tenant-b','subject-b',3),
  ('tenant-a','subject-b',4),
  ('tenant-b','subject-a',2);

CREATE FUNCTION fm_release_gate.p1f_context_allows(
  p_tenant_ref text,p_subject_ref text
) RETURNS boolean
LANGUAGE sql STABLE SECURITY DEFINER
SET search_path=fm_release_gate,pg_temp
AS $$
  SELECT EXISTS (
    SELECT 1
      FROM fm_release_gate.p1f_principal_map m
      JOIN fm_release_gate.p1f_epoch_barrier b
        ON b.tenant_ref=m.tenant_ref AND b.subject_ref=m.subject_ref
     WHERE m.db_principal=session_user
       AND m.active
       AND m.tenant_ref=p_tenant_ref
       AND m.subject_ref=p_subject_ref
       AND m.authorization_epoch=b.current_epoch
  )
$$;

CREATE TABLE fm_release_gate.p1f_personal_fact_fixture (
  tenant_ref text NOT NULL,
  subject_ref text NOT NULL,
  fact_ref text NOT NULL,
  fact_code text NOT NULL,
  value_numeric numeric NOT NULL,
  unit text NOT NULL,
  source_ref text NOT NULL,
  source_span jsonb NOT NULL,
  PRIMARY KEY(tenant_ref,subject_ref,fact_ref)
);
INSERT INTO fm_release_gate.p1f_personal_fact_fixture
  (tenant_ref,subject_ref,fact_ref,fact_code,value_numeric,unit,source_ref,source_span)
VALUES
  ('tenant-a','subject-a','fact-a-1','FERRITIN',42.0,'ng/mL','synthetic-report-a','{"page":1,"start":10,"end":18}'),
  ('tenant-a','subject-a','fact-a-2','HS_CRP',1.2,'mg/L','synthetic-report-a','{"page":1,"start":20,"end":28}'),
  ('tenant-a','subject-b','fact-a-b','FERRITIN',21.0,'ng/mL','synthetic-report-b','{"page":1,"start":10,"end":18}'),
  ('tenant-b','subject-a','fact-b-a','FERRITIN',31.0,'ng/mL','synthetic-report-c','{"page":1,"start":10,"end":18}'),
  ('tenant-b','subject-b','fact-b-1','FERRITIN',18.0,'ng/mL','synthetic-report-d','{"page":1,"start":10,"end":18}');

ALTER TABLE fm_release_gate.p1f_personal_fact_fixture ENABLE ROW LEVEL SECURITY;
ALTER TABLE fm_release_gate.p1f_personal_fact_fixture FORCE ROW LEVEL SECURITY;
CREATE POLICY p1f_personal_fact_subject_scope
  ON fm_release_gate.p1f_personal_fact_fixture
  FOR SELECT
  USING (fm_release_gate.p1f_context_allows(tenant_ref,subject_ref));

-- Independent mock-provider ledger: committed separately from the M05 Receipt
-- archive so crash-after-side-effect recovery can be exercised without a real API.
CREATE TABLE fm_release_gate.external_provider_ledger (
  idempotency_key text PRIMARY KEY,
  canonical_args_hash char(64) NOT NULL,
  external_operation_ref text NOT NULL UNIQUE,
  committed_at timestamptz NOT NULL DEFAULT clock_timestamp()
);
CREATE FUNCTION fm_release_gate.mock_provider_execute(
  p_idempotency_key text,p_canonical_args_hash char(64)
) RETURNS text
LANGUAGE plpgsql SECURITY DEFINER
SET search_path=fm_release_gate,pg_temp
AS $$
DECLARE v_operation_ref text; v_existing_hash char(64);
BEGIN
  v_operation_ref:='mock-ext-'||md5(p_idempotency_key||':'||p_canonical_args_hash);
  INSERT INTO fm_release_gate.external_provider_ledger(idempotency_key,canonical_args_hash,external_operation_ref)
  VALUES(p_idempotency_key,p_canonical_args_hash,v_operation_ref)
  ON CONFLICT(idempotency_key) DO NOTHING;
  IF FOUND THEN RETURN v_operation_ref; END IF;
  SELECT canonical_args_hash,external_operation_ref
    INTO v_existing_hash,v_operation_ref
    FROM fm_release_gate.external_provider_ledger
   WHERE idempotency_key=p_idempotency_key;
  IF v_existing_hash<>p_canonical_args_hash THEN
    RAISE EXCEPTION 'PROVIDER_IDEMPOTENCY_KEY_REUSED_WITH_DIFFERENT_ARGS';
  END IF;
  RETURN v_operation_ref;
END
$$;

RESET ROLE;
REVOKE ALL ON SCHEMA fm_release_gate FROM PUBLIC;
REVOKE ALL ON ALL TABLES IN SCHEMA fm_release_gate FROM PUBLIC;
REVOKE ALL ON ALL FUNCTIONS IN SCHEMA fm_release_gate FROM PUBLIC;
GRANT USAGE ON SCHEMA fm_release_gate TO p1f_synth_a,p1f_synth_b,p1f_synth_stale,p1f_synth_unmapped;
GRANT SELECT ON fm_release_gate.p1f_personal_fact_fixture TO p1f_synth_a,p1f_synth_b,p1f_synth_stale,p1f_synth_unmapped;
GRANT EXECUTE ON FUNCTION fm_release_gate.p1f_context_allows(text,text) TO p1f_synth_a,p1f_synth_b,p1f_synth_stale,p1f_synth_unmapped;
