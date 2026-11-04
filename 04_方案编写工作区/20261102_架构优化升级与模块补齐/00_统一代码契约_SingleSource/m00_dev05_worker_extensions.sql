-- M00 DEV05 worker persistence extension candidate.
-- Synthetic disposable database ONLY. This is not a migration.
-- Requires approved DEV03/DEV04, M00 DEC-03/04, M04-CR-06 and M05 receipt gates.
BEGIN;
DO $$
BEGIN
 IF current_database() !~ '^fm_v14_synthetic_[a-z0-9_]+$'
    OR current_setting('fm_v14.synthetic_ddl',true) IS DISTINCT FROM 'on'
    OR current_setting('fm_v14.dev03_pg16_verified',true) IS DISTINCT FROM 'true'
    OR current_setting('fm_v14.dev04_pg16_verified',true) IS DISTINCT FROM 'true'
    OR current_setting('fm_v14.m00_dec03_approved',true) IS DISTINCT FROM 'true'
    OR current_setting('fm_v14.m00_dec04_approved',true) IS DISTINCT FROM 'true'
    OR current_setting('fm_v14.m04_cr06_approved',true) IS DISTINCT FROM 'true'
    OR current_setting('fm_v14.m05_receipt_contract_approved',true) IS DISTINCT FROM 'true' THEN
   RAISE EXCEPTION 'DEV05 blocked: all platform, owner and M05 receipt gates must be explicitly released in a new synthetic database';
 END IF;
 IF to_regclass('fm_v14.m04_tasks') IS NULL
    OR to_regprocedure('fm_v14.has_scope(uuid,uuid,text)') IS NULL THEN
   RAISE EXCEPTION 'DEV05 base contracts missing';
 END IF;
END $$;

CREATE TABLE fm_v14.m00_worker_leases (
 tenant_id uuid NOT NULL,
 work_id uuid NOT NULL,
 subject_person_id uuid NOT NULL,
 task_ref uuid NOT NULL,
 work_type text NOT NULL CHECK(work_type IN ('M04_TASK_SLICE')),
 work_ref text NOT NULL,
 source_event_ref text NOT NULL,
 payload_sha256 text NOT NULL CHECK(payload_sha256~'^[0-9a-f]{64}$'),
 state text NOT NULL CHECK(state IN ('QUEUED','LEASED','RETRY_WAIT','WAITING','FINISHED','CANCELLED','DEAD_LETTERED')),
 state_version bigint NOT NULL DEFAULT 1 CHECK(state_version>0),
 worker_ref text,
 lease_token uuid,
 fencing_token bigint NOT NULL DEFAULT 0 CHECK(fencing_token>=0),
 claim_attempt integer NOT NULL DEFAULT 0 CHECK(claim_attempt>=0),
 lease_until timestamptz,
 heartbeat_at timestamptz,
 checkpoint_ref uuid,
 checkpoint_version bigint,
 retry_at timestamptz,
 source_dead_letter_ref uuid,
 last_error_code text,
 created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 updated_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 PRIMARY KEY(tenant_id,work_id),
 UNIQUE(tenant_id,source_event_ref),
 CHECK((checkpoint_ref IS NULL)=(checkpoint_version IS NULL)),
 CHECK(
   (state='LEASED' AND worker_ref IS NOT NULL AND lease_token IS NOT NULL AND lease_until IS NOT NULL AND heartbeat_at IS NOT NULL AND retry_at IS NULL)
   OR
   (state<>'LEASED' AND worker_ref IS NULL AND lease_token IS NULL AND lease_until IS NULL AND heartbeat_at IS NULL)
 ),
 CHECK((state='RETRY_WAIT' AND retry_at IS NOT NULL) OR (state<>'RETRY_WAIT' AND retry_at IS NULL))
);
CREATE INDEX m00_worker_lease_claim_idx
 ON fm_v14.m00_worker_leases(state,retry_at,created_at)
 WHERE state IN ('QUEUED','RETRY_WAIT');
CREATE INDEX m00_worker_lease_expiry_idx
 ON fm_v14.m00_worker_leases(lease_until)
 WHERE state='LEASED';

CREATE FUNCTION fm_v14.m00_worker_lease_guard() RETURNS trigger
LANGUAGE plpgsql SET search_path=pg_catalog,fm_v14 AS $$
BEGIN
 IF TG_OP='INSERT' THEN
   IF NEW.state<>'QUEUED' OR NEW.state_version<>1 OR NEW.fencing_token<>0
      OR NEW.claim_attempt<>0 OR NEW.worker_ref IS NOT NULL OR NEW.lease_token IS NOT NULL
      OR NEW.lease_until IS NOT NULL OR NEW.heartbeat_at IS NOT NULL OR NEW.retry_at IS NOT NULL THEN
     RAISE EXCEPTION 'WORKER_MUST_START_QUEUED';
   END IF;
   NEW.created_at:=clock_timestamp();
   NEW.updated_at:=NEW.created_at;
   RETURN NEW;
 END IF;
 IF NEW.state_version<>OLD.state_version+1 THEN RAISE EXCEPTION 'STALE_WORKER_LEASE_VERSION'; END IF;
 IF NEW.fencing_token<OLD.fencing_token OR NEW.claim_attempt<OLD.claim_attempt THEN
   RAISE EXCEPTION 'WORKER_LEASE_COUNTER_ROLLBACK';
 END IF;
 IF NEW.state<>OLD.state AND NOT (
   (OLD.state='QUEUED' AND NEW.state IN ('LEASED','CANCELLED','DEAD_LETTERED'))
   OR (OLD.state='RETRY_WAIT' AND NEW.state IN ('LEASED','CANCELLED','DEAD_LETTERED'))
   OR (OLD.state='WAITING' AND NEW.state IN ('QUEUED','CANCELLED'))
   OR (OLD.state='LEASED' AND NEW.state IN ('QUEUED','RETRY_WAIT','WAITING','FINISHED','CANCELLED','DEAD_LETTERED'))
 ) THEN RAISE EXCEPTION 'ILLEGAL_WORKER_LEASE_TRANSITION'; END IF;
 IF NEW.state='LEASED' AND OLD.state<>'LEASED' THEN
   IF NEW.fencing_token<>OLD.fencing_token+1 OR NEW.claim_attempt<>OLD.claim_attempt+1
      OR NEW.lease_token IS NULL OR NEW.worker_ref IS NULL OR NEW.lease_until<=clock_timestamp() THEN
     RAISE EXCEPTION 'INVALID_WORKER_CLAIM';
   END IF;
   NEW.heartbeat_at:=clock_timestamp();
   NEW.retry_at:=NULL;
 ELSIF NEW.state='LEASED' AND OLD.state='LEASED' THEN
   IF NEW.lease_token IS DISTINCT FROM OLD.lease_token
      OR NEW.worker_ref IS DISTINCT FROM OLD.worker_ref
      OR NEW.fencing_token<>OLD.fencing_token
      OR NEW.lease_until<=OLD.lease_until THEN
     RAISE EXCEPTION 'INVALID_WORKER_HEARTBEAT';
   END IF;
   NEW.heartbeat_at:=clock_timestamp();
   NEW.retry_at:=NULL;
 ELSIF OLD.state='LEASED' AND NEW.state<>'LEASED' THEN
   IF NEW.lease_token IS NOT NULL OR NEW.worker_ref IS NOT NULL OR NEW.lease_until IS NOT NULL THEN
     RAISE EXCEPTION 'LEASE_RELEASE_MUST_CLEAR_TOKEN';
   END IF;
   NEW.heartbeat_at:=NULL;
 END IF;
 IF NEW.state<>'LEASED' THEN NEW.heartbeat_at:=NULL; END IF;
 IF NEW.state<>'RETRY_WAIT' THEN NEW.retry_at:=NULL; END IF;
 IF OLD.state IN ('FINISHED','CANCELLED','DEAD_LETTERED') AND NEW.state<>OLD.state THEN
   RAISE EXCEPTION 'WORK_ITEM_TERMINAL';
 END IF;
 NEW.updated_at:=clock_timestamp();
 RETURN NEW;
END $$;
CREATE TRIGGER m00_worker_lease_guard
 BEFORE INSERT OR UPDATE ON fm_v14.m00_worker_leases
 FOR EACH ROW EXECUTE FUNCTION fm_v14.m00_worker_lease_guard();

CREATE TABLE fm_v14.m00_worker_dead_letters (
 tenant_id uuid NOT NULL,
 dead_letter_ref uuid NOT NULL,
 work_id uuid NOT NULL,
 subject_person_id uuid NOT NULL,
 task_ref uuid NOT NULL,
 failure_class text NOT NULL CHECK(failure_class IN ('PERMANENT','BUDGET_EXHAUSTED','RETRY_EXHAUSTED','UNCLASSIFIED')),
 reason_code text NOT NULL,
 claim_attempt integer NOT NULL CHECK(claim_attempt>=0),
 last_fencing_token bigint NOT NULL CHECK(last_fencing_token>=0),
 payload_sha256 text NOT NULL CHECK(payload_sha256~'^[0-9a-f]{64}$'),
 redacted_diagnostic_ref text,
 created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 PRIMARY KEY(tenant_id,dead_letter_ref),
 UNIQUE(tenant_id,work_id),
 FOREIGN KEY(tenant_id,work_id) REFERENCES fm_v14.m00_worker_leases(tenant_id,work_id)
);
CREATE TRIGGER m00_worker_dead_letters_immutable
 BEFORE UPDATE OR DELETE ON fm_v14.m00_worker_dead_letters
 FOR EACH ROW EXECUTE FUNCTION fm_v14.append_only();
ALTER TABLE fm_v14.m00_worker_leases
 ADD CONSTRAINT m00_worker_source_dlq_fk
 FOREIGN KEY(tenant_id,source_dead_letter_ref)
 REFERENCES fm_v14.m00_worker_dead_letters(tenant_id,dead_letter_ref);

ALTER TABLE fm_v14.m00_worker_leases ENABLE ROW LEVEL SECURITY;
ALTER TABLE fm_v14.m00_worker_leases FORCE ROW LEVEL SECURITY;
CREATE POLICY worker_lease_tenant ON fm_v14.m00_worker_leases
 USING(tenant_id=fm_v14.ctx_tenant()) WITH CHECK(tenant_id=fm_v14.ctx_tenant());
ALTER TABLE fm_v14.m00_worker_dead_letters ENABLE ROW LEVEL SECURITY;
ALTER TABLE fm_v14.m00_worker_dead_letters FORCE ROW LEVEL SECURITY;
CREATE POLICY worker_dlq_tenant ON fm_v14.m00_worker_dead_letters
 USING(tenant_id=fm_v14.ctx_tenant()) WITH CHECK(tenant_id=fm_v14.ctx_tenant());
REVOKE ALL ON fm_v14.m00_worker_leases,fm_v14.m00_worker_dead_letters FROM PUBLIC;
GRANT SELECT,INSERT,UPDATE ON fm_v14.m00_worker_leases TO fm_v14_m00;
GRANT SELECT,INSERT ON fm_v14.m00_worker_dead_letters TO fm_v14_m00;
COMMENT ON TABLE fm_v14.m00_worker_leases IS 'M00 owns generic worker scheduling/lease/fencing; work_id is not task_id; checkpoint_ref/version is pointer only.';
COMMENT ON TABLE fm_v14.m00_worker_dead_letters IS 'M00 worker work DLQ; separate from DEV04 event-delivery DLQ; append-only, payload-free.';
COMMENT ON COLUMN fm_v14.m00_worker_leases.source_event_ref IS 'Idempotency reference for WorkAvailable delivery; no event body stored.';
COMMENT ON COLUMN fm_v14.m00_worker_leases.checkpoint_ref IS 'Opaque pointer to M04-owned TaskCheckpoint; M00 never stores checkpoint content.';
COMMIT;
