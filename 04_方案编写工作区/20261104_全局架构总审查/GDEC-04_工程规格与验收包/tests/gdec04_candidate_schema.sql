-- GDEC-04 proposed physical contract fixture.
-- TEST ONLY: runs inside a disposable synthetic PG16 database and rolls back with caller transaction.
-- This is NOT a production migration and must not be copied into SingleSource before Owner/CR approval.
\set ON_ERROR_STOP on
DO $guard$
BEGIN
 IF current_database() !~ '^fm_v14_synthetic_gdec04_[a-z0-9_]+$' THEN
  RAISE EXCEPTION 'GDEC04 candidate schema is restricted to disposable synthetic databases';
 END IF;
 IF current_setting('server_version_num')::integer NOT BETWEEN 160000 AND 169999 THEN
  RAISE EXCEPTION 'GDEC04 candidate schema requires PostgreSQL 16';
 END IF;
END
$guard$;

DO $roles$
BEGIN
 IF NOT EXISTS(SELECT 1 FROM pg_roles WHERE rolname='fm_v14_m02r') THEN
  CREATE ROLE fm_v14_m02r NOLOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT NOBYPASSRLS;
 ELSIF EXISTS(SELECT 1 FROM pg_roles WHERE rolname='fm_v14_m02r' AND (rolsuper OR rolbypassrls OR rolcreaterole OR rolcreatedb OR rolcanlogin)) THEN
  RAISE EXCEPTION 'Unsafe existing M02-R test role';
 END IF;
 IF NOT EXISTS(SELECT 1 FROM pg_roles WHERE rolname='fm_v14_m10') THEN
  CREATE ROLE fm_v14_m10 NOLOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT NOBYPASSRLS;
 ELSIF EXISTS(SELECT 1 FROM pg_roles WHERE rolname='fm_v14_m10' AND (rolsuper OR rolbypassrls OR rolcreaterole OR rolcreatedb OR rolcanlogin)) THEN
  RAISE EXCEPTION 'Unsafe existing M10 test role';
 END IF;
END
$roles$;
GRANT USAGE ON SCHEMA fm_v14 TO fm_v14_m02r,fm_v14_m10;
GRANT EXECUTE ON FUNCTION fm_v14.ctx_tenant(),fm_v14.ctx_subject(),fm_v14.ctx_actor(),fm_v14.ctx_purpose(),fm_v14.has_scope(uuid,uuid,text)
 TO fm_v14_m02r,fm_v14_m10;
GRANT SELECT ON fm_v14.m01_subjects,fm_v14.m01_authorization_barriers,fm_v14.m01_consents
 TO fm_v14_m02r,fm_v14_m10;

-- M02-R: report source objects. Binary bytes remain in encrypted object storage.
CREATE TABLE fm_v14.m02r_report_artifacts (
 tenant_id uuid NOT NULL, subject_person_id uuid NOT NULL, artifact_id uuid NOT NULL,
 source_actor_ref text NOT NULL, received_by_actor_ref text NOT NULL,
 created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 PRIMARY KEY(tenant_id,artifact_id),
 UNIQUE(tenant_id,subject_person_id,artifact_id),
 FOREIGN KEY(tenant_id,subject_person_id) REFERENCES fm_v14.m01_subjects(tenant_id,subject_person_id)
);
CREATE TABLE fm_v14.m02r_report_artifact_versions (
 tenant_id uuid NOT NULL, subject_person_id uuid NOT NULL, artifact_id uuid NOT NULL,
 artifact_version_id uuid NOT NULL, version_no integer NOT NULL CHECK(version_no>0),
 sha256 text NOT NULL CHECK(sha256~'^[0-9a-f]{64}$'),
 object_locator_ref text NOT NULL, media_type text NOT NULL, byte_size bigint NOT NULL CHECK(byte_size>0),
 artifact_state text NOT NULL CHECK(artifact_state IN ('RECEIVED','QUARANTINED','SCANNING','READY_FOR_PARSE','PARSING','PARSED','NEEDS_REVIEW','FAILED','REJECTED','WITHDRAWN','SUPERSEDED')),
 purpose_ref text NOT NULL, consent_ref uuid NOT NULL, authorization_epoch bigint NOT NULL CHECK(authorization_epoch>0),
 received_at timestamptz NOT NULL,
 PRIMARY KEY(tenant_id,artifact_version_id),
 UNIQUE(tenant_id,subject_person_id,artifact_version_id),
 UNIQUE(tenant_id,artifact_id,version_no),
 UNIQUE(tenant_id,subject_person_id,sha256),
 FOREIGN KEY(tenant_id,subject_person_id,artifact_id) REFERENCES fm_v14.m02r_report_artifacts(tenant_id,subject_person_id,artifact_id)
);
CREATE TABLE fm_v14.m02r_parse_runs (
 tenant_id uuid NOT NULL, subject_person_id uuid NOT NULL, parse_run_id uuid NOT NULL,
 artifact_version_id uuid NOT NULL, parser_release_ref text NOT NULL,
 ocr_engine_release_ref text, vlm_engine_release_ref text, prompt_release_ref text NOT NULL,
 schema_release_ref text NOT NULL, run_no integer NOT NULL CHECK(run_no>0),
 input_hash text NOT NULL CHECK(input_hash~'^[0-9a-f]{64}$'),
 output_hash text CHECK(output_hash IS NULL OR output_hash~'^[0-9a-f]{64}$'),
 created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 PRIMARY KEY(tenant_id,parse_run_id),
 UNIQUE(tenant_id,subject_person_id,parse_run_id),
 UNIQUE(tenant_id,artifact_version_id,run_no),
 FOREIGN KEY(tenant_id,subject_person_id,artifact_version_id) REFERENCES fm_v14.m02r_report_artifact_versions(tenant_id,subject_person_id,artifact_version_id)
);
CREATE TABLE fm_v14.m02r_parse_run_events (
 tenant_id uuid NOT NULL, subject_person_id uuid NOT NULL, parse_event_id uuid NOT NULL,
 parse_run_id uuid NOT NULL, state text NOT NULL CHECK(state IN ('QUEUED','RUNNING','SUCCEEDED','PARTIAL','NEEDS_REVIEW','FAILED','CANCELLED')),
 reason_code text, occurred_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 PRIMARY KEY(tenant_id,parse_event_id),
 FOREIGN KEY(tenant_id,parse_run_id) REFERENCES fm_v14.m02r_parse_runs(tenant_id,parse_run_id)
);
CREATE TABLE fm_v14.m02r_extracted_fields (
 tenant_id uuid NOT NULL, subject_person_id uuid NOT NULL, extracted_field_id uuid NOT NULL,
 artifact_version_id uuid NOT NULL, parse_run_id uuid NOT NULL,
 page_index integer NOT NULL CHECK(page_index>0), region_ref text NOT NULL,
 metric_code_candidate text NOT NULL, raw_value_candidate text, raw_unit_candidate text,
 normalized_value_candidate text, normalized_unit_candidate text,
 ocr_result_ref text NOT NULL, vlm_result_ref text NOT NULL,
 engine_agreement_state text NOT NULL CHECK(engine_agreement_state IN ('MATCH','MISMATCH','OCR_ONLY','VLM_ONLY','NOT_RUN','NOT_COMPARABLE')),
 extraction_confidence numeric NOT NULL CHECK(extraction_confidence BETWEEN 0 AND 1),
 field_state text NOT NULL CHECK(field_state IN ('EXTRACTED','CONSENSUS_MATCH','DISAGREEMENT','UNIT_UNKNOWN','METRIC_UNMAPPED','TIME_UNCERTAIN','NEEDS_HUMAN_CONFIRMATION','VERIFIED_FOR_PROPOSAL','REJECTED')),
 created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 PRIMARY KEY(tenant_id,extracted_field_id),
 FOREIGN KEY(tenant_id,subject_person_id,artifact_version_id) REFERENCES fm_v14.m02r_report_artifact_versions(tenant_id,subject_person_id,artifact_version_id),
 FOREIGN KEY(tenant_id,subject_person_id,parse_run_id) REFERENCES fm_v14.m02r_parse_runs(tenant_id,subject_person_id,parse_run_id)
);

-- M10: immutable source record versions plus a mutable CAS head.
CREATE TABLE fm_v14.m10_daily_records (
 tenant_id uuid NOT NULL, subject_person_id uuid NOT NULL, record_id uuid NOT NULL,
 record_type text NOT NULL CHECK(record_type IN ('FOOD_INTAKE','HYDRATION','SYMPTOM','SLEEP','ACTIVITY','VITAL_MEASUREMENT','MEDICATION_STATEMENT','ALLERGY_STATEMENT','HEALTH_HISTORY_STATEMENT','PREFERENCE_STATEMENT','GOAL_INTENT','DEVICE_RAW_STREAM')),
 created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 PRIMARY KEY(tenant_id,record_id),
 UNIQUE(tenant_id,subject_person_id,record_id),
 FOREIGN KEY(tenant_id,subject_person_id) REFERENCES fm_v14.m01_subjects(tenant_id,subject_person_id)
);
CREATE TABLE fm_v14.m10_daily_record_versions (
 tenant_id uuid NOT NULL, subject_person_id uuid NOT NULL, record_id uuid NOT NULL,
 record_version_ref uuid NOT NULL, record_version integer NOT NULL CHECK(record_version>0),
 source_origin text NOT NULL CHECK(source_origin IN ('USER_SELF_REPORT','DEVICE','CAREGIVER_STATEMENT','PROFESSIONAL_ENTRY','IMPORTED_RECORD')),
 effective_time timestamptz, effective_date date, effective_period text,
 effective_time_precision text NOT NULL CHECK(effective_time_precision IN ('SECOND','MINUTE','DATE','MONTH','YEAR','UNKNOWN')),
 recorded_at timestamptz NOT NULL, received_at timestamptz NOT NULL,
 idempotency_key text NOT NULL, request_hash text NOT NULL CHECK(request_hash ~ '^[0-9a-f]{64}),
 supersedes_record_version_ref uuid, missing_reason text,
 payload jsonb NOT NULL CHECK(jsonb_typeof(payload)='object'),
 PRIMARY KEY(tenant_id,record_id,record_version_ref),
 UNIQUE(tenant_id,subject_person_id,record_id,record_version_ref),
 UNIQUE(tenant_id,record_id,record_version),
 UNIQUE(tenant_id,subject_person_id,idempotency_key),
 FOREIGN KEY(tenant_id,subject_person_id,record_id) REFERENCES fm_v14.m10_daily_records(tenant_id,subject_person_id,record_id)
);
CREATE TABLE fm_v14.m10_daily_record_heads (
 tenant_id uuid NOT NULL, subject_person_id uuid NOT NULL, record_id uuid NOT NULL,
 current_version_ref uuid NOT NULL, current_version_no integer NOT NULL CHECK(current_version_no>0),
 updated_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 PRIMARY KEY(tenant_id,record_id),
 FOREIGN KEY(tenant_id,subject_person_id,record_id) REFERENCES fm_v14.m10_daily_records(tenant_id,subject_person_id,record_id),
 FOREIGN KEY(tenant_id,subject_person_id,record_id,current_version_ref)
  REFERENCES fm_v14.m10_daily_record_versions(tenant_id,subject_person_id,record_id,record_version_ref)
);
CREATE TABLE fm_v14.m10_device_sync_batches (
 tenant_id uuid NOT NULL, subject_person_id uuid NOT NULL, device_ref text NOT NULL,
 batch_ref text NOT NULL, payload_hash text NOT NULL CHECK(payload_hash~'^[0-9a-f]{64}$'),
 source_cursor text, received_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 PRIMARY KEY(tenant_id,device_ref,batch_ref),
 FOREIGN KEY(tenant_id,subject_person_id) REFERENCES fm_v14.m01_subjects(tenant_id,subject_person_id)
);

-- FACT02 proposal ledger; decision authority remains the existing m02_hfg_decisions + receipt projection.
CREATE TABLE fm_v14.m02_hfg_proposals (
 tenant_id uuid NOT NULL, subject_person_id uuid NOT NULL, proposal_id uuid NOT NULL,
 proposal_version integer NOT NULL CHECK(proposal_version>0),
 source_module text NOT NULL CHECK(source_module IN ('M02-R','M10','M07','PROFESSIONAL_ENTRY','DEVICE_ADAPTER')),
 source_ref text NOT NULL, source_version_ref text NOT NULL,
 idempotency_key text NOT NULL, request_hash text NOT NULL CHECK(request_hash~'^[0-9a-f]{64}$'),
 proposal_state text NOT NULL CHECK(proposal_state IN ('SUBMITTED','PROCESSING','DECIDED','CANCELLED','EXPIRED','REPLACED')),
 proposal_payload jsonb NOT NULL CHECK(jsonb_typeof(proposal_payload)='object'),
 created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 PRIMARY KEY(tenant_id,proposal_id,proposal_version),
 UNIQUE(tenant_id,subject_person_id,idempotency_key),
 FOREIGN KEY(tenant_id,subject_person_id) REFERENCES fm_v14.m01_subjects(tenant_id,subject_person_id)
);

-- FACT03 is a reference/verification ledger, not a second binary source store.
CREATE TABLE fm_v14.m02_fact_source_evidence (
 tenant_id uuid NOT NULL, subject_person_id uuid NOT NULL, evidence_id uuid NOT NULL,
 source_module text NOT NULL CHECK(source_module IN ('M02-R','M10','M07','PROFESSIONAL_ENTRY','DEVICE_ADAPTER')),
 source_object_ref text NOT NULL, source_version_ref text NOT NULL,
 evidence_kind text NOT NULL, source_origin text NOT NULL,
 source_hash text CHECK(source_hash IS NULL OR source_hash~'^[0-9a-f]{64}$'),
 source_check_state text NOT NULL,
 verification_receipt_ref text, verifier_actor_ref text, verified_at timestamptz,
 evidence_metadata jsonb NOT NULL DEFAULT '{}'::jsonb CHECK(jsonb_typeof(evidence_metadata)='object'),
 created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 PRIMARY KEY(tenant_id,evidence_id),
 UNIQUE(tenant_id,source_module,source_object_ref,source_version_ref,evidence_kind),
 FOREIGN KEY(tenant_id,subject_person_id) REFERENCES fm_v14.m01_subjects(tenant_id,subject_person_id)
);

-- FACT05 is a task-scoped immutable manifest of exact version references; it stores no fact values.
CREATE TABLE fm_v14.m02_fact_snapshot_manifests (
 tenant_id uuid NOT NULL, subject_person_id uuid NOT NULL, snapshot_id uuid NOT NULL,
 task_ref text NOT NULL, purpose_ref text NOT NULL, authorization_epoch bigint NOT NULL CHECK(authorization_epoch>0),
 effective_window_start timestamptz, effective_window_end timestamptz,
 known_at timestamptz NOT NULL, manifest_hash text NOT NULL CHECK(manifest_hash~'^[0-9a-f]{64}$'),
 created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 PRIMARY KEY(tenant_id,snapshot_id),
 UNIQUE(tenant_id,snapshot_id,subject_person_id),
 UNIQUE(tenant_id,task_ref,manifest_hash),
 CHECK(effective_window_end IS NULL OR effective_window_start IS NULL OR effective_window_end>=effective_window_start),
 FOREIGN KEY(tenant_id,subject_person_id) REFERENCES fm_v14.m01_subjects(tenant_id,subject_person_id)
);
CREATE TABLE fm_v14.m02_fact_snapshot_members (
 tenant_id uuid NOT NULL, subject_person_id uuid NOT NULL, snapshot_id uuid NOT NULL, fact_version_ref text NOT NULL,
 fact_hash text NOT NULL CHECK(fact_hash~'^[0-9a-f]{64}
CREATE TABLE fm_v14.m02_hfg_reconciliation_receipts (
 tenant_id uuid NOT NULL, subject_person_id uuid NOT NULL, reconciliation_id uuid NOT NULL,
 operation_ref text NOT NULL, idempotency_key_hash text NOT NULL CHECK(idempotency_key_hash ~ '^[0-9a-f]{64}),
 request_hash text NOT NULL CHECK(request_hash~'^[0-9a-f]{64}$'),
 resolution_code text NOT NULL CHECK(resolution_code IN ('MATCHED_COMMITTED','MATCHED_NOT_COMMITTED','STILL_PROCESSING','HASH_MISMATCH','MANUAL_REVIEW','NOT_FOUND_WITHIN_RETENTION')),
 original_receipt_ref text, fact_version_ref text, event_ref text,
 checked_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 PRIMARY KEY(tenant_id,reconciliation_id),
 FOREIGN KEY(tenant_id,subject_person_id) REFERENCES fm_v14.m01_subjects(tenant_id,subject_person_id)
);

-- FORCE RLS on every candidate physical table.
DO $rls$
DECLARE t text;
BEGIN
 FOREACH t IN ARRAY ARRAY[
  'm02r_report_artifacts','m02r_report_artifact_versions','m02r_parse_runs','m02r_parse_run_events','m02r_extracted_fields',
  'm10_daily_records','m10_daily_record_versions','m10_daily_record_heads','m10_device_sync_batches',
  'm02_hfg_proposals','m02_fact_source_evidence','m02_fact_snapshot_manifests','m02_fact_snapshot_members','m02_hfg_reconciliation_receipts'
 ] LOOP
  EXECUTE format('ALTER TABLE fm_v14.%I ENABLE ROW LEVEL SECURITY',t);
  EXECUTE format('ALTER TABLE fm_v14.%I FORCE ROW LEVEL SECURITY',t);
 END LOOP;
END
$rls$;

DO $policies$
DECLARE t text;
BEGIN
 FOREACH t IN ARRAY ARRAY['m02r_report_artifacts','m02r_report_artifact_versions','m02r_parse_runs','m02r_parse_run_events','m02r_extracted_fields'] LOOP
  EXECUTE format('CREATE POLICY gdec04_m02r_read ON fm_v14.%I FOR SELECT TO fm_v14_m02r,fm_v14_m02 USING(fm_v14.has_scope(tenant_id,subject_person_id,''HEALTH_READ''))',t);
  EXECUTE format('CREATE POLICY gdec04_m02r_insert ON fm_v14.%I FOR INSERT TO fm_v14_m02r WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,''FACT_WRITE''))',t);
 END LOOP;
 FOREACH t IN ARRAY ARRAY['m10_daily_records','m10_daily_record_versions','m10_daily_record_heads','m10_device_sync_batches'] LOOP
  EXECUTE format('CREATE POLICY gdec04_m10_read ON fm_v14.%I FOR SELECT TO fm_v14_m10,fm_v14_m02,fm_v14_m04 USING(fm_v14.has_scope(tenant_id,subject_person_id,''HEALTH_READ''))',t);
 END LOOP;
 FOREACH t IN ARRAY ARRAY['m10_daily_records','m10_daily_record_versions','m10_device_sync_batches'] LOOP
  EXECUTE format('CREATE POLICY gdec04_m10_insert ON fm_v14.%I FOR INSERT TO fm_v14_m10 WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,''FACT_WRITE''))',t);
 END LOOP;
 CREATE POLICY gdec04_m10_head_insert ON fm_v14.m10_daily_record_heads FOR INSERT TO fm_v14_m10
  WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
 CREATE POLICY gdec04_m10_head_update ON fm_v14.m10_daily_record_heads FOR UPDATE TO fm_v14_m10
  USING(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'))
  WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
 CREATE POLICY gdec04_hfg_read ON fm_v14.m02_hfg_proposals FOR SELECT TO fm_v14_m02
  USING(fm_v14.has_scope(tenant_id,subject_person_id,'HEALTH_READ'));
 CREATE POLICY gdec04_hfg_insert ON fm_v14.m02_hfg_proposals FOR INSERT TO fm_v14_m02
  WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
 CREATE POLICY gdec04_evidence_read ON fm_v14.m02_fact_source_evidence FOR SELECT TO fm_v14_m02,fm_v14_m02r,fm_v14_m10
  USING(fm_v14.has_scope(tenant_id,subject_person_id,'HEALTH_READ'));
 CREATE POLICY gdec04_evidence_insert ON fm_v14.m02_fact_source_evidence FOR INSERT TO fm_v14_m02,fm_v14_m02r,fm_v14_m10
  WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
 CREATE POLICY gdec04_snapshot_read ON fm_v14.m02_fact_snapshot_manifests FOR SELECT TO fm_v14_m02,fm_v14_m04
  USING(fm_v14.has_scope(tenant_id,subject_person_id,'HEALTH_READ'));
 CREATE POLICY gdec04_snapshot_insert ON fm_v14.m02_fact_snapshot_manifests FOR INSERT TO fm_v14_m02
  WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
 CREATE POLICY gdec04_snapshot_member_read ON fm_v14.m02_fact_snapshot_members FOR SELECT TO fm_v14_m02,fm_v14_m04
  USING(fm_v14.has_scope(tenant_id,subject_person_id,'HEALTH_READ'));
 CREATE POLICY gdec04_snapshot_member_insert ON fm_v14.m02_fact_snapshot_members FOR INSERT TO fm_v14_m02
  WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
 CREATE POLICY gdec04_recon_read ON fm_v14.m02_hfg_reconciliation_receipts FOR SELECT TO fm_v14_m02
  USING(fm_v14.has_scope(tenant_id,subject_person_id,'HEALTH_READ'));
 CREATE POLICY gdec04_recon_insert ON fm_v14.m02_hfg_reconciliation_receipts FOR INSERT TO fm_v14_m02
  WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
END
$policies$;

CREATE FUNCTION fm_v14.gdec04_reject_immutable_mutation() RETURNS trigger
LANGUAGE plpgsql SET search_path=pg_catalog,fm_v14 AS $$
BEGIN
 RAISE EXCEPTION USING ERRCODE='55000', MESSAGE='GDEC04_APPEND_ONLY_OBJECT';
END $$;
DO $triggers$
DECLARE t text;
BEGIN
 FOREACH t IN ARRAY ARRAY[
  'm02r_report_artifacts','m02r_report_artifact_versions','m02r_parse_runs','m02r_parse_run_events','m02r_extracted_fields',
  'm10_daily_records','m10_daily_record_versions','m10_device_sync_batches','m02_hfg_proposals',
  'm02_fact_source_evidence','m02_fact_snapshot_manifests','m02_fact_snapshot_members','m02_hfg_reconciliation_receipts'
 ] LOOP
  EXECUTE format('CREATE TRIGGER gdec04_append_only BEFORE UPDATE OR DELETE ON fm_v14.%I FOR EACH ROW EXECUTE FUNCTION fm_v14.gdec04_reject_immutable_mutation()',t);
 END LOOP;
END
$triggers$;
REVOKE ALL ON FUNCTION fm_v14.gdec04_reject_immutable_mutation() FROM PUBLIC;

REVOKE ALL ON TABLE
 fm_v14.m02r_report_artifacts,fm_v14.m02r_report_artifact_versions,fm_v14.m02r_parse_runs,
 fm_v14.m02r_parse_run_events,fm_v14.m02r_extracted_fields,
 fm_v14.m10_daily_records,fm_v14.m10_daily_record_versions,fm_v14.m10_daily_record_heads,fm_v14.m10_device_sync_batches,
 fm_v14.m02_hfg_proposals,fm_v14.m02_fact_source_evidence,fm_v14.m02_fact_snapshot_manifests,
 fm_v14.m02_fact_snapshot_members,fm_v14.m02_hfg_reconciliation_receipts FROM PUBLIC;

GRANT SELECT,INSERT ON fm_v14.m02r_report_artifacts,fm_v14.m02r_report_artifact_versions,
 fm_v14.m02r_parse_runs,fm_v14.m02r_parse_run_events,fm_v14.m02r_extracted_fields TO fm_v14_m02r;
GRANT SELECT ON fm_v14.m02r_report_artifacts,fm_v14.m02r_report_artifact_versions,
 fm_v14.m02r_parse_runs,fm_v14.m02r_parse_run_events,fm_v14.m02r_extracted_fields TO fm_v14_m02;

GRANT SELECT,INSERT ON fm_v14.m10_daily_records,fm_v14.m10_daily_record_versions,
 fm_v14.m10_daily_record_heads,fm_v14.m10_device_sync_batches TO fm_v14_m10;
GRANT UPDATE(current_version_ref,current_version_no,updated_at) ON fm_v14.m10_daily_record_heads TO fm_v14_m10;
GRANT SELECT ON fm_v14.m10_daily_records,fm_v14.m10_daily_record_versions,
 fm_v14.m10_daily_record_heads,fm_v14.m10_device_sync_batches TO fm_v14_m02,fm_v14_m04;

GRANT SELECT,INSERT ON fm_v14.m02_hfg_proposals TO fm_v14_m02;
GRANT SELECT,INSERT ON fm_v14.m02_fact_source_evidence TO fm_v14_m02,fm_v14_m02r,fm_v14_m10;
GRANT SELECT,INSERT ON fm_v14.m02_fact_snapshot_manifests,fm_v14.m02_fact_snapshot_members TO fm_v14_m02;
GRANT SELECT ON fm_v14.m02_fact_snapshot_manifests,fm_v14.m02_fact_snapshot_members TO fm_v14_m04;
GRANT SELECT,INSERT ON fm_v14.m02_hfg_reconciliation_receipts TO fm_v14_m02;
), source_evidence_ref text,
 PRIMARY KEY(tenant_id,snapshot_id,fact_version_ref),
 FOREIGN KEY(tenant_id,snapshot_id,subject_person_id) REFERENCES fm_v14.m02_fact_snapshot_manifests(tenant_id,snapshot_id,subject_person_id)
);
CREATE TABLE fm_v14.m02_hfg_reconciliation_receipts (
 tenant_id uuid NOT NULL, subject_person_id uuid NOT NULL, reconciliation_id uuid NOT NULL,
 operation_ref text NOT NULL, idempotency_key_hash text NOT NULL CHECK(idempotency_key_hash~'^[0-9a-f]{64}$'),
 request_hash text NOT NULL CHECK(request_hash~'^[0-9a-f]{64}$'),
 resolution_code text NOT NULL CHECK(resolution_code IN ('MATCHED_COMMITTED','MATCHED_NOT_COMMITTED','STILL_PROCESSING','HASH_MISMATCH','MANUAL_REVIEW','NOT_FOUND_WITHIN_RETENTION')),
 original_receipt_ref text, fact_version_ref text, event_ref text,
 checked_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 PRIMARY KEY(tenant_id,reconciliation_id),
 FOREIGN KEY(tenant_id,subject_person_id) REFERENCES fm_v14.m01_subjects(tenant_id,subject_person_id)
);

-- FORCE RLS on every candidate physical table.
DO $rls$
DECLARE t text;
BEGIN
 FOREACH t IN ARRAY ARRAY[
  'm02r_report_artifacts','m02r_report_artifact_versions','m02r_parse_runs','m02r_parse_run_events','m02r_extracted_fields',
  'm10_daily_records','m10_daily_record_versions','m10_daily_record_heads','m10_device_sync_batches',
  'm02_hfg_proposals','m02_fact_source_evidence','m02_fact_snapshot_manifests','m02_fact_snapshot_members','m02_hfg_reconciliation_receipts'
 ] LOOP
  EXECUTE format('ALTER TABLE fm_v14.%I ENABLE ROW LEVEL SECURITY',t);
  EXECUTE format('ALTER TABLE fm_v14.%I FORCE ROW LEVEL SECURITY',t);
 END LOOP;
END
$rls$;

DO $policies$
DECLARE t text;
BEGIN
 FOREACH t IN ARRAY ARRAY['m02r_report_artifacts','m02r_report_artifact_versions','m02r_parse_runs','m02r_parse_run_events','m02r_extracted_fields'] LOOP
  EXECUTE format('CREATE POLICY gdec04_m02r_read ON fm_v14.%I FOR SELECT TO fm_v14_m02r,fm_v14_m02 USING(fm_v14.has_scope(tenant_id,subject_person_id,''HEALTH_READ''))',t);
  EXECUTE format('CREATE POLICY gdec04_m02r_insert ON fm_v14.%I FOR INSERT TO fm_v14_m02r WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,''FACT_WRITE''))',t);
 END LOOP;
 FOREACH t IN ARRAY ARRAY['m10_daily_records','m10_daily_record_versions','m10_daily_record_heads','m10_device_sync_batches'] LOOP
  EXECUTE format('CREATE POLICY gdec04_m10_read ON fm_v14.%I FOR SELECT TO fm_v14_m10,fm_v14_m02,fm_v14_m04 USING(fm_v14.has_scope(tenant_id,subject_person_id,''HEALTH_READ''))',t);
 END LOOP;
 FOREACH t IN ARRAY ARRAY['m10_daily_records','m10_daily_record_versions','m10_device_sync_batches'] LOOP
  EXECUTE format('CREATE POLICY gdec04_m10_insert ON fm_v14.%I FOR INSERT TO fm_v14_m10 WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,''FACT_WRITE''))',t);
 END LOOP;
 CREATE POLICY gdec04_m10_head_insert ON fm_v14.m10_daily_record_heads FOR INSERT TO fm_v14_m10
  WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
 CREATE POLICY gdec04_m10_head_update ON fm_v14.m10_daily_record_heads FOR UPDATE TO fm_v14_m10
  USING(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'))
  WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
 CREATE POLICY gdec04_hfg_read ON fm_v14.m02_hfg_proposals FOR SELECT TO fm_v14_m02
  USING(fm_v14.has_scope(tenant_id,subject_person_id,'HEALTH_READ'));
 CREATE POLICY gdec04_hfg_insert ON fm_v14.m02_hfg_proposals FOR INSERT TO fm_v14_m02
  WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
 CREATE POLICY gdec04_evidence_read ON fm_v14.m02_fact_source_evidence FOR SELECT TO fm_v14_m02,fm_v14_m02r,fm_v14_m10
  USING(fm_v14.has_scope(tenant_id,subject_person_id,'HEALTH_READ'));
 CREATE POLICY gdec04_evidence_insert ON fm_v14.m02_fact_source_evidence FOR INSERT TO fm_v14_m02,fm_v14_m02r,fm_v14_m10
  WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
 CREATE POLICY gdec04_snapshot_read ON fm_v14.m02_fact_snapshot_manifests FOR SELECT TO fm_v14_m02,fm_v14_m04
  USING(fm_v14.has_scope(tenant_id,subject_person_id,'HEALTH_READ'));
 CREATE POLICY gdec04_snapshot_insert ON fm_v14.m02_fact_snapshot_manifests FOR INSERT TO fm_v14_m02
  WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
 CREATE POLICY gdec04_snapshot_member_read ON fm_v14.m02_fact_snapshot_members FOR SELECT TO fm_v14_m02,fm_v14_m04
  USING(tenant_id=fm_v14.ctx_tenant());
 CREATE POLICY gdec04_snapshot_member_insert ON fm_v14.m02_fact_snapshot_members FOR INSERT TO fm_v14_m02
  WITH CHECK(tenant_id=fm_v14.ctx_tenant());
 CREATE POLICY gdec04_recon_read ON fm_v14.m02_hfg_reconciliation_receipts FOR SELECT TO fm_v14_m02
  USING(fm_v14.has_scope(tenant_id,subject_person_id,'HEALTH_READ'));
 CREATE POLICY gdec04_recon_insert ON fm_v14.m02_hfg_reconciliation_receipts FOR INSERT TO fm_v14_m02
  WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
END
$policies$;

CREATE FUNCTION fm_v14.gdec04_reject_immutable_mutation() RETURNS trigger
LANGUAGE plpgsql SET search_path=pg_catalog,fm_v14 AS $$
BEGIN
 RAISE EXCEPTION USING ERRCODE='55000', MESSAGE='GDEC04_APPEND_ONLY_OBJECT';
END $$;
DO $triggers$
DECLARE t text;
BEGIN
 FOREACH t IN ARRAY ARRAY[
  'm02r_report_artifacts','m02r_report_artifact_versions','m02r_parse_runs','m02r_parse_run_events','m02r_extracted_fields',
  'm10_daily_records','m10_daily_record_versions','m10_device_sync_batches','m02_hfg_proposals',
  'm02_fact_source_evidence','m02_fact_snapshot_manifests','m02_fact_snapshot_members','m02_hfg_reconciliation_receipts'
 ] LOOP
  EXECUTE format('CREATE TRIGGER gdec04_append_only BEFORE UPDATE OR DELETE ON fm_v14.%I FOR EACH ROW EXECUTE FUNCTION fm_v14.gdec04_reject_immutable_mutation()',t);
 END LOOP;
END
$triggers$;

REVOKE ALL ON TABLE
 fm_v14.m02r_report_artifacts,fm_v14.m02r_report_artifact_versions,fm_v14.m02r_parse_runs,
 fm_v14.m02r_parse_run_events,fm_v14.m02r_extracted_fields,
 fm_v14.m10_daily_records,fm_v14.m10_daily_record_versions,fm_v14.m10_daily_record_heads,fm_v14.m10_device_sync_batches,
 fm_v14.m02_hfg_proposals,fm_v14.m02_fact_source_evidence,fm_v14.m02_fact_snapshot_manifests,
 fm_v14.m02_fact_snapshot_members,fm_v14.m02_hfg_reconciliation_receipts FROM PUBLIC;

GRANT SELECT,INSERT ON fm_v14.m02r_report_artifacts,fm_v14.m02r_report_artifact_versions,
 fm_v14.m02r_parse_runs,fm_v14.m02r_parse_run_events,fm_v14.m02r_extracted_fields TO fm_v14_m02r;
GRANT SELECT ON fm_v14.m02r_report_artifacts,fm_v14.m02r_report_artifact_versions,
 fm_v14.m02r_parse_runs,fm_v14.m02r_parse_run_events,fm_v14.m02r_extracted_fields TO fm_v14_m02;

GRANT SELECT,INSERT ON fm_v14.m10_daily_records,fm_v14.m10_daily_record_versions,
 fm_v14.m10_daily_record_heads,fm_v14.m10_device_sync_batches TO fm_v14_m10;
GRANT UPDATE(current_version_ref,current_version_no,updated_at) ON fm_v14.m10_daily_record_heads TO fm_v14_m10;
GRANT SELECT ON fm_v14.m10_daily_records,fm_v14.m10_daily_record_versions,
 fm_v14.m10_daily_record_heads,fm_v14.m10_device_sync_batches TO fm_v14_m02,fm_v14_m04;

GRANT SELECT,INSERT ON fm_v14.m02_hfg_proposals TO fm_v14_m02;
GRANT SELECT,INSERT ON fm_v14.m02_fact_source_evidence TO fm_v14_m02,fm_v14_m02r,fm_v14_m10;
GRANT SELECT,INSERT ON fm_v14.m02_fact_snapshot_manifests,fm_v14.m02_fact_snapshot_members TO fm_v14_m02;
GRANT SELECT ON fm_v14.m02_fact_snapshot_manifests,fm_v14.m02_fact_snapshot_members TO fm_v14_m04;
GRANT SELECT,INSERT ON fm_v14.m02_hfg_reconciliation_receipts TO fm_v14_m02;
),
 request_hash text NOT NULL CHECK(request_hash~'^[0-9a-f]{64}$'),
 resolution_code text NOT NULL CHECK(resolution_code IN ('MATCHED_COMMITTED','MATCHED_NOT_COMMITTED','STILL_PROCESSING','HASH_MISMATCH','MANUAL_REVIEW','NOT_FOUND_WITHIN_RETENTION')),
 original_receipt_ref text, fact_version_ref text, event_ref text,
 checked_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 PRIMARY KEY(tenant_id,reconciliation_id),
 FOREIGN KEY(tenant_id,subject_person_id) REFERENCES fm_v14.m01_subjects(tenant_id,subject_person_id)
);

-- FORCE RLS on every candidate physical table.
DO $rls$
DECLARE t text;
BEGIN
 FOREACH t IN ARRAY ARRAY[
  'm02r_report_artifacts','m02r_report_artifact_versions','m02r_parse_runs','m02r_parse_run_events','m02r_extracted_fields',
  'm10_daily_records','m10_daily_record_versions','m10_daily_record_heads','m10_device_sync_batches',
  'm02_hfg_proposals','m02_fact_source_evidence','m02_fact_snapshot_manifests','m02_fact_snapshot_members','m02_hfg_reconciliation_receipts'
 ] LOOP
  EXECUTE format('ALTER TABLE fm_v14.%I ENABLE ROW LEVEL SECURITY',t);
  EXECUTE format('ALTER TABLE fm_v14.%I FORCE ROW LEVEL SECURITY',t);
 END LOOP;
END
$rls$;

DO $policies$
DECLARE t text;
BEGIN
 FOREACH t IN ARRAY ARRAY['m02r_report_artifacts','m02r_report_artifact_versions','m02r_parse_runs','m02r_parse_run_events','m02r_extracted_fields'] LOOP
  EXECUTE format('CREATE POLICY gdec04_m02r_read ON fm_v14.%I FOR SELECT TO fm_v14_m02r,fm_v14_m02 USING(fm_v14.has_scope(tenant_id,subject_person_id,''HEALTH_READ''))',t);
  EXECUTE format('CREATE POLICY gdec04_m02r_insert ON fm_v14.%I FOR INSERT TO fm_v14_m02r WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,''FACT_WRITE''))',t);
 END LOOP;
 FOREACH t IN ARRAY ARRAY['m10_daily_records','m10_daily_record_versions','m10_daily_record_heads','m10_device_sync_batches'] LOOP
  EXECUTE format('CREATE POLICY gdec04_m10_read ON fm_v14.%I FOR SELECT TO fm_v14_m10,fm_v14_m02,fm_v14_m04 USING(fm_v14.has_scope(tenant_id,subject_person_id,''HEALTH_READ''))',t);
 END LOOP;
 FOREACH t IN ARRAY ARRAY['m10_daily_records','m10_daily_record_versions','m10_device_sync_batches'] LOOP
  EXECUTE format('CREATE POLICY gdec04_m10_insert ON fm_v14.%I FOR INSERT TO fm_v14_m10 WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,''FACT_WRITE''))',t);
 END LOOP;
 CREATE POLICY gdec04_m10_head_insert ON fm_v14.m10_daily_record_heads FOR INSERT TO fm_v14_m10
  WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
 CREATE POLICY gdec04_m10_head_update ON fm_v14.m10_daily_record_heads FOR UPDATE TO fm_v14_m10
  USING(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'))
  WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
 CREATE POLICY gdec04_hfg_read ON fm_v14.m02_hfg_proposals FOR SELECT TO fm_v14_m02
  USING(fm_v14.has_scope(tenant_id,subject_person_id,'HEALTH_READ'));
 CREATE POLICY gdec04_hfg_insert ON fm_v14.m02_hfg_proposals FOR INSERT TO fm_v14_m02
  WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
 CREATE POLICY gdec04_evidence_read ON fm_v14.m02_fact_source_evidence FOR SELECT TO fm_v14_m02,fm_v14_m02r,fm_v14_m10
  USING(fm_v14.has_scope(tenant_id,subject_person_id,'HEALTH_READ'));
 CREATE POLICY gdec04_evidence_insert ON fm_v14.m02_fact_source_evidence FOR INSERT TO fm_v14_m02,fm_v14_m02r,fm_v14_m10
  WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
 CREATE POLICY gdec04_snapshot_read ON fm_v14.m02_fact_snapshot_manifests FOR SELECT TO fm_v14_m02,fm_v14_m04
  USING(fm_v14.has_scope(tenant_id,subject_person_id,'HEALTH_READ'));
 CREATE POLICY gdec04_snapshot_insert ON fm_v14.m02_fact_snapshot_manifests FOR INSERT TO fm_v14_m02
  WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
 CREATE POLICY gdec04_snapshot_member_read ON fm_v14.m02_fact_snapshot_members FOR SELECT TO fm_v14_m02,fm_v14_m04
  USING(fm_v14.has_scope(tenant_id,subject_person_id,'HEALTH_READ'));
 CREATE POLICY gdec04_snapshot_member_insert ON fm_v14.m02_fact_snapshot_members FOR INSERT TO fm_v14_m02
  WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
 CREATE POLICY gdec04_recon_read ON fm_v14.m02_hfg_reconciliation_receipts FOR SELECT TO fm_v14_m02
  USING(fm_v14.has_scope(tenant_id,subject_person_id,'HEALTH_READ'));
 CREATE POLICY gdec04_recon_insert ON fm_v14.m02_hfg_reconciliation_receipts FOR INSERT TO fm_v14_m02
  WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
END
$policies$;

CREATE FUNCTION fm_v14.gdec04_reject_immutable_mutation() RETURNS trigger
LANGUAGE plpgsql SET search_path=pg_catalog,fm_v14 AS $$
BEGIN
 RAISE EXCEPTION USING ERRCODE='55000', MESSAGE='GDEC04_APPEND_ONLY_OBJECT';
END $$;
DO $triggers$
DECLARE t text;
BEGIN
 FOREACH t IN ARRAY ARRAY[
  'm02r_report_artifacts','m02r_report_artifact_versions','m02r_parse_runs','m02r_parse_run_events','m02r_extracted_fields',
  'm10_daily_records','m10_daily_record_versions','m10_device_sync_batches','m02_hfg_proposals',
  'm02_fact_source_evidence','m02_fact_snapshot_manifests','m02_fact_snapshot_members','m02_hfg_reconciliation_receipts'
 ] LOOP
  EXECUTE format('CREATE TRIGGER gdec04_append_only BEFORE UPDATE OR DELETE ON fm_v14.%I FOR EACH ROW EXECUTE FUNCTION fm_v14.gdec04_reject_immutable_mutation()',t);
 END LOOP;
END
$triggers$;
REVOKE ALL ON FUNCTION fm_v14.gdec04_reject_immutable_mutation() FROM PUBLIC;

REVOKE ALL ON TABLE
 fm_v14.m02r_report_artifacts,fm_v14.m02r_report_artifact_versions,fm_v14.m02r_parse_runs,
 fm_v14.m02r_parse_run_events,fm_v14.m02r_extracted_fields,
 fm_v14.m10_daily_records,fm_v14.m10_daily_record_versions,fm_v14.m10_daily_record_heads,fm_v14.m10_device_sync_batches,
 fm_v14.m02_hfg_proposals,fm_v14.m02_fact_source_evidence,fm_v14.m02_fact_snapshot_manifests,
 fm_v14.m02_fact_snapshot_members,fm_v14.m02_hfg_reconciliation_receipts FROM PUBLIC;

GRANT SELECT,INSERT ON fm_v14.m02r_report_artifacts,fm_v14.m02r_report_artifact_versions,
 fm_v14.m02r_parse_runs,fm_v14.m02r_parse_run_events,fm_v14.m02r_extracted_fields TO fm_v14_m02r;
GRANT SELECT ON fm_v14.m02r_report_artifacts,fm_v14.m02r_report_artifact_versions,
 fm_v14.m02r_parse_runs,fm_v14.m02r_parse_run_events,fm_v14.m02r_extracted_fields TO fm_v14_m02;

GRANT SELECT,INSERT ON fm_v14.m10_daily_records,fm_v14.m10_daily_record_versions,
 fm_v14.m10_daily_record_heads,fm_v14.m10_device_sync_batches TO fm_v14_m10;
GRANT UPDATE(current_version_ref,current_version_no,updated_at) ON fm_v14.m10_daily_record_heads TO fm_v14_m10;
GRANT SELECT ON fm_v14.m10_daily_records,fm_v14.m10_daily_record_versions,
 fm_v14.m10_daily_record_heads,fm_v14.m10_device_sync_batches TO fm_v14_m02,fm_v14_m04;

GRANT SELECT,INSERT ON fm_v14.m02_hfg_proposals TO fm_v14_m02;
GRANT SELECT,INSERT ON fm_v14.m02_fact_source_evidence TO fm_v14_m02,fm_v14_m02r,fm_v14_m10;
GRANT SELECT,INSERT ON fm_v14.m02_fact_snapshot_manifests,fm_v14.m02_fact_snapshot_members TO fm_v14_m02;
GRANT SELECT ON fm_v14.m02_fact_snapshot_manifests,fm_v14.m02_fact_snapshot_members TO fm_v14_m04;
GRANT SELECT,INSERT ON fm_v14.m02_hfg_reconciliation_receipts TO fm_v14_m02;
), source_evidence_ref text,
 PRIMARY KEY(tenant_id,snapshot_id,fact_version_ref),
 FOREIGN KEY(tenant_id,snapshot_id,subject_person_id) REFERENCES fm_v14.m02_fact_snapshot_manifests(tenant_id,snapshot_id,subject_person_id)
);
CREATE TABLE fm_v14.m02_hfg_reconciliation_receipts (
 tenant_id uuid NOT NULL, subject_person_id uuid NOT NULL, reconciliation_id uuid NOT NULL,
 operation_ref text NOT NULL, idempotency_key_hash text NOT NULL CHECK(idempotency_key_hash ~ '^[0-9a-f]{64}),
 request_hash text NOT NULL CHECK(request_hash~'^[0-9a-f]{64}$'),
 resolution_code text NOT NULL CHECK(resolution_code IN ('MATCHED_COMMITTED','MATCHED_NOT_COMMITTED','STILL_PROCESSING','HASH_MISMATCH','MANUAL_REVIEW','NOT_FOUND_WITHIN_RETENTION')),
 original_receipt_ref text, fact_version_ref text, event_ref text,
 checked_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 PRIMARY KEY(tenant_id,reconciliation_id),
 FOREIGN KEY(tenant_id,subject_person_id) REFERENCES fm_v14.m01_subjects(tenant_id,subject_person_id)
);

-- FORCE RLS on every candidate physical table.
DO $rls$
DECLARE t text;
BEGIN
 FOREACH t IN ARRAY ARRAY[
  'm02r_report_artifacts','m02r_report_artifact_versions','m02r_parse_runs','m02r_parse_run_events','m02r_extracted_fields',
  'm10_daily_records','m10_daily_record_versions','m10_daily_record_heads','m10_device_sync_batches',
  'm02_hfg_proposals','m02_fact_source_evidence','m02_fact_snapshot_manifests','m02_fact_snapshot_members','m02_hfg_reconciliation_receipts'
 ] LOOP
  EXECUTE format('ALTER TABLE fm_v14.%I ENABLE ROW LEVEL SECURITY',t);
  EXECUTE format('ALTER TABLE fm_v14.%I FORCE ROW LEVEL SECURITY',t);
 END LOOP;
END
$rls$;

DO $policies$
DECLARE t text;
BEGIN
 FOREACH t IN ARRAY ARRAY['m02r_report_artifacts','m02r_report_artifact_versions','m02r_parse_runs','m02r_parse_run_events','m02r_extracted_fields'] LOOP
  EXECUTE format('CREATE POLICY gdec04_m02r_read ON fm_v14.%I FOR SELECT TO fm_v14_m02r,fm_v14_m02 USING(fm_v14.has_scope(tenant_id,subject_person_id,''HEALTH_READ''))',t);
  EXECUTE format('CREATE POLICY gdec04_m02r_insert ON fm_v14.%I FOR INSERT TO fm_v14_m02r WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,''FACT_WRITE''))',t);
 END LOOP;
 FOREACH t IN ARRAY ARRAY['m10_daily_records','m10_daily_record_versions','m10_daily_record_heads','m10_device_sync_batches'] LOOP
  EXECUTE format('CREATE POLICY gdec04_m10_read ON fm_v14.%I FOR SELECT TO fm_v14_m10,fm_v14_m02,fm_v14_m04 USING(fm_v14.has_scope(tenant_id,subject_person_id,''HEALTH_READ''))',t);
 END LOOP;
 FOREACH t IN ARRAY ARRAY['m10_daily_records','m10_daily_record_versions','m10_device_sync_batches'] LOOP
  EXECUTE format('CREATE POLICY gdec04_m10_insert ON fm_v14.%I FOR INSERT TO fm_v14_m10 WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,''FACT_WRITE''))',t);
 END LOOP;
 CREATE POLICY gdec04_m10_head_insert ON fm_v14.m10_daily_record_heads FOR INSERT TO fm_v14_m10
  WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
 CREATE POLICY gdec04_m10_head_update ON fm_v14.m10_daily_record_heads FOR UPDATE TO fm_v14_m10
  USING(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'))
  WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
 CREATE POLICY gdec04_hfg_read ON fm_v14.m02_hfg_proposals FOR SELECT TO fm_v14_m02
  USING(fm_v14.has_scope(tenant_id,subject_person_id,'HEALTH_READ'));
 CREATE POLICY gdec04_hfg_insert ON fm_v14.m02_hfg_proposals FOR INSERT TO fm_v14_m02
  WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
 CREATE POLICY gdec04_evidence_read ON fm_v14.m02_fact_source_evidence FOR SELECT TO fm_v14_m02,fm_v14_m02r,fm_v14_m10
  USING(fm_v14.has_scope(tenant_id,subject_person_id,'HEALTH_READ'));
 CREATE POLICY gdec04_evidence_insert ON fm_v14.m02_fact_source_evidence FOR INSERT TO fm_v14_m02,fm_v14_m02r,fm_v14_m10
  WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
 CREATE POLICY gdec04_snapshot_read ON fm_v14.m02_fact_snapshot_manifests FOR SELECT TO fm_v14_m02,fm_v14_m04
  USING(fm_v14.has_scope(tenant_id,subject_person_id,'HEALTH_READ'));
 CREATE POLICY gdec04_snapshot_insert ON fm_v14.m02_fact_snapshot_manifests FOR INSERT TO fm_v14_m02
  WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
 CREATE POLICY gdec04_snapshot_member_read ON fm_v14.m02_fact_snapshot_members FOR SELECT TO fm_v14_m02,fm_v14_m04
  USING(tenant_id=fm_v14.ctx_tenant());
 CREATE POLICY gdec04_snapshot_member_insert ON fm_v14.m02_fact_snapshot_members FOR INSERT TO fm_v14_m02
  WITH CHECK(tenant_id=fm_v14.ctx_tenant());
 CREATE POLICY gdec04_recon_read ON fm_v14.m02_hfg_reconciliation_receipts FOR SELECT TO fm_v14_m02
  USING(fm_v14.has_scope(tenant_id,subject_person_id,'HEALTH_READ'));
 CREATE POLICY gdec04_recon_insert ON fm_v14.m02_hfg_reconciliation_receipts FOR INSERT TO fm_v14_m02
  WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
END
$policies$;

CREATE FUNCTION fm_v14.gdec04_reject_immutable_mutation() RETURNS trigger
LANGUAGE plpgsql SET search_path=pg_catalog,fm_v14 AS $$
BEGIN
 RAISE EXCEPTION USING ERRCODE='55000', MESSAGE='GDEC04_APPEND_ONLY_OBJECT';
END $$;
DO $triggers$
DECLARE t text;
BEGIN
 FOREACH t IN ARRAY ARRAY[
  'm02r_report_artifacts','m02r_report_artifact_versions','m02r_parse_runs','m02r_parse_run_events','m02r_extracted_fields',
  'm10_daily_records','m10_daily_record_versions','m10_device_sync_batches','m02_hfg_proposals',
  'm02_fact_source_evidence','m02_fact_snapshot_manifests','m02_fact_snapshot_members','m02_hfg_reconciliation_receipts'
 ] LOOP
  EXECUTE format('CREATE TRIGGER gdec04_append_only BEFORE UPDATE OR DELETE ON fm_v14.%I FOR EACH ROW EXECUTE FUNCTION fm_v14.gdec04_reject_immutable_mutation()',t);
 END LOOP;
END
$triggers$;

REVOKE ALL ON TABLE
 fm_v14.m02r_report_artifacts,fm_v14.m02r_report_artifact_versions,fm_v14.m02r_parse_runs,
 fm_v14.m02r_parse_run_events,fm_v14.m02r_extracted_fields,
 fm_v14.m10_daily_records,fm_v14.m10_daily_record_versions,fm_v14.m10_daily_record_heads,fm_v14.m10_device_sync_batches,
 fm_v14.m02_hfg_proposals,fm_v14.m02_fact_source_evidence,fm_v14.m02_fact_snapshot_manifests,
 fm_v14.m02_fact_snapshot_members,fm_v14.m02_hfg_reconciliation_receipts FROM PUBLIC;

GRANT SELECT,INSERT ON fm_v14.m02r_report_artifacts,fm_v14.m02r_report_artifact_versions,
 fm_v14.m02r_parse_runs,fm_v14.m02r_parse_run_events,fm_v14.m02r_extracted_fields TO fm_v14_m02r;
GRANT SELECT ON fm_v14.m02r_report_artifacts,fm_v14.m02r_report_artifact_versions,
 fm_v14.m02r_parse_runs,fm_v14.m02r_parse_run_events,fm_v14.m02r_extracted_fields TO fm_v14_m02;

GRANT SELECT,INSERT ON fm_v14.m10_daily_records,fm_v14.m10_daily_record_versions,
 fm_v14.m10_daily_record_heads,fm_v14.m10_device_sync_batches TO fm_v14_m10;
GRANT UPDATE(current_version_ref,current_version_no,updated_at) ON fm_v14.m10_daily_record_heads TO fm_v14_m10;
GRANT SELECT ON fm_v14.m10_daily_records,fm_v14.m10_daily_record_versions,
 fm_v14.m10_daily_record_heads,fm_v14.m10_device_sync_batches TO fm_v14_m02,fm_v14_m04;

GRANT SELECT,INSERT ON fm_v14.m02_hfg_proposals TO fm_v14_m02;
GRANT SELECT,INSERT ON fm_v14.m02_fact_source_evidence TO fm_v14_m02,fm_v14_m02r,fm_v14_m10;
GRANT SELECT,INSERT ON fm_v14.m02_fact_snapshot_manifests,fm_v14.m02_fact_snapshot_members TO fm_v14_m02;
GRANT SELECT ON fm_v14.m02_fact_snapshot_manifests,fm_v14.m02_fact_snapshot_members TO fm_v14_m04;
GRANT SELECT,INSERT ON fm_v14.m02_hfg_reconciliation_receipts TO fm_v14_m02;
),
 request_hash text NOT NULL CHECK(request_hash~'^[0-9a-f]{64}$'),
 resolution_code text NOT NULL CHECK(resolution_code IN ('MATCHED_COMMITTED','MATCHED_NOT_COMMITTED','STILL_PROCESSING','HASH_MISMATCH','MANUAL_REVIEW','NOT_FOUND_WITHIN_RETENTION')),
 original_receipt_ref text, fact_version_ref text, event_ref text,
 checked_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 PRIMARY KEY(tenant_id,reconciliation_id),
 FOREIGN KEY(tenant_id,subject_person_id) REFERENCES fm_v14.m01_subjects(tenant_id,subject_person_id)
);

-- FORCE RLS on every candidate physical table.
DO $rls$
DECLARE t text;
BEGIN
 FOREACH t IN ARRAY ARRAY[
  'm02r_report_artifacts','m02r_report_artifact_versions','m02r_parse_runs','m02r_parse_run_events','m02r_extracted_fields',
  'm10_daily_records','m10_daily_record_versions','m10_daily_record_heads','m10_device_sync_batches',
  'm02_hfg_proposals','m02_fact_source_evidence','m02_fact_snapshot_manifests','m02_fact_snapshot_members','m02_hfg_reconciliation_receipts'
 ] LOOP
  EXECUTE format('ALTER TABLE fm_v14.%I ENABLE ROW LEVEL SECURITY',t);
  EXECUTE format('ALTER TABLE fm_v14.%I FORCE ROW LEVEL SECURITY',t);
 END LOOP;
END
$rls$;

DO $policies$
DECLARE t text;
BEGIN
 FOREACH t IN ARRAY ARRAY['m02r_report_artifacts','m02r_report_artifact_versions','m02r_parse_runs','m02r_parse_run_events','m02r_extracted_fields'] LOOP
  EXECUTE format('CREATE POLICY gdec04_m02r_read ON fm_v14.%I FOR SELECT TO fm_v14_m02r,fm_v14_m02 USING(fm_v14.has_scope(tenant_id,subject_person_id,''HEALTH_READ''))',t);
  EXECUTE format('CREATE POLICY gdec04_m02r_insert ON fm_v14.%I FOR INSERT TO fm_v14_m02r WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,''FACT_WRITE''))',t);
 END LOOP;
 FOREACH t IN ARRAY ARRAY['m10_daily_records','m10_daily_record_versions','m10_daily_record_heads','m10_device_sync_batches'] LOOP
  EXECUTE format('CREATE POLICY gdec04_m10_read ON fm_v14.%I FOR SELECT TO fm_v14_m10,fm_v14_m02,fm_v14_m04 USING(fm_v14.has_scope(tenant_id,subject_person_id,''HEALTH_READ''))',t);
 END LOOP;
 FOREACH t IN ARRAY ARRAY['m10_daily_records','m10_daily_record_versions','m10_device_sync_batches'] LOOP
  EXECUTE format('CREATE POLICY gdec04_m10_insert ON fm_v14.%I FOR INSERT TO fm_v14_m10 WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,''FACT_WRITE''))',t);
 END LOOP;
 CREATE POLICY gdec04_m10_head_insert ON fm_v14.m10_daily_record_heads FOR INSERT TO fm_v14_m10
  WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
 CREATE POLICY gdec04_m10_head_update ON fm_v14.m10_daily_record_heads FOR UPDATE TO fm_v14_m10
  USING(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'))
  WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
 CREATE POLICY gdec04_hfg_read ON fm_v14.m02_hfg_proposals FOR SELECT TO fm_v14_m02
  USING(fm_v14.has_scope(tenant_id,subject_person_id,'HEALTH_READ'));
 CREATE POLICY gdec04_hfg_insert ON fm_v14.m02_hfg_proposals FOR INSERT TO fm_v14_m02
  WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
 CREATE POLICY gdec04_evidence_read ON fm_v14.m02_fact_source_evidence FOR SELECT TO fm_v14_m02,fm_v14_m02r,fm_v14_m10
  USING(fm_v14.has_scope(tenant_id,subject_person_id,'HEALTH_READ'));
 CREATE POLICY gdec04_evidence_insert ON fm_v14.m02_fact_source_evidence FOR INSERT TO fm_v14_m02,fm_v14_m02r,fm_v14_m10
  WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
 CREATE POLICY gdec04_snapshot_read ON fm_v14.m02_fact_snapshot_manifests FOR SELECT TO fm_v14_m02,fm_v14_m04
  USING(fm_v14.has_scope(tenant_id,subject_person_id,'HEALTH_READ'));
 CREATE POLICY gdec04_snapshot_insert ON fm_v14.m02_fact_snapshot_manifests FOR INSERT TO fm_v14_m02
  WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
 CREATE POLICY gdec04_snapshot_member_read ON fm_v14.m02_fact_snapshot_members FOR SELECT TO fm_v14_m02,fm_v14_m04
  USING(tenant_id=fm_v14.ctx_tenant());
 CREATE POLICY gdec04_snapshot_member_insert ON fm_v14.m02_fact_snapshot_members FOR INSERT TO fm_v14_m02
  WITH CHECK(tenant_id=fm_v14.ctx_tenant());
 CREATE POLICY gdec04_recon_read ON fm_v14.m02_hfg_reconciliation_receipts FOR SELECT TO fm_v14_m02
  USING(fm_v14.has_scope(tenant_id,subject_person_id,'HEALTH_READ'));
 CREATE POLICY gdec04_recon_insert ON fm_v14.m02_hfg_reconciliation_receipts FOR INSERT TO fm_v14_m02
  WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
END
$policies$;

CREATE FUNCTION fm_v14.gdec04_reject_immutable_mutation() RETURNS trigger
LANGUAGE plpgsql SET search_path=pg_catalog,fm_v14 AS $$
BEGIN
 RAISE EXCEPTION USING ERRCODE='55000', MESSAGE='GDEC04_APPEND_ONLY_OBJECT';
END $$;
DO $triggers$
DECLARE t text;
BEGIN
 FOREACH t IN ARRAY ARRAY[
  'm02r_report_artifacts','m02r_report_artifact_versions','m02r_parse_runs','m02r_parse_run_events','m02r_extracted_fields',
  'm10_daily_records','m10_daily_record_versions','m10_device_sync_batches','m02_hfg_proposals',
  'm02_fact_source_evidence','m02_fact_snapshot_manifests','m02_fact_snapshot_members','m02_hfg_reconciliation_receipts'
 ] LOOP
  EXECUTE format('CREATE TRIGGER gdec04_append_only BEFORE UPDATE OR DELETE ON fm_v14.%I FOR EACH ROW EXECUTE FUNCTION fm_v14.gdec04_reject_immutable_mutation()',t);
 END LOOP;
END
$triggers$;

REVOKE ALL ON TABLE
 fm_v14.m02r_report_artifacts,fm_v14.m02r_report_artifact_versions,fm_v14.m02r_parse_runs,
 fm_v14.m02r_parse_run_events,fm_v14.m02r_extracted_fields,
 fm_v14.m10_daily_records,fm_v14.m10_daily_record_versions,fm_v14.m10_daily_record_heads,fm_v14.m10_device_sync_batches,
 fm_v14.m02_hfg_proposals,fm_v14.m02_fact_source_evidence,fm_v14.m02_fact_snapshot_manifests,
 fm_v14.m02_fact_snapshot_members,fm_v14.m02_hfg_reconciliation_receipts FROM PUBLIC;

GRANT SELECT,INSERT ON fm_v14.m02r_report_artifacts,fm_v14.m02r_report_artifact_versions,
 fm_v14.m02r_parse_runs,fm_v14.m02r_parse_run_events,fm_v14.m02r_extracted_fields TO fm_v14_m02r;
GRANT SELECT ON fm_v14.m02r_report_artifacts,fm_v14.m02r_report_artifact_versions,
 fm_v14.m02r_parse_runs,fm_v14.m02r_parse_run_events,fm_v14.m02r_extracted_fields TO fm_v14_m02;

GRANT SELECT,INSERT ON fm_v14.m10_daily_records,fm_v14.m10_daily_record_versions,
 fm_v14.m10_daily_record_heads,fm_v14.m10_device_sync_batches TO fm_v14_m10;
GRANT UPDATE(current_version_ref,current_version_no,updated_at) ON fm_v14.m10_daily_record_heads TO fm_v14_m10;
GRANT SELECT ON fm_v14.m10_daily_records,fm_v14.m10_daily_record_versions,
 fm_v14.m10_daily_record_heads,fm_v14.m10_device_sync_batches TO fm_v14_m02,fm_v14_m04;

GRANT SELECT,INSERT ON fm_v14.m02_hfg_proposals TO fm_v14_m02;
GRANT SELECT,INSERT ON fm_v14.m02_fact_source_evidence TO fm_v14_m02,fm_v14_m02r,fm_v14_m10;
GRANT SELECT,INSERT ON fm_v14.m02_fact_snapshot_manifests,fm_v14.m02_fact_snapshot_members TO fm_v14_m02;
GRANT SELECT ON fm_v14.m02_fact_snapshot_manifests,fm_v14.m02_fact_snapshot_members TO fm_v14_m04;
GRANT SELECT,INSERT ON fm_v14.m02_hfg_reconciliation_receipts TO fm_v14_m02;
),
 supersedes_record_version_ref uuid, missing_reason text,
 payload jsonb NOT NULL CHECK(jsonb_typeof(payload)='object'),
 PRIMARY KEY(tenant_id,record_id,record_version_ref),
 UNIQUE(tenant_id,subject_person_id,record_id,record_version_ref),
 UNIQUE(tenant_id,record_id,record_version),
 UNIQUE(tenant_id,subject_person_id,idempotency_key),
 FOREIGN KEY(tenant_id,subject_person_id,record_id) REFERENCES fm_v14.m10_daily_records(tenant_id,subject_person_id,record_id)
);
CREATE TABLE fm_v14.m10_daily_record_heads (
 tenant_id uuid NOT NULL, subject_person_id uuid NOT NULL, record_id uuid NOT NULL,
 current_version_ref uuid NOT NULL, current_version_no integer NOT NULL CHECK(current_version_no>0),
 updated_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 PRIMARY KEY(tenant_id,record_id),
 FOREIGN KEY(tenant_id,subject_person_id,record_id) REFERENCES fm_v14.m10_daily_records(tenant_id,subject_person_id,record_id),
 FOREIGN KEY(tenant_id,subject_person_id,record_id,current_version_ref)
  REFERENCES fm_v14.m10_daily_record_versions(tenant_id,subject_person_id,record_id,record_version_ref)
);
CREATE TABLE fm_v14.m10_device_sync_batches (
 tenant_id uuid NOT NULL, subject_person_id uuid NOT NULL, device_ref text NOT NULL,
 batch_ref text NOT NULL, payload_hash text NOT NULL CHECK(payload_hash~'^[0-9a-f]{64}$'),
 source_cursor text, received_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 PRIMARY KEY(tenant_id,device_ref,batch_ref),
 FOREIGN KEY(tenant_id,subject_person_id) REFERENCES fm_v14.m01_subjects(tenant_id,subject_person_id)
);

-- FACT02 proposal ledger; decision authority remains the existing m02_hfg_decisions + receipt projection.
CREATE TABLE fm_v14.m02_hfg_proposals (
 tenant_id uuid NOT NULL, subject_person_id uuid NOT NULL, proposal_id uuid NOT NULL,
 proposal_version integer NOT NULL CHECK(proposal_version>0),
 source_module text NOT NULL CHECK(source_module IN ('M02-R','M10','M07','PROFESSIONAL_ENTRY','DEVICE_ADAPTER')),
 source_ref text NOT NULL, source_version_ref text NOT NULL,
 idempotency_key text NOT NULL, request_hash text NOT NULL CHECK(request_hash ~ '^[0-9a-f]{64}),
 proposal_state text NOT NULL CHECK(proposal_state IN ('SUBMITTED','PROCESSING','DECIDED','CANCELLED','EXPIRED','REPLACED')),
 proposal_payload jsonb NOT NULL CHECK(jsonb_typeof(proposal_payload)='object'),
 created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 PRIMARY KEY(tenant_id,proposal_id,proposal_version),
 UNIQUE(tenant_id,subject_person_id,idempotency_key),
 FOREIGN KEY(tenant_id,subject_person_id) REFERENCES fm_v14.m01_subjects(tenant_id,subject_person_id)
);

-- FACT03 is a reference/verification ledger, not a second binary source store.
CREATE TABLE fm_v14.m02_fact_source_evidence (
 tenant_id uuid NOT NULL, subject_person_id uuid NOT NULL, evidence_id uuid NOT NULL,
 source_module text NOT NULL CHECK(source_module IN ('M02-R','M10','M07','PROFESSIONAL_ENTRY','DEVICE_ADAPTER')),
 source_object_ref text NOT NULL, source_version_ref text NOT NULL,
 evidence_kind text NOT NULL, source_origin text NOT NULL,
 source_hash text CHECK(source_hash IS NULL OR source_hash~'^[0-9a-f]{64}$'),
 source_check_state text NOT NULL,
 verification_receipt_ref text, verifier_actor_ref text, verified_at timestamptz,
 evidence_metadata jsonb NOT NULL DEFAULT '{}'::jsonb CHECK(jsonb_typeof(evidence_metadata)='object'),
 created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 PRIMARY KEY(tenant_id,evidence_id),
 UNIQUE(tenant_id,source_module,source_object_ref,source_version_ref,evidence_kind),
 FOREIGN KEY(tenant_id,subject_person_id) REFERENCES fm_v14.m01_subjects(tenant_id,subject_person_id)
);

-- FACT05 is a task-scoped immutable manifest of exact version references; it stores no fact values.
CREATE TABLE fm_v14.m02_fact_snapshot_manifests (
 tenant_id uuid NOT NULL, subject_person_id uuid NOT NULL, snapshot_id uuid NOT NULL,
 task_ref text NOT NULL, purpose_ref text NOT NULL, authorization_epoch bigint NOT NULL CHECK(authorization_epoch>0),
 effective_window_start timestamptz, effective_window_end timestamptz,
 known_at timestamptz NOT NULL, manifest_hash text NOT NULL CHECK(manifest_hash~'^[0-9a-f]{64}$'),
 created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 PRIMARY KEY(tenant_id,snapshot_id),
 UNIQUE(tenant_id,snapshot_id,subject_person_id),
 UNIQUE(tenant_id,task_ref,manifest_hash),
 CHECK(effective_window_end IS NULL OR effective_window_start IS NULL OR effective_window_end>=effective_window_start),
 FOREIGN KEY(tenant_id,subject_person_id) REFERENCES fm_v14.m01_subjects(tenant_id,subject_person_id)
);
CREATE TABLE fm_v14.m02_fact_snapshot_members (
 tenant_id uuid NOT NULL, subject_person_id uuid NOT NULL, snapshot_id uuid NOT NULL, fact_version_ref text NOT NULL,
 fact_hash text NOT NULL CHECK(fact_hash~'^[0-9a-f]{64}
CREATE TABLE fm_v14.m02_hfg_reconciliation_receipts (
 tenant_id uuid NOT NULL, subject_person_id uuid NOT NULL, reconciliation_id uuid NOT NULL,
 operation_ref text NOT NULL, idempotency_key_hash text NOT NULL CHECK(idempotency_key_hash ~ '^[0-9a-f]{64}),
 request_hash text NOT NULL CHECK(request_hash~'^[0-9a-f]{64}$'),
 resolution_code text NOT NULL CHECK(resolution_code IN ('MATCHED_COMMITTED','MATCHED_NOT_COMMITTED','STILL_PROCESSING','HASH_MISMATCH','MANUAL_REVIEW','NOT_FOUND_WITHIN_RETENTION')),
 original_receipt_ref text, fact_version_ref text, event_ref text,
 checked_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 PRIMARY KEY(tenant_id,reconciliation_id),
 FOREIGN KEY(tenant_id,subject_person_id) REFERENCES fm_v14.m01_subjects(tenant_id,subject_person_id)
);

-- FORCE RLS on every candidate physical table.
DO $rls$
DECLARE t text;
BEGIN
 FOREACH t IN ARRAY ARRAY[
  'm02r_report_artifacts','m02r_report_artifact_versions','m02r_parse_runs','m02r_parse_run_events','m02r_extracted_fields',
  'm10_daily_records','m10_daily_record_versions','m10_daily_record_heads','m10_device_sync_batches',
  'm02_hfg_proposals','m02_fact_source_evidence','m02_fact_snapshot_manifests','m02_fact_snapshot_members','m02_hfg_reconciliation_receipts'
 ] LOOP
  EXECUTE format('ALTER TABLE fm_v14.%I ENABLE ROW LEVEL SECURITY',t);
  EXECUTE format('ALTER TABLE fm_v14.%I FORCE ROW LEVEL SECURITY',t);
 END LOOP;
END
$rls$;

DO $policies$
DECLARE t text;
BEGIN
 FOREACH t IN ARRAY ARRAY['m02r_report_artifacts','m02r_report_artifact_versions','m02r_parse_runs','m02r_parse_run_events','m02r_extracted_fields'] LOOP
  EXECUTE format('CREATE POLICY gdec04_m02r_read ON fm_v14.%I FOR SELECT TO fm_v14_m02r,fm_v14_m02 USING(fm_v14.has_scope(tenant_id,subject_person_id,''HEALTH_READ''))',t);
  EXECUTE format('CREATE POLICY gdec04_m02r_insert ON fm_v14.%I FOR INSERT TO fm_v14_m02r WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,''FACT_WRITE''))',t);
 END LOOP;
 FOREACH t IN ARRAY ARRAY['m10_daily_records','m10_daily_record_versions','m10_daily_record_heads','m10_device_sync_batches'] LOOP
  EXECUTE format('CREATE POLICY gdec04_m10_read ON fm_v14.%I FOR SELECT TO fm_v14_m10,fm_v14_m02,fm_v14_m04 USING(fm_v14.has_scope(tenant_id,subject_person_id,''HEALTH_READ''))',t);
 END LOOP;
 FOREACH t IN ARRAY ARRAY['m10_daily_records','m10_daily_record_versions','m10_device_sync_batches'] LOOP
  EXECUTE format('CREATE POLICY gdec04_m10_insert ON fm_v14.%I FOR INSERT TO fm_v14_m10 WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,''FACT_WRITE''))',t);
 END LOOP;
 CREATE POLICY gdec04_m10_head_insert ON fm_v14.m10_daily_record_heads FOR INSERT TO fm_v14_m10
  WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
 CREATE POLICY gdec04_m10_head_update ON fm_v14.m10_daily_record_heads FOR UPDATE TO fm_v14_m10
  USING(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'))
  WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
 CREATE POLICY gdec04_hfg_read ON fm_v14.m02_hfg_proposals FOR SELECT TO fm_v14_m02
  USING(fm_v14.has_scope(tenant_id,subject_person_id,'HEALTH_READ'));
 CREATE POLICY gdec04_hfg_insert ON fm_v14.m02_hfg_proposals FOR INSERT TO fm_v14_m02
  WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
 CREATE POLICY gdec04_evidence_read ON fm_v14.m02_fact_source_evidence FOR SELECT TO fm_v14_m02,fm_v14_m02r,fm_v14_m10
  USING(fm_v14.has_scope(tenant_id,subject_person_id,'HEALTH_READ'));
 CREATE POLICY gdec04_evidence_insert ON fm_v14.m02_fact_source_evidence FOR INSERT TO fm_v14_m02,fm_v14_m02r,fm_v14_m10
  WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
 CREATE POLICY gdec04_snapshot_read ON fm_v14.m02_fact_snapshot_manifests FOR SELECT TO fm_v14_m02,fm_v14_m04
  USING(fm_v14.has_scope(tenant_id,subject_person_id,'HEALTH_READ'));
 CREATE POLICY gdec04_snapshot_insert ON fm_v14.m02_fact_snapshot_manifests FOR INSERT TO fm_v14_m02
  WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
 CREATE POLICY gdec04_snapshot_member_read ON fm_v14.m02_fact_snapshot_members FOR SELECT TO fm_v14_m02,fm_v14_m04
  USING(fm_v14.has_scope(tenant_id,subject_person_id,'HEALTH_READ'));
 CREATE POLICY gdec04_snapshot_member_insert ON fm_v14.m02_fact_snapshot_members FOR INSERT TO fm_v14_m02
  WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
 CREATE POLICY gdec04_recon_read ON fm_v14.m02_hfg_reconciliation_receipts FOR SELECT TO fm_v14_m02
  USING(fm_v14.has_scope(tenant_id,subject_person_id,'HEALTH_READ'));
 CREATE POLICY gdec04_recon_insert ON fm_v14.m02_hfg_reconciliation_receipts FOR INSERT TO fm_v14_m02
  WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
END
$policies$;

CREATE FUNCTION fm_v14.gdec04_reject_immutable_mutation() RETURNS trigger
LANGUAGE plpgsql SET search_path=pg_catalog,fm_v14 AS $$
BEGIN
 RAISE EXCEPTION USING ERRCODE='55000', MESSAGE='GDEC04_APPEND_ONLY_OBJECT';
END $$;
DO $triggers$
DECLARE t text;
BEGIN
 FOREACH t IN ARRAY ARRAY[
  'm02r_report_artifacts','m02r_report_artifact_versions','m02r_parse_runs','m02r_parse_run_events','m02r_extracted_fields',
  'm10_daily_records','m10_daily_record_versions','m10_device_sync_batches','m02_hfg_proposals',
  'm02_fact_source_evidence','m02_fact_snapshot_manifests','m02_fact_snapshot_members','m02_hfg_reconciliation_receipts'
 ] LOOP
  EXECUTE format('CREATE TRIGGER gdec04_append_only BEFORE UPDATE OR DELETE ON fm_v14.%I FOR EACH ROW EXECUTE FUNCTION fm_v14.gdec04_reject_immutable_mutation()',t);
 END LOOP;
END
$triggers$;
REVOKE ALL ON FUNCTION fm_v14.gdec04_reject_immutable_mutation() FROM PUBLIC;

REVOKE ALL ON TABLE
 fm_v14.m02r_report_artifacts,fm_v14.m02r_report_artifact_versions,fm_v14.m02r_parse_runs,
 fm_v14.m02r_parse_run_events,fm_v14.m02r_extracted_fields,
 fm_v14.m10_daily_records,fm_v14.m10_daily_record_versions,fm_v14.m10_daily_record_heads,fm_v14.m10_device_sync_batches,
 fm_v14.m02_hfg_proposals,fm_v14.m02_fact_source_evidence,fm_v14.m02_fact_snapshot_manifests,
 fm_v14.m02_fact_snapshot_members,fm_v14.m02_hfg_reconciliation_receipts FROM PUBLIC;

GRANT SELECT,INSERT ON fm_v14.m02r_report_artifacts,fm_v14.m02r_report_artifact_versions,
 fm_v14.m02r_parse_runs,fm_v14.m02r_parse_run_events,fm_v14.m02r_extracted_fields TO fm_v14_m02r;
GRANT SELECT ON fm_v14.m02r_report_artifacts,fm_v14.m02r_report_artifact_versions,
 fm_v14.m02r_parse_runs,fm_v14.m02r_parse_run_events,fm_v14.m02r_extracted_fields TO fm_v14_m02;

GRANT SELECT,INSERT ON fm_v14.m10_daily_records,fm_v14.m10_daily_record_versions,
 fm_v14.m10_daily_record_heads,fm_v14.m10_device_sync_batches TO fm_v14_m10;
GRANT UPDATE(current_version_ref,current_version_no,updated_at) ON fm_v14.m10_daily_record_heads TO fm_v14_m10;
GRANT SELECT ON fm_v14.m10_daily_records,fm_v14.m10_daily_record_versions,
 fm_v14.m10_daily_record_heads,fm_v14.m10_device_sync_batches TO fm_v14_m02,fm_v14_m04;

GRANT SELECT,INSERT ON fm_v14.m02_hfg_proposals TO fm_v14_m02;
GRANT SELECT,INSERT ON fm_v14.m02_fact_source_evidence TO fm_v14_m02,fm_v14_m02r,fm_v14_m10;
GRANT SELECT,INSERT ON fm_v14.m02_fact_snapshot_manifests,fm_v14.m02_fact_snapshot_members TO fm_v14_m02;
GRANT SELECT ON fm_v14.m02_fact_snapshot_manifests,fm_v14.m02_fact_snapshot_members TO fm_v14_m04;
GRANT SELECT,INSERT ON fm_v14.m02_hfg_reconciliation_receipts TO fm_v14_m02;
), source_evidence_ref text,
 PRIMARY KEY(tenant_id,snapshot_id,fact_version_ref),
 FOREIGN KEY(tenant_id,snapshot_id,subject_person_id) REFERENCES fm_v14.m02_fact_snapshot_manifests(tenant_id,snapshot_id,subject_person_id)
);
CREATE TABLE fm_v14.m02_hfg_reconciliation_receipts (
 tenant_id uuid NOT NULL, subject_person_id uuid NOT NULL, reconciliation_id uuid NOT NULL,
 operation_ref text NOT NULL, idempotency_key_hash text NOT NULL CHECK(idempotency_key_hash~'^[0-9a-f]{64}$'),
 request_hash text NOT NULL CHECK(request_hash~'^[0-9a-f]{64}$'),
 resolution_code text NOT NULL CHECK(resolution_code IN ('MATCHED_COMMITTED','MATCHED_NOT_COMMITTED','STILL_PROCESSING','HASH_MISMATCH','MANUAL_REVIEW','NOT_FOUND_WITHIN_RETENTION')),
 original_receipt_ref text, fact_version_ref text, event_ref text,
 checked_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 PRIMARY KEY(tenant_id,reconciliation_id),
 FOREIGN KEY(tenant_id,subject_person_id) REFERENCES fm_v14.m01_subjects(tenant_id,subject_person_id)
);

-- FORCE RLS on every candidate physical table.
DO $rls$
DECLARE t text;
BEGIN
 FOREACH t IN ARRAY ARRAY[
  'm02r_report_artifacts','m02r_report_artifact_versions','m02r_parse_runs','m02r_parse_run_events','m02r_extracted_fields',
  'm10_daily_records','m10_daily_record_versions','m10_daily_record_heads','m10_device_sync_batches',
  'm02_hfg_proposals','m02_fact_source_evidence','m02_fact_snapshot_manifests','m02_fact_snapshot_members','m02_hfg_reconciliation_receipts'
 ] LOOP
  EXECUTE format('ALTER TABLE fm_v14.%I ENABLE ROW LEVEL SECURITY',t);
  EXECUTE format('ALTER TABLE fm_v14.%I FORCE ROW LEVEL SECURITY',t);
 END LOOP;
END
$rls$;

DO $policies$
DECLARE t text;
BEGIN
 FOREACH t IN ARRAY ARRAY['m02r_report_artifacts','m02r_report_artifact_versions','m02r_parse_runs','m02r_parse_run_events','m02r_extracted_fields'] LOOP
  EXECUTE format('CREATE POLICY gdec04_m02r_read ON fm_v14.%I FOR SELECT TO fm_v14_m02r,fm_v14_m02 USING(fm_v14.has_scope(tenant_id,subject_person_id,''HEALTH_READ''))',t);
  EXECUTE format('CREATE POLICY gdec04_m02r_insert ON fm_v14.%I FOR INSERT TO fm_v14_m02r WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,''FACT_WRITE''))',t);
 END LOOP;
 FOREACH t IN ARRAY ARRAY['m10_daily_records','m10_daily_record_versions','m10_daily_record_heads','m10_device_sync_batches'] LOOP
  EXECUTE format('CREATE POLICY gdec04_m10_read ON fm_v14.%I FOR SELECT TO fm_v14_m10,fm_v14_m02,fm_v14_m04 USING(fm_v14.has_scope(tenant_id,subject_person_id,''HEALTH_READ''))',t);
 END LOOP;
 FOREACH t IN ARRAY ARRAY['m10_daily_records','m10_daily_record_versions','m10_device_sync_batches'] LOOP
  EXECUTE format('CREATE POLICY gdec04_m10_insert ON fm_v14.%I FOR INSERT TO fm_v14_m10 WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,''FACT_WRITE''))',t);
 END LOOP;
 CREATE POLICY gdec04_m10_head_insert ON fm_v14.m10_daily_record_heads FOR INSERT TO fm_v14_m10
  WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
 CREATE POLICY gdec04_m10_head_update ON fm_v14.m10_daily_record_heads FOR UPDATE TO fm_v14_m10
  USING(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'))
  WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
 CREATE POLICY gdec04_hfg_read ON fm_v14.m02_hfg_proposals FOR SELECT TO fm_v14_m02
  USING(fm_v14.has_scope(tenant_id,subject_person_id,'HEALTH_READ'));
 CREATE POLICY gdec04_hfg_insert ON fm_v14.m02_hfg_proposals FOR INSERT TO fm_v14_m02
  WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
 CREATE POLICY gdec04_evidence_read ON fm_v14.m02_fact_source_evidence FOR SELECT TO fm_v14_m02,fm_v14_m02r,fm_v14_m10
  USING(fm_v14.has_scope(tenant_id,subject_person_id,'HEALTH_READ'));
 CREATE POLICY gdec04_evidence_insert ON fm_v14.m02_fact_source_evidence FOR INSERT TO fm_v14_m02,fm_v14_m02r,fm_v14_m10
  WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
 CREATE POLICY gdec04_snapshot_read ON fm_v14.m02_fact_snapshot_manifests FOR SELECT TO fm_v14_m02,fm_v14_m04
  USING(fm_v14.has_scope(tenant_id,subject_person_id,'HEALTH_READ'));
 CREATE POLICY gdec04_snapshot_insert ON fm_v14.m02_fact_snapshot_manifests FOR INSERT TO fm_v14_m02
  WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
 CREATE POLICY gdec04_snapshot_member_read ON fm_v14.m02_fact_snapshot_members FOR SELECT TO fm_v14_m02,fm_v14_m04
  USING(tenant_id=fm_v14.ctx_tenant());
 CREATE POLICY gdec04_snapshot_member_insert ON fm_v14.m02_fact_snapshot_members FOR INSERT TO fm_v14_m02
  WITH CHECK(tenant_id=fm_v14.ctx_tenant());
 CREATE POLICY gdec04_recon_read ON fm_v14.m02_hfg_reconciliation_receipts FOR SELECT TO fm_v14_m02
  USING(fm_v14.has_scope(tenant_id,subject_person_id,'HEALTH_READ'));
 CREATE POLICY gdec04_recon_insert ON fm_v14.m02_hfg_reconciliation_receipts FOR INSERT TO fm_v14_m02
  WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
END
$policies$;

CREATE FUNCTION fm_v14.gdec04_reject_immutable_mutation() RETURNS trigger
LANGUAGE plpgsql SET search_path=pg_catalog,fm_v14 AS $$
BEGIN
 RAISE EXCEPTION USING ERRCODE='55000', MESSAGE='GDEC04_APPEND_ONLY_OBJECT';
END $$;
DO $triggers$
DECLARE t text;
BEGIN
 FOREACH t IN ARRAY ARRAY[
  'm02r_report_artifacts','m02r_report_artifact_versions','m02r_parse_runs','m02r_parse_run_events','m02r_extracted_fields',
  'm10_daily_records','m10_daily_record_versions','m10_device_sync_batches','m02_hfg_proposals',
  'm02_fact_source_evidence','m02_fact_snapshot_manifests','m02_fact_snapshot_members','m02_hfg_reconciliation_receipts'
 ] LOOP
  EXECUTE format('CREATE TRIGGER gdec04_append_only BEFORE UPDATE OR DELETE ON fm_v14.%I FOR EACH ROW EXECUTE FUNCTION fm_v14.gdec04_reject_immutable_mutation()',t);
 END LOOP;
END
$triggers$;

REVOKE ALL ON TABLE
 fm_v14.m02r_report_artifacts,fm_v14.m02r_report_artifact_versions,fm_v14.m02r_parse_runs,
 fm_v14.m02r_parse_run_events,fm_v14.m02r_extracted_fields,
 fm_v14.m10_daily_records,fm_v14.m10_daily_record_versions,fm_v14.m10_daily_record_heads,fm_v14.m10_device_sync_batches,
 fm_v14.m02_hfg_proposals,fm_v14.m02_fact_source_evidence,fm_v14.m02_fact_snapshot_manifests,
 fm_v14.m02_fact_snapshot_members,fm_v14.m02_hfg_reconciliation_receipts FROM PUBLIC;

GRANT SELECT,INSERT ON fm_v14.m02r_report_artifacts,fm_v14.m02r_report_artifact_versions,
 fm_v14.m02r_parse_runs,fm_v14.m02r_parse_run_events,fm_v14.m02r_extracted_fields TO fm_v14_m02r;
GRANT SELECT ON fm_v14.m02r_report_artifacts,fm_v14.m02r_report_artifact_versions,
 fm_v14.m02r_parse_runs,fm_v14.m02r_parse_run_events,fm_v14.m02r_extracted_fields TO fm_v14_m02;

GRANT SELECT,INSERT ON fm_v14.m10_daily_records,fm_v14.m10_daily_record_versions,
 fm_v14.m10_daily_record_heads,fm_v14.m10_device_sync_batches TO fm_v14_m10;
GRANT UPDATE(current_version_ref,current_version_no,updated_at) ON fm_v14.m10_daily_record_heads TO fm_v14_m10;
GRANT SELECT ON fm_v14.m10_daily_records,fm_v14.m10_daily_record_versions,
 fm_v14.m10_daily_record_heads,fm_v14.m10_device_sync_batches TO fm_v14_m02,fm_v14_m04;

GRANT SELECT,INSERT ON fm_v14.m02_hfg_proposals TO fm_v14_m02;
GRANT SELECT,INSERT ON fm_v14.m02_fact_source_evidence TO fm_v14_m02,fm_v14_m02r,fm_v14_m10;
GRANT SELECT,INSERT ON fm_v14.m02_fact_snapshot_manifests,fm_v14.m02_fact_snapshot_members TO fm_v14_m02;
GRANT SELECT ON fm_v14.m02_fact_snapshot_manifests,fm_v14.m02_fact_snapshot_members TO fm_v14_m04;
GRANT SELECT,INSERT ON fm_v14.m02_hfg_reconciliation_receipts TO fm_v14_m02;
),
 request_hash text NOT NULL CHECK(request_hash~'^[0-9a-f]{64}$'),
 resolution_code text NOT NULL CHECK(resolution_code IN ('MATCHED_COMMITTED','MATCHED_NOT_COMMITTED','STILL_PROCESSING','HASH_MISMATCH','MANUAL_REVIEW','NOT_FOUND_WITHIN_RETENTION')),
 original_receipt_ref text, fact_version_ref text, event_ref text,
 checked_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 PRIMARY KEY(tenant_id,reconciliation_id),
 FOREIGN KEY(tenant_id,subject_person_id) REFERENCES fm_v14.m01_subjects(tenant_id,subject_person_id)
);

-- FORCE RLS on every candidate physical table.
DO $rls$
DECLARE t text;
BEGIN
 FOREACH t IN ARRAY ARRAY[
  'm02r_report_artifacts','m02r_report_artifact_versions','m02r_parse_runs','m02r_parse_run_events','m02r_extracted_fields',
  'm10_daily_records','m10_daily_record_versions','m10_daily_record_heads','m10_device_sync_batches',
  'm02_hfg_proposals','m02_fact_source_evidence','m02_fact_snapshot_manifests','m02_fact_snapshot_members','m02_hfg_reconciliation_receipts'
 ] LOOP
  EXECUTE format('ALTER TABLE fm_v14.%I ENABLE ROW LEVEL SECURITY',t);
  EXECUTE format('ALTER TABLE fm_v14.%I FORCE ROW LEVEL SECURITY',t);
 END LOOP;
END
$rls$;

DO $policies$
DECLARE t text;
BEGIN
 FOREACH t IN ARRAY ARRAY['m02r_report_artifacts','m02r_report_artifact_versions','m02r_parse_runs','m02r_parse_run_events','m02r_extracted_fields'] LOOP
  EXECUTE format('CREATE POLICY gdec04_m02r_read ON fm_v14.%I FOR SELECT TO fm_v14_m02r,fm_v14_m02 USING(fm_v14.has_scope(tenant_id,subject_person_id,''HEALTH_READ''))',t);
  EXECUTE format('CREATE POLICY gdec04_m02r_insert ON fm_v14.%I FOR INSERT TO fm_v14_m02r WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,''FACT_WRITE''))',t);
 END LOOP;
 FOREACH t IN ARRAY ARRAY['m10_daily_records','m10_daily_record_versions','m10_daily_record_heads','m10_device_sync_batches'] LOOP
  EXECUTE format('CREATE POLICY gdec04_m10_read ON fm_v14.%I FOR SELECT TO fm_v14_m10,fm_v14_m02,fm_v14_m04 USING(fm_v14.has_scope(tenant_id,subject_person_id,''HEALTH_READ''))',t);
 END LOOP;
 FOREACH t IN ARRAY ARRAY['m10_daily_records','m10_daily_record_versions','m10_device_sync_batches'] LOOP
  EXECUTE format('CREATE POLICY gdec04_m10_insert ON fm_v14.%I FOR INSERT TO fm_v14_m10 WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,''FACT_WRITE''))',t);
 END LOOP;
 CREATE POLICY gdec04_m10_head_insert ON fm_v14.m10_daily_record_heads FOR INSERT TO fm_v14_m10
  WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
 CREATE POLICY gdec04_m10_head_update ON fm_v14.m10_daily_record_heads FOR UPDATE TO fm_v14_m10
  USING(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'))
  WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
 CREATE POLICY gdec04_hfg_read ON fm_v14.m02_hfg_proposals FOR SELECT TO fm_v14_m02
  USING(fm_v14.has_scope(tenant_id,subject_person_id,'HEALTH_READ'));
 CREATE POLICY gdec04_hfg_insert ON fm_v14.m02_hfg_proposals FOR INSERT TO fm_v14_m02
  WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
 CREATE POLICY gdec04_evidence_read ON fm_v14.m02_fact_source_evidence FOR SELECT TO fm_v14_m02,fm_v14_m02r,fm_v14_m10
  USING(fm_v14.has_scope(tenant_id,subject_person_id,'HEALTH_READ'));
 CREATE POLICY gdec04_evidence_insert ON fm_v14.m02_fact_source_evidence FOR INSERT TO fm_v14_m02,fm_v14_m02r,fm_v14_m10
  WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
 CREATE POLICY gdec04_snapshot_read ON fm_v14.m02_fact_snapshot_manifests FOR SELECT TO fm_v14_m02,fm_v14_m04
  USING(fm_v14.has_scope(tenant_id,subject_person_id,'HEALTH_READ'));
 CREATE POLICY gdec04_snapshot_insert ON fm_v14.m02_fact_snapshot_manifests FOR INSERT TO fm_v14_m02
  WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
 CREATE POLICY gdec04_snapshot_member_read ON fm_v14.m02_fact_snapshot_members FOR SELECT TO fm_v14_m02,fm_v14_m04
  USING(fm_v14.has_scope(tenant_id,subject_person_id,'HEALTH_READ'));
 CREATE POLICY gdec04_snapshot_member_insert ON fm_v14.m02_fact_snapshot_members FOR INSERT TO fm_v14_m02
  WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
 CREATE POLICY gdec04_recon_read ON fm_v14.m02_hfg_reconciliation_receipts FOR SELECT TO fm_v14_m02
  USING(fm_v14.has_scope(tenant_id,subject_person_id,'HEALTH_READ'));
 CREATE POLICY gdec04_recon_insert ON fm_v14.m02_hfg_reconciliation_receipts FOR INSERT TO fm_v14_m02
  WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
END
$policies$;

CREATE FUNCTION fm_v14.gdec04_reject_immutable_mutation() RETURNS trigger
LANGUAGE plpgsql SET search_path=pg_catalog,fm_v14 AS $$
BEGIN
 RAISE EXCEPTION USING ERRCODE='55000', MESSAGE='GDEC04_APPEND_ONLY_OBJECT';
END $$;
DO $triggers$
DECLARE t text;
BEGIN
 FOREACH t IN ARRAY ARRAY[
  'm02r_report_artifacts','m02r_report_artifact_versions','m02r_parse_runs','m02r_parse_run_events','m02r_extracted_fields',
  'm10_daily_records','m10_daily_record_versions','m10_device_sync_batches','m02_hfg_proposals',
  'm02_fact_source_evidence','m02_fact_snapshot_manifests','m02_fact_snapshot_members','m02_hfg_reconciliation_receipts'
 ] LOOP
  EXECUTE format('CREATE TRIGGER gdec04_append_only BEFORE UPDATE OR DELETE ON fm_v14.%I FOR EACH ROW EXECUTE FUNCTION fm_v14.gdec04_reject_immutable_mutation()',t);
 END LOOP;
END
$triggers$;
REVOKE ALL ON FUNCTION fm_v14.gdec04_reject_immutable_mutation() FROM PUBLIC;

REVOKE ALL ON TABLE
 fm_v14.m02r_report_artifacts,fm_v14.m02r_report_artifact_versions,fm_v14.m02r_parse_runs,
 fm_v14.m02r_parse_run_events,fm_v14.m02r_extracted_fields,
 fm_v14.m10_daily_records,fm_v14.m10_daily_record_versions,fm_v14.m10_daily_record_heads,fm_v14.m10_device_sync_batches,
 fm_v14.m02_hfg_proposals,fm_v14.m02_fact_source_evidence,fm_v14.m02_fact_snapshot_manifests,
 fm_v14.m02_fact_snapshot_members,fm_v14.m02_hfg_reconciliation_receipts FROM PUBLIC;

GRANT SELECT,INSERT ON fm_v14.m02r_report_artifacts,fm_v14.m02r_report_artifact_versions,
 fm_v14.m02r_parse_runs,fm_v14.m02r_parse_run_events,fm_v14.m02r_extracted_fields TO fm_v14_m02r;
GRANT SELECT ON fm_v14.m02r_report_artifacts,fm_v14.m02r_report_artifact_versions,
 fm_v14.m02r_parse_runs,fm_v14.m02r_parse_run_events,fm_v14.m02r_extracted_fields TO fm_v14_m02;

GRANT SELECT,INSERT ON fm_v14.m10_daily_records,fm_v14.m10_daily_record_versions,
 fm_v14.m10_daily_record_heads,fm_v14.m10_device_sync_batches TO fm_v14_m10;
GRANT UPDATE(current_version_ref,current_version_no,updated_at) ON fm_v14.m10_daily_record_heads TO fm_v14_m10;
GRANT SELECT ON fm_v14.m10_daily_records,fm_v14.m10_daily_record_versions,
 fm_v14.m10_daily_record_heads,fm_v14.m10_device_sync_batches TO fm_v14_m02,fm_v14_m04;

GRANT SELECT,INSERT ON fm_v14.m02_hfg_proposals TO fm_v14_m02;
GRANT SELECT,INSERT ON fm_v14.m02_fact_source_evidence TO fm_v14_m02,fm_v14_m02r,fm_v14_m10;
GRANT SELECT,INSERT ON fm_v14.m02_fact_snapshot_manifests,fm_v14.m02_fact_snapshot_members TO fm_v14_m02;
GRANT SELECT ON fm_v14.m02_fact_snapshot_manifests,fm_v14.m02_fact_snapshot_members TO fm_v14_m04;
GRANT SELECT,INSERT ON fm_v14.m02_hfg_reconciliation_receipts TO fm_v14_m02;
), source_evidence_ref text,
 PRIMARY KEY(tenant_id,snapshot_id,fact_version_ref),
 FOREIGN KEY(tenant_id,snapshot_id,subject_person_id) REFERENCES fm_v14.m02_fact_snapshot_manifests(tenant_id,snapshot_id,subject_person_id)
);
CREATE TABLE fm_v14.m02_hfg_reconciliation_receipts (
 tenant_id uuid NOT NULL, subject_person_id uuid NOT NULL, reconciliation_id uuid NOT NULL,
 operation_ref text NOT NULL, idempotency_key_hash text NOT NULL CHECK(idempotency_key_hash ~ '^[0-9a-f]{64}),
 request_hash text NOT NULL CHECK(request_hash~'^[0-9a-f]{64}$'),
 resolution_code text NOT NULL CHECK(resolution_code IN ('MATCHED_COMMITTED','MATCHED_NOT_COMMITTED','STILL_PROCESSING','HASH_MISMATCH','MANUAL_REVIEW','NOT_FOUND_WITHIN_RETENTION')),
 original_receipt_ref text, fact_version_ref text, event_ref text,
 checked_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 PRIMARY KEY(tenant_id,reconciliation_id),
 FOREIGN KEY(tenant_id,subject_person_id) REFERENCES fm_v14.m01_subjects(tenant_id,subject_person_id)
);

-- FORCE RLS on every candidate physical table.
DO $rls$
DECLARE t text;
BEGIN
 FOREACH t IN ARRAY ARRAY[
  'm02r_report_artifacts','m02r_report_artifact_versions','m02r_parse_runs','m02r_parse_run_events','m02r_extracted_fields',
  'm10_daily_records','m10_daily_record_versions','m10_daily_record_heads','m10_device_sync_batches',
  'm02_hfg_proposals','m02_fact_source_evidence','m02_fact_snapshot_manifests','m02_fact_snapshot_members','m02_hfg_reconciliation_receipts'
 ] LOOP
  EXECUTE format('ALTER TABLE fm_v14.%I ENABLE ROW LEVEL SECURITY',t);
  EXECUTE format('ALTER TABLE fm_v14.%I FORCE ROW LEVEL SECURITY',t);
 END LOOP;
END
$rls$;

DO $policies$
DECLARE t text;
BEGIN
 FOREACH t IN ARRAY ARRAY['m02r_report_artifacts','m02r_report_artifact_versions','m02r_parse_runs','m02r_parse_run_events','m02r_extracted_fields'] LOOP
  EXECUTE format('CREATE POLICY gdec04_m02r_read ON fm_v14.%I FOR SELECT TO fm_v14_m02r,fm_v14_m02 USING(fm_v14.has_scope(tenant_id,subject_person_id,''HEALTH_READ''))',t);
  EXECUTE format('CREATE POLICY gdec04_m02r_insert ON fm_v14.%I FOR INSERT TO fm_v14_m02r WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,''FACT_WRITE''))',t);
 END LOOP;
 FOREACH t IN ARRAY ARRAY['m10_daily_records','m10_daily_record_versions','m10_daily_record_heads','m10_device_sync_batches'] LOOP
  EXECUTE format('CREATE POLICY gdec04_m10_read ON fm_v14.%I FOR SELECT TO fm_v14_m10,fm_v14_m02,fm_v14_m04 USING(fm_v14.has_scope(tenant_id,subject_person_id,''HEALTH_READ''))',t);
 END LOOP;
 FOREACH t IN ARRAY ARRAY['m10_daily_records','m10_daily_record_versions','m10_device_sync_batches'] LOOP
  EXECUTE format('CREATE POLICY gdec04_m10_insert ON fm_v14.%I FOR INSERT TO fm_v14_m10 WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,''FACT_WRITE''))',t);
 END LOOP;
 CREATE POLICY gdec04_m10_head_insert ON fm_v14.m10_daily_record_heads FOR INSERT TO fm_v14_m10
  WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
 CREATE POLICY gdec04_m10_head_update ON fm_v14.m10_daily_record_heads FOR UPDATE TO fm_v14_m10
  USING(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'))
  WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
 CREATE POLICY gdec04_hfg_read ON fm_v14.m02_hfg_proposals FOR SELECT TO fm_v14_m02
  USING(fm_v14.has_scope(tenant_id,subject_person_id,'HEALTH_READ'));
 CREATE POLICY gdec04_hfg_insert ON fm_v14.m02_hfg_proposals FOR INSERT TO fm_v14_m02
  WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
 CREATE POLICY gdec04_evidence_read ON fm_v14.m02_fact_source_evidence FOR SELECT TO fm_v14_m02,fm_v14_m02r,fm_v14_m10
  USING(fm_v14.has_scope(tenant_id,subject_person_id,'HEALTH_READ'));
 CREATE POLICY gdec04_evidence_insert ON fm_v14.m02_fact_source_evidence FOR INSERT TO fm_v14_m02,fm_v14_m02r,fm_v14_m10
  WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
 CREATE POLICY gdec04_snapshot_read ON fm_v14.m02_fact_snapshot_manifests FOR SELECT TO fm_v14_m02,fm_v14_m04
  USING(fm_v14.has_scope(tenant_id,subject_person_id,'HEALTH_READ'));
 CREATE POLICY gdec04_snapshot_insert ON fm_v14.m02_fact_snapshot_manifests FOR INSERT TO fm_v14_m02
  WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
 CREATE POLICY gdec04_snapshot_member_read ON fm_v14.m02_fact_snapshot_members FOR SELECT TO fm_v14_m02,fm_v14_m04
  USING(tenant_id=fm_v14.ctx_tenant());
 CREATE POLICY gdec04_snapshot_member_insert ON fm_v14.m02_fact_snapshot_members FOR INSERT TO fm_v14_m02
  WITH CHECK(tenant_id=fm_v14.ctx_tenant());
 CREATE POLICY gdec04_recon_read ON fm_v14.m02_hfg_reconciliation_receipts FOR SELECT TO fm_v14_m02
  USING(fm_v14.has_scope(tenant_id,subject_person_id,'HEALTH_READ'));
 CREATE POLICY gdec04_recon_insert ON fm_v14.m02_hfg_reconciliation_receipts FOR INSERT TO fm_v14_m02
  WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
END
$policies$;

CREATE FUNCTION fm_v14.gdec04_reject_immutable_mutation() RETURNS trigger
LANGUAGE plpgsql SET search_path=pg_catalog,fm_v14 AS $$
BEGIN
 RAISE EXCEPTION USING ERRCODE='55000', MESSAGE='GDEC04_APPEND_ONLY_OBJECT';
END $$;
DO $triggers$
DECLARE t text;
BEGIN
 FOREACH t IN ARRAY ARRAY[
  'm02r_report_artifacts','m02r_report_artifact_versions','m02r_parse_runs','m02r_parse_run_events','m02r_extracted_fields',
  'm10_daily_records','m10_daily_record_versions','m10_device_sync_batches','m02_hfg_proposals',
  'm02_fact_source_evidence','m02_fact_snapshot_manifests','m02_fact_snapshot_members','m02_hfg_reconciliation_receipts'
 ] LOOP
  EXECUTE format('CREATE TRIGGER gdec04_append_only BEFORE UPDATE OR DELETE ON fm_v14.%I FOR EACH ROW EXECUTE FUNCTION fm_v14.gdec04_reject_immutable_mutation()',t);
 END LOOP;
END
$triggers$;

REVOKE ALL ON TABLE
 fm_v14.m02r_report_artifacts,fm_v14.m02r_report_artifact_versions,fm_v14.m02r_parse_runs,
 fm_v14.m02r_parse_run_events,fm_v14.m02r_extracted_fields,
 fm_v14.m10_daily_records,fm_v14.m10_daily_record_versions,fm_v14.m10_daily_record_heads,fm_v14.m10_device_sync_batches,
 fm_v14.m02_hfg_proposals,fm_v14.m02_fact_source_evidence,fm_v14.m02_fact_snapshot_manifests,
 fm_v14.m02_fact_snapshot_members,fm_v14.m02_hfg_reconciliation_receipts FROM PUBLIC;

GRANT SELECT,INSERT ON fm_v14.m02r_report_artifacts,fm_v14.m02r_report_artifact_versions,
 fm_v14.m02r_parse_runs,fm_v14.m02r_parse_run_events,fm_v14.m02r_extracted_fields TO fm_v14_m02r;
GRANT SELECT ON fm_v14.m02r_report_artifacts,fm_v14.m02r_report_artifact_versions,
 fm_v14.m02r_parse_runs,fm_v14.m02r_parse_run_events,fm_v14.m02r_extracted_fields TO fm_v14_m02;

GRANT SELECT,INSERT ON fm_v14.m10_daily_records,fm_v14.m10_daily_record_versions,
 fm_v14.m10_daily_record_heads,fm_v14.m10_device_sync_batches TO fm_v14_m10;
GRANT UPDATE(current_version_ref,current_version_no,updated_at) ON fm_v14.m10_daily_record_heads TO fm_v14_m10;
GRANT SELECT ON fm_v14.m10_daily_records,fm_v14.m10_daily_record_versions,
 fm_v14.m10_daily_record_heads,fm_v14.m10_device_sync_batches TO fm_v14_m02,fm_v14_m04;

GRANT SELECT,INSERT ON fm_v14.m02_hfg_proposals TO fm_v14_m02;
GRANT SELECT,INSERT ON fm_v14.m02_fact_source_evidence TO fm_v14_m02,fm_v14_m02r,fm_v14_m10;
GRANT SELECT,INSERT ON fm_v14.m02_fact_snapshot_manifests,fm_v14.m02_fact_snapshot_members TO fm_v14_m02;
GRANT SELECT ON fm_v14.m02_fact_snapshot_manifests,fm_v14.m02_fact_snapshot_members TO fm_v14_m04;
GRANT SELECT,INSERT ON fm_v14.m02_hfg_reconciliation_receipts TO fm_v14_m02;
),
 request_hash text NOT NULL CHECK(request_hash~'^[0-9a-f]{64}$'),
 resolution_code text NOT NULL CHECK(resolution_code IN ('MATCHED_COMMITTED','MATCHED_NOT_COMMITTED','STILL_PROCESSING','HASH_MISMATCH','MANUAL_REVIEW','NOT_FOUND_WITHIN_RETENTION')),
 original_receipt_ref text, fact_version_ref text, event_ref text,
 checked_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 PRIMARY KEY(tenant_id,reconciliation_id),
 FOREIGN KEY(tenant_id,subject_person_id) REFERENCES fm_v14.m01_subjects(tenant_id,subject_person_id)
);

-- FORCE RLS on every candidate physical table.
DO $rls$
DECLARE t text;
BEGIN
 FOREACH t IN ARRAY ARRAY[
  'm02r_report_artifacts','m02r_report_artifact_versions','m02r_parse_runs','m02r_parse_run_events','m02r_extracted_fields',
  'm10_daily_records','m10_daily_record_versions','m10_daily_record_heads','m10_device_sync_batches',
  'm02_hfg_proposals','m02_fact_source_evidence','m02_fact_snapshot_manifests','m02_fact_snapshot_members','m02_hfg_reconciliation_receipts'
 ] LOOP
  EXECUTE format('ALTER TABLE fm_v14.%I ENABLE ROW LEVEL SECURITY',t);
  EXECUTE format('ALTER TABLE fm_v14.%I FORCE ROW LEVEL SECURITY',t);
 END LOOP;
END
$rls$;

DO $policies$
DECLARE t text;
BEGIN
 FOREACH t IN ARRAY ARRAY['m02r_report_artifacts','m02r_report_artifact_versions','m02r_parse_runs','m02r_parse_run_events','m02r_extracted_fields'] LOOP
  EXECUTE format('CREATE POLICY gdec04_m02r_read ON fm_v14.%I FOR SELECT TO fm_v14_m02r,fm_v14_m02 USING(fm_v14.has_scope(tenant_id,subject_person_id,''HEALTH_READ''))',t);
  EXECUTE format('CREATE POLICY gdec04_m02r_insert ON fm_v14.%I FOR INSERT TO fm_v14_m02r WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,''FACT_WRITE''))',t);
 END LOOP;
 FOREACH t IN ARRAY ARRAY['m10_daily_records','m10_daily_record_versions','m10_daily_record_heads','m10_device_sync_batches'] LOOP
  EXECUTE format('CREATE POLICY gdec04_m10_read ON fm_v14.%I FOR SELECT TO fm_v14_m10,fm_v14_m02,fm_v14_m04 USING(fm_v14.has_scope(tenant_id,subject_person_id,''HEALTH_READ''))',t);
 END LOOP;
 FOREACH t IN ARRAY ARRAY['m10_daily_records','m10_daily_record_versions','m10_device_sync_batches'] LOOP
  EXECUTE format('CREATE POLICY gdec04_m10_insert ON fm_v14.%I FOR INSERT TO fm_v14_m10 WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,''FACT_WRITE''))',t);
 END LOOP;
 CREATE POLICY gdec04_m10_head_insert ON fm_v14.m10_daily_record_heads FOR INSERT TO fm_v14_m10
  WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
 CREATE POLICY gdec04_m10_head_update ON fm_v14.m10_daily_record_heads FOR UPDATE TO fm_v14_m10
  USING(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'))
  WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
 CREATE POLICY gdec04_hfg_read ON fm_v14.m02_hfg_proposals FOR SELECT TO fm_v14_m02
  USING(fm_v14.has_scope(tenant_id,subject_person_id,'HEALTH_READ'));
 CREATE POLICY gdec04_hfg_insert ON fm_v14.m02_hfg_proposals FOR INSERT TO fm_v14_m02
  WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
 CREATE POLICY gdec04_evidence_read ON fm_v14.m02_fact_source_evidence FOR SELECT TO fm_v14_m02,fm_v14_m02r,fm_v14_m10
  USING(fm_v14.has_scope(tenant_id,subject_person_id,'HEALTH_READ'));
 CREATE POLICY gdec04_evidence_insert ON fm_v14.m02_fact_source_evidence FOR INSERT TO fm_v14_m02,fm_v14_m02r,fm_v14_m10
  WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
 CREATE POLICY gdec04_snapshot_read ON fm_v14.m02_fact_snapshot_manifests FOR SELECT TO fm_v14_m02,fm_v14_m04
  USING(fm_v14.has_scope(tenant_id,subject_person_id,'HEALTH_READ'));
 CREATE POLICY gdec04_snapshot_insert ON fm_v14.m02_fact_snapshot_manifests FOR INSERT TO fm_v14_m02
  WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
 CREATE POLICY gdec04_snapshot_member_read ON fm_v14.m02_fact_snapshot_members FOR SELECT TO fm_v14_m02,fm_v14_m04
  USING(tenant_id=fm_v14.ctx_tenant());
 CREATE POLICY gdec04_snapshot_member_insert ON fm_v14.m02_fact_snapshot_members FOR INSERT TO fm_v14_m02
  WITH CHECK(tenant_id=fm_v14.ctx_tenant());
 CREATE POLICY gdec04_recon_read ON fm_v14.m02_hfg_reconciliation_receipts FOR SELECT TO fm_v14_m02
  USING(fm_v14.has_scope(tenant_id,subject_person_id,'HEALTH_READ'));
 CREATE POLICY gdec04_recon_insert ON fm_v14.m02_hfg_reconciliation_receipts FOR INSERT TO fm_v14_m02
  WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
END
$policies$;

CREATE FUNCTION fm_v14.gdec04_reject_immutable_mutation() RETURNS trigger
LANGUAGE plpgsql SET search_path=pg_catalog,fm_v14 AS $$
BEGIN
 RAISE EXCEPTION USING ERRCODE='55000', MESSAGE='GDEC04_APPEND_ONLY_OBJECT';
END $$;
DO $triggers$
DECLARE t text;
BEGIN
 FOREACH t IN ARRAY ARRAY[
  'm02r_report_artifacts','m02r_report_artifact_versions','m02r_parse_runs','m02r_parse_run_events','m02r_extracted_fields',
  'm10_daily_records','m10_daily_record_versions','m10_device_sync_batches','m02_hfg_proposals',
  'm02_fact_source_evidence','m02_fact_snapshot_manifests','m02_fact_snapshot_members','m02_hfg_reconciliation_receipts'
 ] LOOP
  EXECUTE format('CREATE TRIGGER gdec04_append_only BEFORE UPDATE OR DELETE ON fm_v14.%I FOR EACH ROW EXECUTE FUNCTION fm_v14.gdec04_reject_immutable_mutation()',t);
 END LOOP;
END
$triggers$;

REVOKE ALL ON TABLE
 fm_v14.m02r_report_artifacts,fm_v14.m02r_report_artifact_versions,fm_v14.m02r_parse_runs,
 fm_v14.m02r_parse_run_events,fm_v14.m02r_extracted_fields,
 fm_v14.m10_daily_records,fm_v14.m10_daily_record_versions,fm_v14.m10_daily_record_heads,fm_v14.m10_device_sync_batches,
 fm_v14.m02_hfg_proposals,fm_v14.m02_fact_source_evidence,fm_v14.m02_fact_snapshot_manifests,
 fm_v14.m02_fact_snapshot_members,fm_v14.m02_hfg_reconciliation_receipts FROM PUBLIC;

GRANT SELECT,INSERT ON fm_v14.m02r_report_artifacts,fm_v14.m02r_report_artifact_versions,
 fm_v14.m02r_parse_runs,fm_v14.m02r_parse_run_events,fm_v14.m02r_extracted_fields TO fm_v14_m02r;
GRANT SELECT ON fm_v14.m02r_report_artifacts,fm_v14.m02r_report_artifact_versions,
 fm_v14.m02r_parse_runs,fm_v14.m02r_parse_run_events,fm_v14.m02r_extracted_fields TO fm_v14_m02;

GRANT SELECT,INSERT ON fm_v14.m10_daily_records,fm_v14.m10_daily_record_versions,
 fm_v14.m10_daily_record_heads,fm_v14.m10_device_sync_batches TO fm_v14_m10;
GRANT UPDATE(current_version_ref,current_version_no,updated_at) ON fm_v14.m10_daily_record_heads TO fm_v14_m10;
GRANT SELECT ON fm_v14.m10_daily_records,fm_v14.m10_daily_record_versions,
 fm_v14.m10_daily_record_heads,fm_v14.m10_device_sync_batches TO fm_v14_m02,fm_v14_m04;

GRANT SELECT,INSERT ON fm_v14.m02_hfg_proposals TO fm_v14_m02;
GRANT SELECT,INSERT ON fm_v14.m02_fact_source_evidence TO fm_v14_m02,fm_v14_m02r,fm_v14_m10;
GRANT SELECT,INSERT ON fm_v14.m02_fact_snapshot_manifests,fm_v14.m02_fact_snapshot_members TO fm_v14_m02;
GRANT SELECT ON fm_v14.m02_fact_snapshot_manifests,fm_v14.m02_fact_snapshot_members TO fm_v14_m04;
GRANT SELECT,INSERT ON fm_v14.m02_hfg_reconciliation_receipts TO fm_v14_m02;
),
 proposal_state text NOT NULL CHECK(proposal_state IN ('SUBMITTED','PROCESSING','DECIDED','CANCELLED','EXPIRED','REPLACED')),
 proposal_payload jsonb NOT NULL CHECK(jsonb_typeof(proposal_payload)='object'),
 created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 PRIMARY KEY(tenant_id,proposal_id,proposal_version),
 UNIQUE(tenant_id,subject_person_id,idempotency_key),
 FOREIGN KEY(tenant_id,subject_person_id) REFERENCES fm_v14.m01_subjects(tenant_id,subject_person_id)
);

-- FACT03 is a reference/verification ledger, not a second binary source store.
CREATE TABLE fm_v14.m02_fact_source_evidence (
 tenant_id uuid NOT NULL, subject_person_id uuid NOT NULL, evidence_id uuid NOT NULL,
 source_module text NOT NULL CHECK(source_module IN ('M02-R','M10','M07','PROFESSIONAL_ENTRY','DEVICE_ADAPTER')),
 source_object_ref text NOT NULL, source_version_ref text NOT NULL,
 evidence_kind text NOT NULL, source_origin text NOT NULL,
 source_hash text CHECK(source_hash IS NULL OR source_hash~'^[0-9a-f]{64}$'),
 source_check_state text NOT NULL,
 verification_receipt_ref text, verifier_actor_ref text, verified_at timestamptz,
 evidence_metadata jsonb NOT NULL DEFAULT '{}'::jsonb CHECK(jsonb_typeof(evidence_metadata)='object'),
 created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 PRIMARY KEY(tenant_id,evidence_id),
 UNIQUE(tenant_id,source_module,source_object_ref,source_version_ref,evidence_kind),
 FOREIGN KEY(tenant_id,subject_person_id) REFERENCES fm_v14.m01_subjects(tenant_id,subject_person_id)
);

-- FACT05 is a task-scoped immutable manifest of exact version references; it stores no fact values.
CREATE TABLE fm_v14.m02_fact_snapshot_manifests (
 tenant_id uuid NOT NULL, subject_person_id uuid NOT NULL, snapshot_id uuid NOT NULL,
 task_ref text NOT NULL, purpose_ref text NOT NULL, authorization_epoch bigint NOT NULL CHECK(authorization_epoch>0),
 effective_window_start timestamptz, effective_window_end timestamptz,
 known_at timestamptz NOT NULL, manifest_hash text NOT NULL CHECK(manifest_hash~'^[0-9a-f]{64}$'),
 created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 PRIMARY KEY(tenant_id,snapshot_id),
 UNIQUE(tenant_id,snapshot_id,subject_person_id),
 UNIQUE(tenant_id,task_ref,manifest_hash),
 CHECK(effective_window_end IS NULL OR effective_window_start IS NULL OR effective_window_end>=effective_window_start),
 FOREIGN KEY(tenant_id,subject_person_id) REFERENCES fm_v14.m01_subjects(tenant_id,subject_person_id)
);
CREATE TABLE fm_v14.m02_fact_snapshot_members (
 tenant_id uuid NOT NULL, subject_person_id uuid NOT NULL, snapshot_id uuid NOT NULL, fact_version_ref text NOT NULL,
 fact_hash text NOT NULL CHECK(fact_hash~'^[0-9a-f]{64}
CREATE TABLE fm_v14.m02_hfg_reconciliation_receipts (
 tenant_id uuid NOT NULL, subject_person_id uuid NOT NULL, reconciliation_id uuid NOT NULL,
 operation_ref text NOT NULL, idempotency_key_hash text NOT NULL CHECK(idempotency_key_hash ~ '^[0-9a-f]{64}),
 request_hash text NOT NULL CHECK(request_hash ~ '^[0-9a-f]{64}),
 resolution_code text NOT NULL CHECK(resolution_code IN ('MATCHED_COMMITTED','MATCHED_NOT_COMMITTED','STILL_PROCESSING','HASH_MISMATCH','MANUAL_REVIEW','NOT_FOUND_WITHIN_RETENTION')),
 original_receipt_ref text, fact_version_ref text, event_ref text,
 checked_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 PRIMARY KEY(tenant_id,reconciliation_id),
 FOREIGN KEY(tenant_id,subject_person_id) REFERENCES fm_v14.m01_subjects(tenant_id,subject_person_id)
);

-- FORCE RLS on every candidate physical table.
DO $rls$
DECLARE t text;
BEGIN
 FOREACH t IN ARRAY ARRAY[
  'm02r_report_artifacts','m02r_report_artifact_versions','m02r_parse_runs','m02r_parse_run_events','m02r_extracted_fields',
  'm10_daily_records','m10_daily_record_versions','m10_daily_record_heads','m10_device_sync_batches',
  'm02_hfg_proposals','m02_fact_source_evidence','m02_fact_snapshot_manifests','m02_fact_snapshot_members','m02_hfg_reconciliation_receipts'
 ] LOOP
  EXECUTE format('ALTER TABLE fm_v14.%I ENABLE ROW LEVEL SECURITY',t);
  EXECUTE format('ALTER TABLE fm_v14.%I FORCE ROW LEVEL SECURITY',t);
 END LOOP;
END
$rls$;

DO $policies$
DECLARE t text;
BEGIN
 FOREACH t IN ARRAY ARRAY['m02r_report_artifacts','m02r_report_artifact_versions','m02r_parse_runs','m02r_parse_run_events','m02r_extracted_fields'] LOOP
  EXECUTE format('CREATE POLICY gdec04_m02r_read ON fm_v14.%I FOR SELECT TO fm_v14_m02r,fm_v14_m02 USING(fm_v14.has_scope(tenant_id,subject_person_id,''HEALTH_READ''))',t);
  EXECUTE format('CREATE POLICY gdec04_m02r_insert ON fm_v14.%I FOR INSERT TO fm_v14_m02r WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,''FACT_WRITE''))',t);
 END LOOP;
 FOREACH t IN ARRAY ARRAY['m10_daily_records','m10_daily_record_versions','m10_daily_record_heads','m10_device_sync_batches'] LOOP
  EXECUTE format('CREATE POLICY gdec04_m10_read ON fm_v14.%I FOR SELECT TO fm_v14_m10,fm_v14_m02,fm_v14_m04 USING(fm_v14.has_scope(tenant_id,subject_person_id,''HEALTH_READ''))',t);
 END LOOP;
 FOREACH t IN ARRAY ARRAY['m10_daily_records','m10_daily_record_versions','m10_device_sync_batches'] LOOP
  EXECUTE format('CREATE POLICY gdec04_m10_insert ON fm_v14.%I FOR INSERT TO fm_v14_m10 WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,''FACT_WRITE''))',t);
 END LOOP;
 CREATE POLICY gdec04_m10_head_insert ON fm_v14.m10_daily_record_heads FOR INSERT TO fm_v14_m10
  WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
 CREATE POLICY gdec04_m10_head_update ON fm_v14.m10_daily_record_heads FOR UPDATE TO fm_v14_m10
  USING(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'))
  WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
 CREATE POLICY gdec04_hfg_read ON fm_v14.m02_hfg_proposals FOR SELECT TO fm_v14_m02
  USING(fm_v14.has_scope(tenant_id,subject_person_id,'HEALTH_READ'));
 CREATE POLICY gdec04_hfg_insert ON fm_v14.m02_hfg_proposals FOR INSERT TO fm_v14_m02
  WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
 CREATE POLICY gdec04_evidence_read ON fm_v14.m02_fact_source_evidence FOR SELECT TO fm_v14_m02,fm_v14_m02r,fm_v14_m10
  USING(fm_v14.has_scope(tenant_id,subject_person_id,'HEALTH_READ'));
 CREATE POLICY gdec04_evidence_insert ON fm_v14.m02_fact_source_evidence FOR INSERT TO fm_v14_m02,fm_v14_m02r,fm_v14_m10
  WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
 CREATE POLICY gdec04_snapshot_read ON fm_v14.m02_fact_snapshot_manifests FOR SELECT TO fm_v14_m02,fm_v14_m04
  USING(fm_v14.has_scope(tenant_id,subject_person_id,'HEALTH_READ'));
 CREATE POLICY gdec04_snapshot_insert ON fm_v14.m02_fact_snapshot_manifests FOR INSERT TO fm_v14_m02
  WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
 CREATE POLICY gdec04_snapshot_member_read ON fm_v14.m02_fact_snapshot_members FOR SELECT TO fm_v14_m02,fm_v14_m04
  USING(fm_v14.has_scope(tenant_id,subject_person_id,'HEALTH_READ'));
 CREATE POLICY gdec04_snapshot_member_insert ON fm_v14.m02_fact_snapshot_members FOR INSERT TO fm_v14_m02
  WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
 CREATE POLICY gdec04_recon_read ON fm_v14.m02_hfg_reconciliation_receipts FOR SELECT TO fm_v14_m02
  USING(fm_v14.has_scope(tenant_id,subject_person_id,'HEALTH_READ'));
 CREATE POLICY gdec04_recon_insert ON fm_v14.m02_hfg_reconciliation_receipts FOR INSERT TO fm_v14_m02
  WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
END
$policies$;

CREATE FUNCTION fm_v14.gdec04_reject_immutable_mutation() RETURNS trigger
LANGUAGE plpgsql SET search_path=pg_catalog,fm_v14 AS $$
BEGIN
 RAISE EXCEPTION USING ERRCODE='55000', MESSAGE='GDEC04_APPEND_ONLY_OBJECT';
END $$;
DO $triggers$
DECLARE t text;
BEGIN
 FOREACH t IN ARRAY ARRAY[
  'm02r_report_artifacts','m02r_report_artifact_versions','m02r_parse_runs','m02r_parse_run_events','m02r_extracted_fields',
  'm10_daily_records','m10_daily_record_versions','m10_device_sync_batches','m02_hfg_proposals',
  'm02_fact_source_evidence','m02_fact_snapshot_manifests','m02_fact_snapshot_members','m02_hfg_reconciliation_receipts'
 ] LOOP
  EXECUTE format('CREATE TRIGGER gdec04_append_only BEFORE UPDATE OR DELETE ON fm_v14.%I FOR EACH ROW EXECUTE FUNCTION fm_v14.gdec04_reject_immutable_mutation()',t);
 END LOOP;
END
$triggers$;
REVOKE ALL ON FUNCTION fm_v14.gdec04_reject_immutable_mutation() FROM PUBLIC;

REVOKE ALL ON TABLE
 fm_v14.m02r_report_artifacts,fm_v14.m02r_report_artifact_versions,fm_v14.m02r_parse_runs,
 fm_v14.m02r_parse_run_events,fm_v14.m02r_extracted_fields,
 fm_v14.m10_daily_records,fm_v14.m10_daily_record_versions,fm_v14.m10_daily_record_heads,fm_v14.m10_device_sync_batches,
 fm_v14.m02_hfg_proposals,fm_v14.m02_fact_source_evidence,fm_v14.m02_fact_snapshot_manifests,
 fm_v14.m02_fact_snapshot_members,fm_v14.m02_hfg_reconciliation_receipts FROM PUBLIC;

GRANT SELECT,INSERT ON fm_v14.m02r_report_artifacts,fm_v14.m02r_report_artifact_versions,
 fm_v14.m02r_parse_runs,fm_v14.m02r_parse_run_events,fm_v14.m02r_extracted_fields TO fm_v14_m02r;
GRANT SELECT ON fm_v14.m02r_report_artifacts,fm_v14.m02r_report_artifact_versions,
 fm_v14.m02r_parse_runs,fm_v14.m02r_parse_run_events,fm_v14.m02r_extracted_fields TO fm_v14_m02;

GRANT SELECT,INSERT ON fm_v14.m10_daily_records,fm_v14.m10_daily_record_versions,
 fm_v14.m10_daily_record_heads,fm_v14.m10_device_sync_batches TO fm_v14_m10;
GRANT UPDATE(current_version_ref,current_version_no,updated_at) ON fm_v14.m10_daily_record_heads TO fm_v14_m10;
GRANT SELECT ON fm_v14.m10_daily_records,fm_v14.m10_daily_record_versions,
 fm_v14.m10_daily_record_heads,fm_v14.m10_device_sync_batches TO fm_v14_m02,fm_v14_m04;

GRANT SELECT,INSERT ON fm_v14.m02_hfg_proposals TO fm_v14_m02;
GRANT SELECT,INSERT ON fm_v14.m02_fact_source_evidence TO fm_v14_m02,fm_v14_m02r,fm_v14_m10;
GRANT SELECT,INSERT ON fm_v14.m02_fact_snapshot_manifests,fm_v14.m02_fact_snapshot_members TO fm_v14_m02;
GRANT SELECT ON fm_v14.m02_fact_snapshot_manifests,fm_v14.m02_fact_snapshot_members TO fm_v14_m04;
GRANT SELECT,INSERT ON fm_v14.m02_hfg_reconciliation_receipts TO fm_v14_m02;
), source_evidence_ref text,
 PRIMARY KEY(tenant_id,snapshot_id,fact_version_ref),
 FOREIGN KEY(tenant_id,snapshot_id,subject_person_id) REFERENCES fm_v14.m02_fact_snapshot_manifests(tenant_id,snapshot_id,subject_person_id)
);
CREATE TABLE fm_v14.m02_hfg_reconciliation_receipts (
 tenant_id uuid NOT NULL, subject_person_id uuid NOT NULL, reconciliation_id uuid NOT NULL,
 operation_ref text NOT NULL, idempotency_key_hash text NOT NULL CHECK(idempotency_key_hash~'^[0-9a-f]{64}$'),
 request_hash text NOT NULL CHECK(request_hash~'^[0-9a-f]{64}$'),
 resolution_code text NOT NULL CHECK(resolution_code IN ('MATCHED_COMMITTED','MATCHED_NOT_COMMITTED','STILL_PROCESSING','HASH_MISMATCH','MANUAL_REVIEW','NOT_FOUND_WITHIN_RETENTION')),
 original_receipt_ref text, fact_version_ref text, event_ref text,
 checked_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 PRIMARY KEY(tenant_id,reconciliation_id),
 FOREIGN KEY(tenant_id,subject_person_id) REFERENCES fm_v14.m01_subjects(tenant_id,subject_person_id)
);

-- FORCE RLS on every candidate physical table.
DO $rls$
DECLARE t text;
BEGIN
 FOREACH t IN ARRAY ARRAY[
  'm02r_report_artifacts','m02r_report_artifact_versions','m02r_parse_runs','m02r_parse_run_events','m02r_extracted_fields',
  'm10_daily_records','m10_daily_record_versions','m10_daily_record_heads','m10_device_sync_batches',
  'm02_hfg_proposals','m02_fact_source_evidence','m02_fact_snapshot_manifests','m02_fact_snapshot_members','m02_hfg_reconciliation_receipts'
 ] LOOP
  EXECUTE format('ALTER TABLE fm_v14.%I ENABLE ROW LEVEL SECURITY',t);
  EXECUTE format('ALTER TABLE fm_v14.%I FORCE ROW LEVEL SECURITY',t);
 END LOOP;
END
$rls$;

DO $policies$
DECLARE t text;
BEGIN
 FOREACH t IN ARRAY ARRAY['m02r_report_artifacts','m02r_report_artifact_versions','m02r_parse_runs','m02r_parse_run_events','m02r_extracted_fields'] LOOP
  EXECUTE format('CREATE POLICY gdec04_m02r_read ON fm_v14.%I FOR SELECT TO fm_v14_m02r,fm_v14_m02 USING(fm_v14.has_scope(tenant_id,subject_person_id,''HEALTH_READ''))',t);
  EXECUTE format('CREATE POLICY gdec04_m02r_insert ON fm_v14.%I FOR INSERT TO fm_v14_m02r WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,''FACT_WRITE''))',t);
 END LOOP;
 FOREACH t IN ARRAY ARRAY['m10_daily_records','m10_daily_record_versions','m10_daily_record_heads','m10_device_sync_batches'] LOOP
  EXECUTE format('CREATE POLICY gdec04_m10_read ON fm_v14.%I FOR SELECT TO fm_v14_m10,fm_v14_m02,fm_v14_m04 USING(fm_v14.has_scope(tenant_id,subject_person_id,''HEALTH_READ''))',t);
 END LOOP;
 FOREACH t IN ARRAY ARRAY['m10_daily_records','m10_daily_record_versions','m10_device_sync_batches'] LOOP
  EXECUTE format('CREATE POLICY gdec04_m10_insert ON fm_v14.%I FOR INSERT TO fm_v14_m10 WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,''FACT_WRITE''))',t);
 END LOOP;
 CREATE POLICY gdec04_m10_head_insert ON fm_v14.m10_daily_record_heads FOR INSERT TO fm_v14_m10
  WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
 CREATE POLICY gdec04_m10_head_update ON fm_v14.m10_daily_record_heads FOR UPDATE TO fm_v14_m10
  USING(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'))
  WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
 CREATE POLICY gdec04_hfg_read ON fm_v14.m02_hfg_proposals FOR SELECT TO fm_v14_m02
  USING(fm_v14.has_scope(tenant_id,subject_person_id,'HEALTH_READ'));
 CREATE POLICY gdec04_hfg_insert ON fm_v14.m02_hfg_proposals FOR INSERT TO fm_v14_m02
  WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
 CREATE POLICY gdec04_evidence_read ON fm_v14.m02_fact_source_evidence FOR SELECT TO fm_v14_m02,fm_v14_m02r,fm_v14_m10
  USING(fm_v14.has_scope(tenant_id,subject_person_id,'HEALTH_READ'));
 CREATE POLICY gdec04_evidence_insert ON fm_v14.m02_fact_source_evidence FOR INSERT TO fm_v14_m02,fm_v14_m02r,fm_v14_m10
  WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
 CREATE POLICY gdec04_snapshot_read ON fm_v14.m02_fact_snapshot_manifests FOR SELECT TO fm_v14_m02,fm_v14_m04
  USING(fm_v14.has_scope(tenant_id,subject_person_id,'HEALTH_READ'));
 CREATE POLICY gdec04_snapshot_insert ON fm_v14.m02_fact_snapshot_manifests FOR INSERT TO fm_v14_m02
  WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
 CREATE POLICY gdec04_snapshot_member_read ON fm_v14.m02_fact_snapshot_members FOR SELECT TO fm_v14_m02,fm_v14_m04
  USING(tenant_id=fm_v14.ctx_tenant());
 CREATE POLICY gdec04_snapshot_member_insert ON fm_v14.m02_fact_snapshot_members FOR INSERT TO fm_v14_m02
  WITH CHECK(tenant_id=fm_v14.ctx_tenant());
 CREATE POLICY gdec04_recon_read ON fm_v14.m02_hfg_reconciliation_receipts FOR SELECT TO fm_v14_m02
  USING(fm_v14.has_scope(tenant_id,subject_person_id,'HEALTH_READ'));
 CREATE POLICY gdec04_recon_insert ON fm_v14.m02_hfg_reconciliation_receipts FOR INSERT TO fm_v14_m02
  WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
END
$policies$;

CREATE FUNCTION fm_v14.gdec04_reject_immutable_mutation() RETURNS trigger
LANGUAGE plpgsql SET search_path=pg_catalog,fm_v14 AS $$
BEGIN
 RAISE EXCEPTION USING ERRCODE='55000', MESSAGE='GDEC04_APPEND_ONLY_OBJECT';
END $$;
DO $triggers$
DECLARE t text;
BEGIN
 FOREACH t IN ARRAY ARRAY[
  'm02r_report_artifacts','m02r_report_artifact_versions','m02r_parse_runs','m02r_parse_run_events','m02r_extracted_fields',
  'm10_daily_records','m10_daily_record_versions','m10_device_sync_batches','m02_hfg_proposals',
  'm02_fact_source_evidence','m02_fact_snapshot_manifests','m02_fact_snapshot_members','m02_hfg_reconciliation_receipts'
 ] LOOP
  EXECUTE format('CREATE TRIGGER gdec04_append_only BEFORE UPDATE OR DELETE ON fm_v14.%I FOR EACH ROW EXECUTE FUNCTION fm_v14.gdec04_reject_immutable_mutation()',t);
 END LOOP;
END
$triggers$;

REVOKE ALL ON TABLE
 fm_v14.m02r_report_artifacts,fm_v14.m02r_report_artifact_versions,fm_v14.m02r_parse_runs,
 fm_v14.m02r_parse_run_events,fm_v14.m02r_extracted_fields,
 fm_v14.m10_daily_records,fm_v14.m10_daily_record_versions,fm_v14.m10_daily_record_heads,fm_v14.m10_device_sync_batches,
 fm_v14.m02_hfg_proposals,fm_v14.m02_fact_source_evidence,fm_v14.m02_fact_snapshot_manifests,
 fm_v14.m02_fact_snapshot_members,fm_v14.m02_hfg_reconciliation_receipts FROM PUBLIC;

GRANT SELECT,INSERT ON fm_v14.m02r_report_artifacts,fm_v14.m02r_report_artifact_versions,
 fm_v14.m02r_parse_runs,fm_v14.m02r_parse_run_events,fm_v14.m02r_extracted_fields TO fm_v14_m02r;
GRANT SELECT ON fm_v14.m02r_report_artifacts,fm_v14.m02r_report_artifact_versions,
 fm_v14.m02r_parse_runs,fm_v14.m02r_parse_run_events,fm_v14.m02r_extracted_fields TO fm_v14_m02;

GRANT SELECT,INSERT ON fm_v14.m10_daily_records,fm_v14.m10_daily_record_versions,
 fm_v14.m10_daily_record_heads,fm_v14.m10_device_sync_batches TO fm_v14_m10;
GRANT UPDATE(current_version_ref,current_version_no,updated_at) ON fm_v14.m10_daily_record_heads TO fm_v14_m10;
GRANT SELECT ON fm_v14.m10_daily_records,fm_v14.m10_daily_record_versions,
 fm_v14.m10_daily_record_heads,fm_v14.m10_device_sync_batches TO fm_v14_m02,fm_v14_m04;

GRANT SELECT,INSERT ON fm_v14.m02_hfg_proposals TO fm_v14_m02;
GRANT SELECT,INSERT ON fm_v14.m02_fact_source_evidence TO fm_v14_m02,fm_v14_m02r,fm_v14_m10;
GRANT SELECT,INSERT ON fm_v14.m02_fact_snapshot_manifests,fm_v14.m02_fact_snapshot_members TO fm_v14_m02;
GRANT SELECT ON fm_v14.m02_fact_snapshot_manifests,fm_v14.m02_fact_snapshot_members TO fm_v14_m04;
GRANT SELECT,INSERT ON fm_v14.m02_hfg_reconciliation_receipts TO fm_v14_m02;
),
 request_hash text NOT NULL CHECK(request_hash~'^[0-9a-f]{64}$'),
 resolution_code text NOT NULL CHECK(resolution_code IN ('MATCHED_COMMITTED','MATCHED_NOT_COMMITTED','STILL_PROCESSING','HASH_MISMATCH','MANUAL_REVIEW','NOT_FOUND_WITHIN_RETENTION')),
 original_receipt_ref text, fact_version_ref text, event_ref text,
 checked_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 PRIMARY KEY(tenant_id,reconciliation_id),
 FOREIGN KEY(tenant_id,subject_person_id) REFERENCES fm_v14.m01_subjects(tenant_id,subject_person_id)
);

-- FORCE RLS on every candidate physical table.
DO $rls$
DECLARE t text;
BEGIN
 FOREACH t IN ARRAY ARRAY[
  'm02r_report_artifacts','m02r_report_artifact_versions','m02r_parse_runs','m02r_parse_run_events','m02r_extracted_fields',
  'm10_daily_records','m10_daily_record_versions','m10_daily_record_heads','m10_device_sync_batches',
  'm02_hfg_proposals','m02_fact_source_evidence','m02_fact_snapshot_manifests','m02_fact_snapshot_members','m02_hfg_reconciliation_receipts'
 ] LOOP
  EXECUTE format('ALTER TABLE fm_v14.%I ENABLE ROW LEVEL SECURITY',t);
  EXECUTE format('ALTER TABLE fm_v14.%I FORCE ROW LEVEL SECURITY',t);
 END LOOP;
END
$rls$;

DO $policies$
DECLARE t text;
BEGIN
 FOREACH t IN ARRAY ARRAY['m02r_report_artifacts','m02r_report_artifact_versions','m02r_parse_runs','m02r_parse_run_events','m02r_extracted_fields'] LOOP
  EXECUTE format('CREATE POLICY gdec04_m02r_read ON fm_v14.%I FOR SELECT TO fm_v14_m02r,fm_v14_m02 USING(fm_v14.has_scope(tenant_id,subject_person_id,''HEALTH_READ''))',t);
  EXECUTE format('CREATE POLICY gdec04_m02r_insert ON fm_v14.%I FOR INSERT TO fm_v14_m02r WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,''FACT_WRITE''))',t);
 END LOOP;
 FOREACH t IN ARRAY ARRAY['m10_daily_records','m10_daily_record_versions','m10_daily_record_heads','m10_device_sync_batches'] LOOP
  EXECUTE format('CREATE POLICY gdec04_m10_read ON fm_v14.%I FOR SELECT TO fm_v14_m10,fm_v14_m02,fm_v14_m04 USING(fm_v14.has_scope(tenant_id,subject_person_id,''HEALTH_READ''))',t);
 END LOOP;
 FOREACH t IN ARRAY ARRAY['m10_daily_records','m10_daily_record_versions','m10_device_sync_batches'] LOOP
  EXECUTE format('CREATE POLICY gdec04_m10_insert ON fm_v14.%I FOR INSERT TO fm_v14_m10 WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,''FACT_WRITE''))',t);
 END LOOP;
 CREATE POLICY gdec04_m10_head_insert ON fm_v14.m10_daily_record_heads FOR INSERT TO fm_v14_m10
  WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
 CREATE POLICY gdec04_m10_head_update ON fm_v14.m10_daily_record_heads FOR UPDATE TO fm_v14_m10
  USING(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'))
  WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
 CREATE POLICY gdec04_hfg_read ON fm_v14.m02_hfg_proposals FOR SELECT TO fm_v14_m02
  USING(fm_v14.has_scope(tenant_id,subject_person_id,'HEALTH_READ'));
 CREATE POLICY gdec04_hfg_insert ON fm_v14.m02_hfg_proposals FOR INSERT TO fm_v14_m02
  WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
 CREATE POLICY gdec04_evidence_read ON fm_v14.m02_fact_source_evidence FOR SELECT TO fm_v14_m02,fm_v14_m02r,fm_v14_m10
  USING(fm_v14.has_scope(tenant_id,subject_person_id,'HEALTH_READ'));
 CREATE POLICY gdec04_evidence_insert ON fm_v14.m02_fact_source_evidence FOR INSERT TO fm_v14_m02,fm_v14_m02r,fm_v14_m10
  WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
 CREATE POLICY gdec04_snapshot_read ON fm_v14.m02_fact_snapshot_manifests FOR SELECT TO fm_v14_m02,fm_v14_m04
  USING(fm_v14.has_scope(tenant_id,subject_person_id,'HEALTH_READ'));
 CREATE POLICY gdec04_snapshot_insert ON fm_v14.m02_fact_snapshot_manifests FOR INSERT TO fm_v14_m02
  WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
 CREATE POLICY gdec04_snapshot_member_read ON fm_v14.m02_fact_snapshot_members FOR SELECT TO fm_v14_m02,fm_v14_m04
  USING(fm_v14.has_scope(tenant_id,subject_person_id,'HEALTH_READ'));
 CREATE POLICY gdec04_snapshot_member_insert ON fm_v14.m02_fact_snapshot_members FOR INSERT TO fm_v14_m02
  WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
 CREATE POLICY gdec04_recon_read ON fm_v14.m02_hfg_reconciliation_receipts FOR SELECT TO fm_v14_m02
  USING(fm_v14.has_scope(tenant_id,subject_person_id,'HEALTH_READ'));
 CREATE POLICY gdec04_recon_insert ON fm_v14.m02_hfg_reconciliation_receipts FOR INSERT TO fm_v14_m02
  WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
END
$policies$;

CREATE FUNCTION fm_v14.gdec04_reject_immutable_mutation() RETURNS trigger
LANGUAGE plpgsql SET search_path=pg_catalog,fm_v14 AS $$
BEGIN
 RAISE EXCEPTION USING ERRCODE='55000', MESSAGE='GDEC04_APPEND_ONLY_OBJECT';
END $$;
DO $triggers$
DECLARE t text;
BEGIN
 FOREACH t IN ARRAY ARRAY[
  'm02r_report_artifacts','m02r_report_artifact_versions','m02r_parse_runs','m02r_parse_run_events','m02r_extracted_fields',
  'm10_daily_records','m10_daily_record_versions','m10_device_sync_batches','m02_hfg_proposals',
  'm02_fact_source_evidence','m02_fact_snapshot_manifests','m02_fact_snapshot_members','m02_hfg_reconciliation_receipts'
 ] LOOP
  EXECUTE format('CREATE TRIGGER gdec04_append_only BEFORE UPDATE OR DELETE ON fm_v14.%I FOR EACH ROW EXECUTE FUNCTION fm_v14.gdec04_reject_immutable_mutation()',t);
 END LOOP;
END
$triggers$;
REVOKE ALL ON FUNCTION fm_v14.gdec04_reject_immutable_mutation() FROM PUBLIC;

REVOKE ALL ON TABLE
 fm_v14.m02r_report_artifacts,fm_v14.m02r_report_artifact_versions,fm_v14.m02r_parse_runs,
 fm_v14.m02r_parse_run_events,fm_v14.m02r_extracted_fields,
 fm_v14.m10_daily_records,fm_v14.m10_daily_record_versions,fm_v14.m10_daily_record_heads,fm_v14.m10_device_sync_batches,
 fm_v14.m02_hfg_proposals,fm_v14.m02_fact_source_evidence,fm_v14.m02_fact_snapshot_manifests,
 fm_v14.m02_fact_snapshot_members,fm_v14.m02_hfg_reconciliation_receipts FROM PUBLIC;

GRANT SELECT,INSERT ON fm_v14.m02r_report_artifacts,fm_v14.m02r_report_artifact_versions,
 fm_v14.m02r_parse_runs,fm_v14.m02r_parse_run_events,fm_v14.m02r_extracted_fields TO fm_v14_m02r;
GRANT SELECT ON fm_v14.m02r_report_artifacts,fm_v14.m02r_report_artifact_versions,
 fm_v14.m02r_parse_runs,fm_v14.m02r_parse_run_events,fm_v14.m02r_extracted_fields TO fm_v14_m02;

GRANT SELECT,INSERT ON fm_v14.m10_daily_records,fm_v14.m10_daily_record_versions,
 fm_v14.m10_daily_record_heads,fm_v14.m10_device_sync_batches TO fm_v14_m10;
GRANT UPDATE(current_version_ref,current_version_no,updated_at) ON fm_v14.m10_daily_record_heads TO fm_v14_m10;
GRANT SELECT ON fm_v14.m10_daily_records,fm_v14.m10_daily_record_versions,
 fm_v14.m10_daily_record_heads,fm_v14.m10_device_sync_batches TO fm_v14_m02,fm_v14_m04;

GRANT SELECT,INSERT ON fm_v14.m02_hfg_proposals TO fm_v14_m02;
GRANT SELECT,INSERT ON fm_v14.m02_fact_source_evidence TO fm_v14_m02,fm_v14_m02r,fm_v14_m10;
GRANT SELECT,INSERT ON fm_v14.m02_fact_snapshot_manifests,fm_v14.m02_fact_snapshot_members TO fm_v14_m02;
GRANT SELECT ON fm_v14.m02_fact_snapshot_manifests,fm_v14.m02_fact_snapshot_members TO fm_v14_m04;
GRANT SELECT,INSERT ON fm_v14.m02_hfg_reconciliation_receipts TO fm_v14_m02;
), source_evidence_ref text,
 PRIMARY KEY(tenant_id,snapshot_id,fact_version_ref),
 FOREIGN KEY(tenant_id,snapshot_id,subject_person_id) REFERENCES fm_v14.m02_fact_snapshot_manifests(tenant_id,snapshot_id,subject_person_id)
);
CREATE TABLE fm_v14.m02_hfg_reconciliation_receipts (
 tenant_id uuid NOT NULL, subject_person_id uuid NOT NULL, reconciliation_id uuid NOT NULL,
 operation_ref text NOT NULL, idempotency_key_hash text NOT NULL CHECK(idempotency_key_hash ~ '^[0-9a-f]{64}),
 request_hash text NOT NULL CHECK(request_hash~'^[0-9a-f]{64}$'),
 resolution_code text NOT NULL CHECK(resolution_code IN ('MATCHED_COMMITTED','MATCHED_NOT_COMMITTED','STILL_PROCESSING','HASH_MISMATCH','MANUAL_REVIEW','NOT_FOUND_WITHIN_RETENTION')),
 original_receipt_ref text, fact_version_ref text, event_ref text,
 checked_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 PRIMARY KEY(tenant_id,reconciliation_id),
 FOREIGN KEY(tenant_id,subject_person_id) REFERENCES fm_v14.m01_subjects(tenant_id,subject_person_id)
);

-- FORCE RLS on every candidate physical table.
DO $rls$
DECLARE t text;
BEGIN
 FOREACH t IN ARRAY ARRAY[
  'm02r_report_artifacts','m02r_report_artifact_versions','m02r_parse_runs','m02r_parse_run_events','m02r_extracted_fields',
  'm10_daily_records','m10_daily_record_versions','m10_daily_record_heads','m10_device_sync_batches',
  'm02_hfg_proposals','m02_fact_source_evidence','m02_fact_snapshot_manifests','m02_fact_snapshot_members','m02_hfg_reconciliation_receipts'
 ] LOOP
  EXECUTE format('ALTER TABLE fm_v14.%I ENABLE ROW LEVEL SECURITY',t);
  EXECUTE format('ALTER TABLE fm_v14.%I FORCE ROW LEVEL SECURITY',t);
 END LOOP;
END
$rls$;

DO $policies$
DECLARE t text;
BEGIN
 FOREACH t IN ARRAY ARRAY['m02r_report_artifacts','m02r_report_artifact_versions','m02r_parse_runs','m02r_parse_run_events','m02r_extracted_fields'] LOOP
  EXECUTE format('CREATE POLICY gdec04_m02r_read ON fm_v14.%I FOR SELECT TO fm_v14_m02r,fm_v14_m02 USING(fm_v14.has_scope(tenant_id,subject_person_id,''HEALTH_READ''))',t);
  EXECUTE format('CREATE POLICY gdec04_m02r_insert ON fm_v14.%I FOR INSERT TO fm_v14_m02r WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,''FACT_WRITE''))',t);
 END LOOP;
 FOREACH t IN ARRAY ARRAY['m10_daily_records','m10_daily_record_versions','m10_daily_record_heads','m10_device_sync_batches'] LOOP
  EXECUTE format('CREATE POLICY gdec04_m10_read ON fm_v14.%I FOR SELECT TO fm_v14_m10,fm_v14_m02,fm_v14_m04 USING(fm_v14.has_scope(tenant_id,subject_person_id,''HEALTH_READ''))',t);
 END LOOP;
 FOREACH t IN ARRAY ARRAY['m10_daily_records','m10_daily_record_versions','m10_device_sync_batches'] LOOP
  EXECUTE format('CREATE POLICY gdec04_m10_insert ON fm_v14.%I FOR INSERT TO fm_v14_m10 WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,''FACT_WRITE''))',t);
 END LOOP;
 CREATE POLICY gdec04_m10_head_insert ON fm_v14.m10_daily_record_heads FOR INSERT TO fm_v14_m10
  WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
 CREATE POLICY gdec04_m10_head_update ON fm_v14.m10_daily_record_heads FOR UPDATE TO fm_v14_m10
  USING(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'))
  WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
 CREATE POLICY gdec04_hfg_read ON fm_v14.m02_hfg_proposals FOR SELECT TO fm_v14_m02
  USING(fm_v14.has_scope(tenant_id,subject_person_id,'HEALTH_READ'));
 CREATE POLICY gdec04_hfg_insert ON fm_v14.m02_hfg_proposals FOR INSERT TO fm_v14_m02
  WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
 CREATE POLICY gdec04_evidence_read ON fm_v14.m02_fact_source_evidence FOR SELECT TO fm_v14_m02,fm_v14_m02r,fm_v14_m10
  USING(fm_v14.has_scope(tenant_id,subject_person_id,'HEALTH_READ'));
 CREATE POLICY gdec04_evidence_insert ON fm_v14.m02_fact_source_evidence FOR INSERT TO fm_v14_m02,fm_v14_m02r,fm_v14_m10
  WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
 CREATE POLICY gdec04_snapshot_read ON fm_v14.m02_fact_snapshot_manifests FOR SELECT TO fm_v14_m02,fm_v14_m04
  USING(fm_v14.has_scope(tenant_id,subject_person_id,'HEALTH_READ'));
 CREATE POLICY gdec04_snapshot_insert ON fm_v14.m02_fact_snapshot_manifests FOR INSERT TO fm_v14_m02
  WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
 CREATE POLICY gdec04_snapshot_member_read ON fm_v14.m02_fact_snapshot_members FOR SELECT TO fm_v14_m02,fm_v14_m04
  USING(tenant_id=fm_v14.ctx_tenant());
 CREATE POLICY gdec04_snapshot_member_insert ON fm_v14.m02_fact_snapshot_members FOR INSERT TO fm_v14_m02
  WITH CHECK(tenant_id=fm_v14.ctx_tenant());
 CREATE POLICY gdec04_recon_read ON fm_v14.m02_hfg_reconciliation_receipts FOR SELECT TO fm_v14_m02
  USING(fm_v14.has_scope(tenant_id,subject_person_id,'HEALTH_READ'));
 CREATE POLICY gdec04_recon_insert ON fm_v14.m02_hfg_reconciliation_receipts FOR INSERT TO fm_v14_m02
  WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
END
$policies$;

CREATE FUNCTION fm_v14.gdec04_reject_immutable_mutation() RETURNS trigger
LANGUAGE plpgsql SET search_path=pg_catalog,fm_v14 AS $$
BEGIN
 RAISE EXCEPTION USING ERRCODE='55000', MESSAGE='GDEC04_APPEND_ONLY_OBJECT';
END $$;
DO $triggers$
DECLARE t text;
BEGIN
 FOREACH t IN ARRAY ARRAY[
  'm02r_report_artifacts','m02r_report_artifact_versions','m02r_parse_runs','m02r_parse_run_events','m02r_extracted_fields',
  'm10_daily_records','m10_daily_record_versions','m10_device_sync_batches','m02_hfg_proposals',
  'm02_fact_source_evidence','m02_fact_snapshot_manifests','m02_fact_snapshot_members','m02_hfg_reconciliation_receipts'
 ] LOOP
  EXECUTE format('CREATE TRIGGER gdec04_append_only BEFORE UPDATE OR DELETE ON fm_v14.%I FOR EACH ROW EXECUTE FUNCTION fm_v14.gdec04_reject_immutable_mutation()',t);
 END LOOP;
END
$triggers$;

REVOKE ALL ON TABLE
 fm_v14.m02r_report_artifacts,fm_v14.m02r_report_artifact_versions,fm_v14.m02r_parse_runs,
 fm_v14.m02r_parse_run_events,fm_v14.m02r_extracted_fields,
 fm_v14.m10_daily_records,fm_v14.m10_daily_record_versions,fm_v14.m10_daily_record_heads,fm_v14.m10_device_sync_batches,
 fm_v14.m02_hfg_proposals,fm_v14.m02_fact_source_evidence,fm_v14.m02_fact_snapshot_manifests,
 fm_v14.m02_fact_snapshot_members,fm_v14.m02_hfg_reconciliation_receipts FROM PUBLIC;

GRANT SELECT,INSERT ON fm_v14.m02r_report_artifacts,fm_v14.m02r_report_artifact_versions,
 fm_v14.m02r_parse_runs,fm_v14.m02r_parse_run_events,fm_v14.m02r_extracted_fields TO fm_v14_m02r;
GRANT SELECT ON fm_v14.m02r_report_artifacts,fm_v14.m02r_report_artifact_versions,
 fm_v14.m02r_parse_runs,fm_v14.m02r_parse_run_events,fm_v14.m02r_extracted_fields TO fm_v14_m02;

GRANT SELECT,INSERT ON fm_v14.m10_daily_records,fm_v14.m10_daily_record_versions,
 fm_v14.m10_daily_record_heads,fm_v14.m10_device_sync_batches TO fm_v14_m10;
GRANT UPDATE(current_version_ref,current_version_no,updated_at) ON fm_v14.m10_daily_record_heads TO fm_v14_m10;
GRANT SELECT ON fm_v14.m10_daily_records,fm_v14.m10_daily_record_versions,
 fm_v14.m10_daily_record_heads,fm_v14.m10_device_sync_batches TO fm_v14_m02,fm_v14_m04;

GRANT SELECT,INSERT ON fm_v14.m02_hfg_proposals TO fm_v14_m02;
GRANT SELECT,INSERT ON fm_v14.m02_fact_source_evidence TO fm_v14_m02,fm_v14_m02r,fm_v14_m10;
GRANT SELECT,INSERT ON fm_v14.m02_fact_snapshot_manifests,fm_v14.m02_fact_snapshot_members TO fm_v14_m02;
GRANT SELECT ON fm_v14.m02_fact_snapshot_manifests,fm_v14.m02_fact_snapshot_members TO fm_v14_m04;
GRANT SELECT,INSERT ON fm_v14.m02_hfg_reconciliation_receipts TO fm_v14_m02;
),
 request_hash text NOT NULL CHECK(request_hash~'^[0-9a-f]{64}$'),
 resolution_code text NOT NULL CHECK(resolution_code IN ('MATCHED_COMMITTED','MATCHED_NOT_COMMITTED','STILL_PROCESSING','HASH_MISMATCH','MANUAL_REVIEW','NOT_FOUND_WITHIN_RETENTION')),
 original_receipt_ref text, fact_version_ref text, event_ref text,
 checked_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 PRIMARY KEY(tenant_id,reconciliation_id),
 FOREIGN KEY(tenant_id,subject_person_id) REFERENCES fm_v14.m01_subjects(tenant_id,subject_person_id)
);

-- FORCE RLS on every candidate physical table.
DO $rls$
DECLARE t text;
BEGIN
 FOREACH t IN ARRAY ARRAY[
  'm02r_report_artifacts','m02r_report_artifact_versions','m02r_parse_runs','m02r_parse_run_events','m02r_extracted_fields',
  'm10_daily_records','m10_daily_record_versions','m10_daily_record_heads','m10_device_sync_batches',
  'm02_hfg_proposals','m02_fact_source_evidence','m02_fact_snapshot_manifests','m02_fact_snapshot_members','m02_hfg_reconciliation_receipts'
 ] LOOP
  EXECUTE format('ALTER TABLE fm_v14.%I ENABLE ROW LEVEL SECURITY',t);
  EXECUTE format('ALTER TABLE fm_v14.%I FORCE ROW LEVEL SECURITY',t);
 END LOOP;
END
$rls$;

DO $policies$
DECLARE t text;
BEGIN
 FOREACH t IN ARRAY ARRAY['m02r_report_artifacts','m02r_report_artifact_versions','m02r_parse_runs','m02r_parse_run_events','m02r_extracted_fields'] LOOP
  EXECUTE format('CREATE POLICY gdec04_m02r_read ON fm_v14.%I FOR SELECT TO fm_v14_m02r,fm_v14_m02 USING(fm_v14.has_scope(tenant_id,subject_person_id,''HEALTH_READ''))',t);
  EXECUTE format('CREATE POLICY gdec04_m02r_insert ON fm_v14.%I FOR INSERT TO fm_v14_m02r WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,''FACT_WRITE''))',t);
 END LOOP;
 FOREACH t IN ARRAY ARRAY['m10_daily_records','m10_daily_record_versions','m10_daily_record_heads','m10_device_sync_batches'] LOOP
  EXECUTE format('CREATE POLICY gdec04_m10_read ON fm_v14.%I FOR SELECT TO fm_v14_m10,fm_v14_m02,fm_v14_m04 USING(fm_v14.has_scope(tenant_id,subject_person_id,''HEALTH_READ''))',t);
 END LOOP;
 FOREACH t IN ARRAY ARRAY['m10_daily_records','m10_daily_record_versions','m10_device_sync_batches'] LOOP
  EXECUTE format('CREATE POLICY gdec04_m10_insert ON fm_v14.%I FOR INSERT TO fm_v14_m10 WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,''FACT_WRITE''))',t);
 END LOOP;
 CREATE POLICY gdec04_m10_head_insert ON fm_v14.m10_daily_record_heads FOR INSERT TO fm_v14_m10
  WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
 CREATE POLICY gdec04_m10_head_update ON fm_v14.m10_daily_record_heads FOR UPDATE TO fm_v14_m10
  USING(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'))
  WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
 CREATE POLICY gdec04_hfg_read ON fm_v14.m02_hfg_proposals FOR SELECT TO fm_v14_m02
  USING(fm_v14.has_scope(tenant_id,subject_person_id,'HEALTH_READ'));
 CREATE POLICY gdec04_hfg_insert ON fm_v14.m02_hfg_proposals FOR INSERT TO fm_v14_m02
  WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
 CREATE POLICY gdec04_evidence_read ON fm_v14.m02_fact_source_evidence FOR SELECT TO fm_v14_m02,fm_v14_m02r,fm_v14_m10
  USING(fm_v14.has_scope(tenant_id,subject_person_id,'HEALTH_READ'));
 CREATE POLICY gdec04_evidence_insert ON fm_v14.m02_fact_source_evidence FOR INSERT TO fm_v14_m02,fm_v14_m02r,fm_v14_m10
  WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
 CREATE POLICY gdec04_snapshot_read ON fm_v14.m02_fact_snapshot_manifests FOR SELECT TO fm_v14_m02,fm_v14_m04
  USING(fm_v14.has_scope(tenant_id,subject_person_id,'HEALTH_READ'));
 CREATE POLICY gdec04_snapshot_insert ON fm_v14.m02_fact_snapshot_manifests FOR INSERT TO fm_v14_m02
  WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
 CREATE POLICY gdec04_snapshot_member_read ON fm_v14.m02_fact_snapshot_members FOR SELECT TO fm_v14_m02,fm_v14_m04
  USING(tenant_id=fm_v14.ctx_tenant());
 CREATE POLICY gdec04_snapshot_member_insert ON fm_v14.m02_fact_snapshot_members FOR INSERT TO fm_v14_m02
  WITH CHECK(tenant_id=fm_v14.ctx_tenant());
 CREATE POLICY gdec04_recon_read ON fm_v14.m02_hfg_reconciliation_receipts FOR SELECT TO fm_v14_m02
  USING(fm_v14.has_scope(tenant_id,subject_person_id,'HEALTH_READ'));
 CREATE POLICY gdec04_recon_insert ON fm_v14.m02_hfg_reconciliation_receipts FOR INSERT TO fm_v14_m02
  WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
END
$policies$;

CREATE FUNCTION fm_v14.gdec04_reject_immutable_mutation() RETURNS trigger
LANGUAGE plpgsql SET search_path=pg_catalog,fm_v14 AS $$
BEGIN
 RAISE EXCEPTION USING ERRCODE='55000', MESSAGE='GDEC04_APPEND_ONLY_OBJECT';
END $$;
DO $triggers$
DECLARE t text;
BEGIN
 FOREACH t IN ARRAY ARRAY[
  'm02r_report_artifacts','m02r_report_artifact_versions','m02r_parse_runs','m02r_parse_run_events','m02r_extracted_fields',
  'm10_daily_records','m10_daily_record_versions','m10_device_sync_batches','m02_hfg_proposals',
  'm02_fact_source_evidence','m02_fact_snapshot_manifests','m02_fact_snapshot_members','m02_hfg_reconciliation_receipts'
 ] LOOP
  EXECUTE format('CREATE TRIGGER gdec04_append_only BEFORE UPDATE OR DELETE ON fm_v14.%I FOR EACH ROW EXECUTE FUNCTION fm_v14.gdec04_reject_immutable_mutation()',t);
 END LOOP;
END
$triggers$;

REVOKE ALL ON TABLE
 fm_v14.m02r_report_artifacts,fm_v14.m02r_report_artifact_versions,fm_v14.m02r_parse_runs,
 fm_v14.m02r_parse_run_events,fm_v14.m02r_extracted_fields,
 fm_v14.m10_daily_records,fm_v14.m10_daily_record_versions,fm_v14.m10_daily_record_heads,fm_v14.m10_device_sync_batches,
 fm_v14.m02_hfg_proposals,fm_v14.m02_fact_source_evidence,fm_v14.m02_fact_snapshot_manifests,
 fm_v14.m02_fact_snapshot_members,fm_v14.m02_hfg_reconciliation_receipts FROM PUBLIC;

GRANT SELECT,INSERT ON fm_v14.m02r_report_artifacts,fm_v14.m02r_report_artifact_versions,
 fm_v14.m02r_parse_runs,fm_v14.m02r_parse_run_events,fm_v14.m02r_extracted_fields TO fm_v14_m02r;
GRANT SELECT ON fm_v14.m02r_report_artifacts,fm_v14.m02r_report_artifact_versions,
 fm_v14.m02r_parse_runs,fm_v14.m02r_parse_run_events,fm_v14.m02r_extracted_fields TO fm_v14_m02;

GRANT SELECT,INSERT ON fm_v14.m10_daily_records,fm_v14.m10_daily_record_versions,
 fm_v14.m10_daily_record_heads,fm_v14.m10_device_sync_batches TO fm_v14_m10;
GRANT UPDATE(current_version_ref,current_version_no,updated_at) ON fm_v14.m10_daily_record_heads TO fm_v14_m10;
GRANT SELECT ON fm_v14.m10_daily_records,fm_v14.m10_daily_record_versions,
 fm_v14.m10_daily_record_heads,fm_v14.m10_device_sync_batches TO fm_v14_m02,fm_v14_m04;

GRANT SELECT,INSERT ON fm_v14.m02_hfg_proposals TO fm_v14_m02;
GRANT SELECT,INSERT ON fm_v14.m02_fact_source_evidence TO fm_v14_m02,fm_v14_m02r,fm_v14_m10;
GRANT SELECT,INSERT ON fm_v14.m02_fact_snapshot_manifests,fm_v14.m02_fact_snapshot_members TO fm_v14_m02;
GRANT SELECT ON fm_v14.m02_fact_snapshot_manifests,fm_v14.m02_fact_snapshot_members TO fm_v14_m04;
GRANT SELECT,INSERT ON fm_v14.m02_hfg_reconciliation_receipts TO fm_v14_m02;
),
 resolution_code text NOT NULL CHECK(resolution_code IN ('MATCHED_COMMITTED','MATCHED_NOT_COMMITTED','STILL_PROCESSING','HASH_MISMATCH','MANUAL_REVIEW','NOT_FOUND_WITHIN_RETENTION')),
 original_receipt_ref text, fact_version_ref text, event_ref text,
 checked_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 PRIMARY KEY(tenant_id,reconciliation_id),
 FOREIGN KEY(tenant_id,subject_person_id) REFERENCES fm_v14.m01_subjects(tenant_id,subject_person_id)
);

-- FORCE RLS on every candidate physical table.
DO $rls$
DECLARE t text;
BEGIN
 FOREACH t IN ARRAY ARRAY[
  'm02r_report_artifacts','m02r_report_artifact_versions','m02r_parse_runs','m02r_parse_run_events','m02r_extracted_fields',
  'm10_daily_records','m10_daily_record_versions','m10_daily_record_heads','m10_device_sync_batches',
  'm02_hfg_proposals','m02_fact_source_evidence','m02_fact_snapshot_manifests','m02_fact_snapshot_members','m02_hfg_reconciliation_receipts'
 ] LOOP
  EXECUTE format('ALTER TABLE fm_v14.%I ENABLE ROW LEVEL SECURITY',t);
  EXECUTE format('ALTER TABLE fm_v14.%I FORCE ROW LEVEL SECURITY',t);
 END LOOP;
END
$rls$;

DO $policies$
DECLARE t text;
BEGIN
 FOREACH t IN ARRAY ARRAY['m02r_report_artifacts','m02r_report_artifact_versions','m02r_parse_runs','m02r_parse_run_events','m02r_extracted_fields'] LOOP
  EXECUTE format('CREATE POLICY gdec04_m02r_read ON fm_v14.%I FOR SELECT TO fm_v14_m02r,fm_v14_m02 USING(fm_v14.has_scope(tenant_id,subject_person_id,''HEALTH_READ''))',t);
  EXECUTE format('CREATE POLICY gdec04_m02r_insert ON fm_v14.%I FOR INSERT TO fm_v14_m02r WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,''FACT_WRITE''))',t);
 END LOOP;
 FOREACH t IN ARRAY ARRAY['m10_daily_records','m10_daily_record_versions','m10_daily_record_heads','m10_device_sync_batches'] LOOP
  EXECUTE format('CREATE POLICY gdec04_m10_read ON fm_v14.%I FOR SELECT TO fm_v14_m10,fm_v14_m02,fm_v14_m04 USING(fm_v14.has_scope(tenant_id,subject_person_id,''HEALTH_READ''))',t);
 END LOOP;
 FOREACH t IN ARRAY ARRAY['m10_daily_records','m10_daily_record_versions','m10_device_sync_batches'] LOOP
  EXECUTE format('CREATE POLICY gdec04_m10_insert ON fm_v14.%I FOR INSERT TO fm_v14_m10 WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,''FACT_WRITE''))',t);
 END LOOP;
 CREATE POLICY gdec04_m10_head_insert ON fm_v14.m10_daily_record_heads FOR INSERT TO fm_v14_m10
  WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
 CREATE POLICY gdec04_m10_head_update ON fm_v14.m10_daily_record_heads FOR UPDATE TO fm_v14_m10
  USING(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'))
  WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
 CREATE POLICY gdec04_hfg_read ON fm_v14.m02_hfg_proposals FOR SELECT TO fm_v14_m02
  USING(fm_v14.has_scope(tenant_id,subject_person_id,'HEALTH_READ'));
 CREATE POLICY gdec04_hfg_insert ON fm_v14.m02_hfg_proposals FOR INSERT TO fm_v14_m02
  WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
 CREATE POLICY gdec04_evidence_read ON fm_v14.m02_fact_source_evidence FOR SELECT TO fm_v14_m02,fm_v14_m02r,fm_v14_m10
  USING(fm_v14.has_scope(tenant_id,subject_person_id,'HEALTH_READ'));
 CREATE POLICY gdec04_evidence_insert ON fm_v14.m02_fact_source_evidence FOR INSERT TO fm_v14_m02,fm_v14_m02r,fm_v14_m10
  WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
 CREATE POLICY gdec04_snapshot_read ON fm_v14.m02_fact_snapshot_manifests FOR SELECT TO fm_v14_m02,fm_v14_m04
  USING(fm_v14.has_scope(tenant_id,subject_person_id,'HEALTH_READ'));
 CREATE POLICY gdec04_snapshot_insert ON fm_v14.m02_fact_snapshot_manifests FOR INSERT TO fm_v14_m02
  WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
 CREATE POLICY gdec04_snapshot_member_read ON fm_v14.m02_fact_snapshot_members FOR SELECT TO fm_v14_m02,fm_v14_m04
  USING(fm_v14.has_scope(tenant_id,subject_person_id,'HEALTH_READ'));
 CREATE POLICY gdec04_snapshot_member_insert ON fm_v14.m02_fact_snapshot_members FOR INSERT TO fm_v14_m02
  WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
 CREATE POLICY gdec04_recon_read ON fm_v14.m02_hfg_reconciliation_receipts FOR SELECT TO fm_v14_m02
  USING(fm_v14.has_scope(tenant_id,subject_person_id,'HEALTH_READ'));
 CREATE POLICY gdec04_recon_insert ON fm_v14.m02_hfg_reconciliation_receipts FOR INSERT TO fm_v14_m02
  WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
END
$policies$;

CREATE FUNCTION fm_v14.gdec04_reject_immutable_mutation() RETURNS trigger
LANGUAGE plpgsql SET search_path=pg_catalog,fm_v14 AS $$
BEGIN
 RAISE EXCEPTION USING ERRCODE='55000', MESSAGE='GDEC04_APPEND_ONLY_OBJECT';
END $$;
DO $triggers$
DECLARE t text;
BEGIN
 FOREACH t IN ARRAY ARRAY[
  'm02r_report_artifacts','m02r_report_artifact_versions','m02r_parse_runs','m02r_parse_run_events','m02r_extracted_fields',
  'm10_daily_records','m10_daily_record_versions','m10_device_sync_batches','m02_hfg_proposals',
  'm02_fact_source_evidence','m02_fact_snapshot_manifests','m02_fact_snapshot_members','m02_hfg_reconciliation_receipts'
 ] LOOP
  EXECUTE format('CREATE TRIGGER gdec04_append_only BEFORE UPDATE OR DELETE ON fm_v14.%I FOR EACH ROW EXECUTE FUNCTION fm_v14.gdec04_reject_immutable_mutation()',t);
 END LOOP;
END
$triggers$;
REVOKE ALL ON FUNCTION fm_v14.gdec04_reject_immutable_mutation() FROM PUBLIC;

REVOKE ALL ON TABLE
 fm_v14.m02r_report_artifacts,fm_v14.m02r_report_artifact_versions,fm_v14.m02r_parse_runs,
 fm_v14.m02r_parse_run_events,fm_v14.m02r_extracted_fields,
 fm_v14.m10_daily_records,fm_v14.m10_daily_record_versions,fm_v14.m10_daily_record_heads,fm_v14.m10_device_sync_batches,
 fm_v14.m02_hfg_proposals,fm_v14.m02_fact_source_evidence,fm_v14.m02_fact_snapshot_manifests,
 fm_v14.m02_fact_snapshot_members,fm_v14.m02_hfg_reconciliation_receipts FROM PUBLIC;

GRANT SELECT,INSERT ON fm_v14.m02r_report_artifacts,fm_v14.m02r_report_artifact_versions,
 fm_v14.m02r_parse_runs,fm_v14.m02r_parse_run_events,fm_v14.m02r_extracted_fields TO fm_v14_m02r;
GRANT SELECT ON fm_v14.m02r_report_artifacts,fm_v14.m02r_report_artifact_versions,
 fm_v14.m02r_parse_runs,fm_v14.m02r_parse_run_events,fm_v14.m02r_extracted_fields TO fm_v14_m02;

GRANT SELECT,INSERT ON fm_v14.m10_daily_records,fm_v14.m10_daily_record_versions,
 fm_v14.m10_daily_record_heads,fm_v14.m10_device_sync_batches TO fm_v14_m10;
GRANT UPDATE(current_version_ref,current_version_no,updated_at) ON fm_v14.m10_daily_record_heads TO fm_v14_m10;
GRANT SELECT ON fm_v14.m10_daily_records,fm_v14.m10_daily_record_versions,
 fm_v14.m10_daily_record_heads,fm_v14.m10_device_sync_batches TO fm_v14_m02,fm_v14_m04;

GRANT SELECT,INSERT ON fm_v14.m02_hfg_proposals TO fm_v14_m02;
GRANT SELECT,INSERT ON fm_v14.m02_fact_source_evidence TO fm_v14_m02,fm_v14_m02r,fm_v14_m10;
GRANT SELECT,INSERT ON fm_v14.m02_fact_snapshot_manifests,fm_v14.m02_fact_snapshot_members TO fm_v14_m02;
GRANT SELECT ON fm_v14.m02_fact_snapshot_manifests,fm_v14.m02_fact_snapshot_members TO fm_v14_m04;
GRANT SELECT,INSERT ON fm_v14.m02_hfg_reconciliation_receipts TO fm_v14_m02;
), source_evidence_ref text,
 PRIMARY KEY(tenant_id,snapshot_id,fact_version_ref),
 FOREIGN KEY(tenant_id,snapshot_id,subject_person_id) REFERENCES fm_v14.m02_fact_snapshot_manifests(tenant_id,snapshot_id,subject_person_id)
);
CREATE TABLE fm_v14.m02_hfg_reconciliation_receipts (
 tenant_id uuid NOT NULL, subject_person_id uuid NOT NULL, reconciliation_id uuid NOT NULL,
 operation_ref text NOT NULL, idempotency_key_hash text NOT NULL CHECK(idempotency_key_hash~'^[0-9a-f]{64}$'),
 request_hash text NOT NULL CHECK(request_hash ~ '^[0-9a-f]{64}),
 resolution_code text NOT NULL CHECK(resolution_code IN ('MATCHED_COMMITTED','MATCHED_NOT_COMMITTED','STILL_PROCESSING','HASH_MISMATCH','MANUAL_REVIEW','NOT_FOUND_WITHIN_RETENTION')),
 original_receipt_ref text, fact_version_ref text, event_ref text,
 checked_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 PRIMARY KEY(tenant_id,reconciliation_id),
 FOREIGN KEY(tenant_id,subject_person_id) REFERENCES fm_v14.m01_subjects(tenant_id,subject_person_id)
);

-- FORCE RLS on every candidate physical table.
DO $rls$
DECLARE t text;
BEGIN
 FOREACH t IN ARRAY ARRAY[
  'm02r_report_artifacts','m02r_report_artifact_versions','m02r_parse_runs','m02r_parse_run_events','m02r_extracted_fields',
  'm10_daily_records','m10_daily_record_versions','m10_daily_record_heads','m10_device_sync_batches',
  'm02_hfg_proposals','m02_fact_source_evidence','m02_fact_snapshot_manifests','m02_fact_snapshot_members','m02_hfg_reconciliation_receipts'
 ] LOOP
  EXECUTE format('ALTER TABLE fm_v14.%I ENABLE ROW LEVEL SECURITY',t);
  EXECUTE format('ALTER TABLE fm_v14.%I FORCE ROW LEVEL SECURITY',t);
 END LOOP;
END
$rls$;

DO $policies$
DECLARE t text;
BEGIN
 FOREACH t IN ARRAY ARRAY['m02r_report_artifacts','m02r_report_artifact_versions','m02r_parse_runs','m02r_parse_run_events','m02r_extracted_fields'] LOOP
  EXECUTE format('CREATE POLICY gdec04_m02r_read ON fm_v14.%I FOR SELECT TO fm_v14_m02r,fm_v14_m02 USING(fm_v14.has_scope(tenant_id,subject_person_id,''HEALTH_READ''))',t);
  EXECUTE format('CREATE POLICY gdec04_m02r_insert ON fm_v14.%I FOR INSERT TO fm_v14_m02r WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,''FACT_WRITE''))',t);
 END LOOP;
 FOREACH t IN ARRAY ARRAY['m10_daily_records','m10_daily_record_versions','m10_daily_record_heads','m10_device_sync_batches'] LOOP
  EXECUTE format('CREATE POLICY gdec04_m10_read ON fm_v14.%I FOR SELECT TO fm_v14_m10,fm_v14_m02,fm_v14_m04 USING(fm_v14.has_scope(tenant_id,subject_person_id,''HEALTH_READ''))',t);
 END LOOP;
 FOREACH t IN ARRAY ARRAY['m10_daily_records','m10_daily_record_versions','m10_device_sync_batches'] LOOP
  EXECUTE format('CREATE POLICY gdec04_m10_insert ON fm_v14.%I FOR INSERT TO fm_v14_m10 WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,''FACT_WRITE''))',t);
 END LOOP;
 CREATE POLICY gdec04_m10_head_insert ON fm_v14.m10_daily_record_heads FOR INSERT TO fm_v14_m10
  WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
 CREATE POLICY gdec04_m10_head_update ON fm_v14.m10_daily_record_heads FOR UPDATE TO fm_v14_m10
  USING(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'))
  WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
 CREATE POLICY gdec04_hfg_read ON fm_v14.m02_hfg_proposals FOR SELECT TO fm_v14_m02
  USING(fm_v14.has_scope(tenant_id,subject_person_id,'HEALTH_READ'));
 CREATE POLICY gdec04_hfg_insert ON fm_v14.m02_hfg_proposals FOR INSERT TO fm_v14_m02
  WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
 CREATE POLICY gdec04_evidence_read ON fm_v14.m02_fact_source_evidence FOR SELECT TO fm_v14_m02,fm_v14_m02r,fm_v14_m10
  USING(fm_v14.has_scope(tenant_id,subject_person_id,'HEALTH_READ'));
 CREATE POLICY gdec04_evidence_insert ON fm_v14.m02_fact_source_evidence FOR INSERT TO fm_v14_m02,fm_v14_m02r,fm_v14_m10
  WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
 CREATE POLICY gdec04_snapshot_read ON fm_v14.m02_fact_snapshot_manifests FOR SELECT TO fm_v14_m02,fm_v14_m04
  USING(fm_v14.has_scope(tenant_id,subject_person_id,'HEALTH_READ'));
 CREATE POLICY gdec04_snapshot_insert ON fm_v14.m02_fact_snapshot_manifests FOR INSERT TO fm_v14_m02
  WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
 CREATE POLICY gdec04_snapshot_member_read ON fm_v14.m02_fact_snapshot_members FOR SELECT TO fm_v14_m02,fm_v14_m04
  USING(tenant_id=fm_v14.ctx_tenant());
 CREATE POLICY gdec04_snapshot_member_insert ON fm_v14.m02_fact_snapshot_members FOR INSERT TO fm_v14_m02
  WITH CHECK(tenant_id=fm_v14.ctx_tenant());
 CREATE POLICY gdec04_recon_read ON fm_v14.m02_hfg_reconciliation_receipts FOR SELECT TO fm_v14_m02
  USING(fm_v14.has_scope(tenant_id,subject_person_id,'HEALTH_READ'));
 CREATE POLICY gdec04_recon_insert ON fm_v14.m02_hfg_reconciliation_receipts FOR INSERT TO fm_v14_m02
  WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
END
$policies$;

CREATE FUNCTION fm_v14.gdec04_reject_immutable_mutation() RETURNS trigger
LANGUAGE plpgsql SET search_path=pg_catalog,fm_v14 AS $$
BEGIN
 RAISE EXCEPTION USING ERRCODE='55000', MESSAGE='GDEC04_APPEND_ONLY_OBJECT';
END $$;
DO $triggers$
DECLARE t text;
BEGIN
 FOREACH t IN ARRAY ARRAY[
  'm02r_report_artifacts','m02r_report_artifact_versions','m02r_parse_runs','m02r_parse_run_events','m02r_extracted_fields',
  'm10_daily_records','m10_daily_record_versions','m10_device_sync_batches','m02_hfg_proposals',
  'm02_fact_source_evidence','m02_fact_snapshot_manifests','m02_fact_snapshot_members','m02_hfg_reconciliation_receipts'
 ] LOOP
  EXECUTE format('CREATE TRIGGER gdec04_append_only BEFORE UPDATE OR DELETE ON fm_v14.%I FOR EACH ROW EXECUTE FUNCTION fm_v14.gdec04_reject_immutable_mutation()',t);
 END LOOP;
END
$triggers$;

REVOKE ALL ON TABLE
 fm_v14.m02r_report_artifacts,fm_v14.m02r_report_artifact_versions,fm_v14.m02r_parse_runs,
 fm_v14.m02r_parse_run_events,fm_v14.m02r_extracted_fields,
 fm_v14.m10_daily_records,fm_v14.m10_daily_record_versions,fm_v14.m10_daily_record_heads,fm_v14.m10_device_sync_batches,
 fm_v14.m02_hfg_proposals,fm_v14.m02_fact_source_evidence,fm_v14.m02_fact_snapshot_manifests,
 fm_v14.m02_fact_snapshot_members,fm_v14.m02_hfg_reconciliation_receipts FROM PUBLIC;

GRANT SELECT,INSERT ON fm_v14.m02r_report_artifacts,fm_v14.m02r_report_artifact_versions,
 fm_v14.m02r_parse_runs,fm_v14.m02r_parse_run_events,fm_v14.m02r_extracted_fields TO fm_v14_m02r;
GRANT SELECT ON fm_v14.m02r_report_artifacts,fm_v14.m02r_report_artifact_versions,
 fm_v14.m02r_parse_runs,fm_v14.m02r_parse_run_events,fm_v14.m02r_extracted_fields TO fm_v14_m02;

GRANT SELECT,INSERT ON fm_v14.m10_daily_records,fm_v14.m10_daily_record_versions,
 fm_v14.m10_daily_record_heads,fm_v14.m10_device_sync_batches TO fm_v14_m10;
GRANT UPDATE(current_version_ref,current_version_no,updated_at) ON fm_v14.m10_daily_record_heads TO fm_v14_m10;
GRANT SELECT ON fm_v14.m10_daily_records,fm_v14.m10_daily_record_versions,
 fm_v14.m10_daily_record_heads,fm_v14.m10_device_sync_batches TO fm_v14_m02,fm_v14_m04;

GRANT SELECT,INSERT ON fm_v14.m02_hfg_proposals TO fm_v14_m02;
GRANT SELECT,INSERT ON fm_v14.m02_fact_source_evidence TO fm_v14_m02,fm_v14_m02r,fm_v14_m10;
GRANT SELECT,INSERT ON fm_v14.m02_fact_snapshot_manifests,fm_v14.m02_fact_snapshot_members TO fm_v14_m02;
GRANT SELECT ON fm_v14.m02_fact_snapshot_manifests,fm_v14.m02_fact_snapshot_members TO fm_v14_m04;
GRANT SELECT,INSERT ON fm_v14.m02_hfg_reconciliation_receipts TO fm_v14_m02;
),
 request_hash text NOT NULL CHECK(request_hash~'^[0-9a-f]{64}$'),
 resolution_code text NOT NULL CHECK(resolution_code IN ('MATCHED_COMMITTED','MATCHED_NOT_COMMITTED','STILL_PROCESSING','HASH_MISMATCH','MANUAL_REVIEW','NOT_FOUND_WITHIN_RETENTION')),
 original_receipt_ref text, fact_version_ref text, event_ref text,
 checked_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 PRIMARY KEY(tenant_id,reconciliation_id),
 FOREIGN KEY(tenant_id,subject_person_id) REFERENCES fm_v14.m01_subjects(tenant_id,subject_person_id)
);

-- FORCE RLS on every candidate physical table.
DO $rls$
DECLARE t text;
BEGIN
 FOREACH t IN ARRAY ARRAY[
  'm02r_report_artifacts','m02r_report_artifact_versions','m02r_parse_runs','m02r_parse_run_events','m02r_extracted_fields',
  'm10_daily_records','m10_daily_record_versions','m10_daily_record_heads','m10_device_sync_batches',
  'm02_hfg_proposals','m02_fact_source_evidence','m02_fact_snapshot_manifests','m02_fact_snapshot_members','m02_hfg_reconciliation_receipts'
 ] LOOP
  EXECUTE format('ALTER TABLE fm_v14.%I ENABLE ROW LEVEL SECURITY',t);
  EXECUTE format('ALTER TABLE fm_v14.%I FORCE ROW LEVEL SECURITY',t);
 END LOOP;
END
$rls$;

DO $policies$
DECLARE t text;
BEGIN
 FOREACH t IN ARRAY ARRAY['m02r_report_artifacts','m02r_report_artifact_versions','m02r_parse_runs','m02r_parse_run_events','m02r_extracted_fields'] LOOP
  EXECUTE format('CREATE POLICY gdec04_m02r_read ON fm_v14.%I FOR SELECT TO fm_v14_m02r,fm_v14_m02 USING(fm_v14.has_scope(tenant_id,subject_person_id,''HEALTH_READ''))',t);
  EXECUTE format('CREATE POLICY gdec04_m02r_insert ON fm_v14.%I FOR INSERT TO fm_v14_m02r WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,''FACT_WRITE''))',t);
 END LOOP;
 FOREACH t IN ARRAY ARRAY['m10_daily_records','m10_daily_record_versions','m10_daily_record_heads','m10_device_sync_batches'] LOOP
  EXECUTE format('CREATE POLICY gdec04_m10_read ON fm_v14.%I FOR SELECT TO fm_v14_m10,fm_v14_m02,fm_v14_m04 USING(fm_v14.has_scope(tenant_id,subject_person_id,''HEALTH_READ''))',t);
 END LOOP;
 FOREACH t IN ARRAY ARRAY['m10_daily_records','m10_daily_record_versions','m10_device_sync_batches'] LOOP
  EXECUTE format('CREATE POLICY gdec04_m10_insert ON fm_v14.%I FOR INSERT TO fm_v14_m10 WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,''FACT_WRITE''))',t);
 END LOOP;
 CREATE POLICY gdec04_m10_head_insert ON fm_v14.m10_daily_record_heads FOR INSERT TO fm_v14_m10
  WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
 CREATE POLICY gdec04_m10_head_update ON fm_v14.m10_daily_record_heads FOR UPDATE TO fm_v14_m10
  USING(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'))
  WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
 CREATE POLICY gdec04_hfg_read ON fm_v14.m02_hfg_proposals FOR SELECT TO fm_v14_m02
  USING(fm_v14.has_scope(tenant_id,subject_person_id,'HEALTH_READ'));
 CREATE POLICY gdec04_hfg_insert ON fm_v14.m02_hfg_proposals FOR INSERT TO fm_v14_m02
  WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
 CREATE POLICY gdec04_evidence_read ON fm_v14.m02_fact_source_evidence FOR SELECT TO fm_v14_m02,fm_v14_m02r,fm_v14_m10
  USING(fm_v14.has_scope(tenant_id,subject_person_id,'HEALTH_READ'));
 CREATE POLICY gdec04_evidence_insert ON fm_v14.m02_fact_source_evidence FOR INSERT TO fm_v14_m02,fm_v14_m02r,fm_v14_m10
  WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
 CREATE POLICY gdec04_snapshot_read ON fm_v14.m02_fact_snapshot_manifests FOR SELECT TO fm_v14_m02,fm_v14_m04
  USING(fm_v14.has_scope(tenant_id,subject_person_id,'HEALTH_READ'));
 CREATE POLICY gdec04_snapshot_insert ON fm_v14.m02_fact_snapshot_manifests FOR INSERT TO fm_v14_m02
  WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
 CREATE POLICY gdec04_snapshot_member_read ON fm_v14.m02_fact_snapshot_members FOR SELECT TO fm_v14_m02,fm_v14_m04
  USING(fm_v14.has_scope(tenant_id,subject_person_id,'HEALTH_READ'));
 CREATE POLICY gdec04_snapshot_member_insert ON fm_v14.m02_fact_snapshot_members FOR INSERT TO fm_v14_m02
  WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
 CREATE POLICY gdec04_recon_read ON fm_v14.m02_hfg_reconciliation_receipts FOR SELECT TO fm_v14_m02
  USING(fm_v14.has_scope(tenant_id,subject_person_id,'HEALTH_READ'));
 CREATE POLICY gdec04_recon_insert ON fm_v14.m02_hfg_reconciliation_receipts FOR INSERT TO fm_v14_m02
  WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
END
$policies$;

CREATE FUNCTION fm_v14.gdec04_reject_immutable_mutation() RETURNS trigger
LANGUAGE plpgsql SET search_path=pg_catalog,fm_v14 AS $$
BEGIN
 RAISE EXCEPTION USING ERRCODE='55000', MESSAGE='GDEC04_APPEND_ONLY_OBJECT';
END $$;
DO $triggers$
DECLARE t text;
BEGIN
 FOREACH t IN ARRAY ARRAY[
  'm02r_report_artifacts','m02r_report_artifact_versions','m02r_parse_runs','m02r_parse_run_events','m02r_extracted_fields',
  'm10_daily_records','m10_daily_record_versions','m10_device_sync_batches','m02_hfg_proposals',
  'm02_fact_source_evidence','m02_fact_snapshot_manifests','m02_fact_snapshot_members','m02_hfg_reconciliation_receipts'
 ] LOOP
  EXECUTE format('CREATE TRIGGER gdec04_append_only BEFORE UPDATE OR DELETE ON fm_v14.%I FOR EACH ROW EXECUTE FUNCTION fm_v14.gdec04_reject_immutable_mutation()',t);
 END LOOP;
END
$triggers$;
REVOKE ALL ON FUNCTION fm_v14.gdec04_reject_immutable_mutation() FROM PUBLIC;

REVOKE ALL ON TABLE
 fm_v14.m02r_report_artifacts,fm_v14.m02r_report_artifact_versions,fm_v14.m02r_parse_runs,
 fm_v14.m02r_parse_run_events,fm_v14.m02r_extracted_fields,
 fm_v14.m10_daily_records,fm_v14.m10_daily_record_versions,fm_v14.m10_daily_record_heads,fm_v14.m10_device_sync_batches,
 fm_v14.m02_hfg_proposals,fm_v14.m02_fact_source_evidence,fm_v14.m02_fact_snapshot_manifests,
 fm_v14.m02_fact_snapshot_members,fm_v14.m02_hfg_reconciliation_receipts FROM PUBLIC;

GRANT SELECT,INSERT ON fm_v14.m02r_report_artifacts,fm_v14.m02r_report_artifact_versions,
 fm_v14.m02r_parse_runs,fm_v14.m02r_parse_run_events,fm_v14.m02r_extracted_fields TO fm_v14_m02r;
GRANT SELECT ON fm_v14.m02r_report_artifacts,fm_v14.m02r_report_artifact_versions,
 fm_v14.m02r_parse_runs,fm_v14.m02r_parse_run_events,fm_v14.m02r_extracted_fields TO fm_v14_m02;

GRANT SELECT,INSERT ON fm_v14.m10_daily_records,fm_v14.m10_daily_record_versions,
 fm_v14.m10_daily_record_heads,fm_v14.m10_device_sync_batches TO fm_v14_m10;
GRANT UPDATE(current_version_ref,current_version_no,updated_at) ON fm_v14.m10_daily_record_heads TO fm_v14_m10;
GRANT SELECT ON fm_v14.m10_daily_records,fm_v14.m10_daily_record_versions,
 fm_v14.m10_daily_record_heads,fm_v14.m10_device_sync_batches TO fm_v14_m02,fm_v14_m04;

GRANT SELECT,INSERT ON fm_v14.m02_hfg_proposals TO fm_v14_m02;
GRANT SELECT,INSERT ON fm_v14.m02_fact_source_evidence TO fm_v14_m02,fm_v14_m02r,fm_v14_m10;
GRANT SELECT,INSERT ON fm_v14.m02_fact_snapshot_manifests,fm_v14.m02_fact_snapshot_members TO fm_v14_m02;
GRANT SELECT ON fm_v14.m02_fact_snapshot_manifests,fm_v14.m02_fact_snapshot_members TO fm_v14_m04;
GRANT SELECT,INSERT ON fm_v14.m02_hfg_reconciliation_receipts TO fm_v14_m02;
), source_evidence_ref text,
 PRIMARY KEY(tenant_id,snapshot_id,fact_version_ref),
 FOREIGN KEY(tenant_id,snapshot_id,subject_person_id) REFERENCES fm_v14.m02_fact_snapshot_manifests(tenant_id,snapshot_id,subject_person_id)
);
CREATE TABLE fm_v14.m02_hfg_reconciliation_receipts (
 tenant_id uuid NOT NULL, subject_person_id uuid NOT NULL, reconciliation_id uuid NOT NULL,
 operation_ref text NOT NULL, idempotency_key_hash text NOT NULL CHECK(idempotency_key_hash ~ '^[0-9a-f]{64}),
 request_hash text NOT NULL CHECK(request_hash~'^[0-9a-f]{64}$'),
 resolution_code text NOT NULL CHECK(resolution_code IN ('MATCHED_COMMITTED','MATCHED_NOT_COMMITTED','STILL_PROCESSING','HASH_MISMATCH','MANUAL_REVIEW','NOT_FOUND_WITHIN_RETENTION')),
 original_receipt_ref text, fact_version_ref text, event_ref text,
 checked_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 PRIMARY KEY(tenant_id,reconciliation_id),
 FOREIGN KEY(tenant_id,subject_person_id) REFERENCES fm_v14.m01_subjects(tenant_id,subject_person_id)
);

-- FORCE RLS on every candidate physical table.
DO $rls$
DECLARE t text;
BEGIN
 FOREACH t IN ARRAY ARRAY[
  'm02r_report_artifacts','m02r_report_artifact_versions','m02r_parse_runs','m02r_parse_run_events','m02r_extracted_fields',
  'm10_daily_records','m10_daily_record_versions','m10_daily_record_heads','m10_device_sync_batches',
  'm02_hfg_proposals','m02_fact_source_evidence','m02_fact_snapshot_manifests','m02_fact_snapshot_members','m02_hfg_reconciliation_receipts'
 ] LOOP
  EXECUTE format('ALTER TABLE fm_v14.%I ENABLE ROW LEVEL SECURITY',t);
  EXECUTE format('ALTER TABLE fm_v14.%I FORCE ROW LEVEL SECURITY',t);
 END LOOP;
END
$rls$;

DO $policies$
DECLARE t text;
BEGIN
 FOREACH t IN ARRAY ARRAY['m02r_report_artifacts','m02r_report_artifact_versions','m02r_parse_runs','m02r_parse_run_events','m02r_extracted_fields'] LOOP
  EXECUTE format('CREATE POLICY gdec04_m02r_read ON fm_v14.%I FOR SELECT TO fm_v14_m02r,fm_v14_m02 USING(fm_v14.has_scope(tenant_id,subject_person_id,''HEALTH_READ''))',t);
  EXECUTE format('CREATE POLICY gdec04_m02r_insert ON fm_v14.%I FOR INSERT TO fm_v14_m02r WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,''FACT_WRITE''))',t);
 END LOOP;
 FOREACH t IN ARRAY ARRAY['m10_daily_records','m10_daily_record_versions','m10_daily_record_heads','m10_device_sync_batches'] LOOP
  EXECUTE format('CREATE POLICY gdec04_m10_read ON fm_v14.%I FOR SELECT TO fm_v14_m10,fm_v14_m02,fm_v14_m04 USING(fm_v14.has_scope(tenant_id,subject_person_id,''HEALTH_READ''))',t);
 END LOOP;
 FOREACH t IN ARRAY ARRAY['m10_daily_records','m10_daily_record_versions','m10_device_sync_batches'] LOOP
  EXECUTE format('CREATE POLICY gdec04_m10_insert ON fm_v14.%I FOR INSERT TO fm_v14_m10 WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,''FACT_WRITE''))',t);
 END LOOP;
 CREATE POLICY gdec04_m10_head_insert ON fm_v14.m10_daily_record_heads FOR INSERT TO fm_v14_m10
  WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
 CREATE POLICY gdec04_m10_head_update ON fm_v14.m10_daily_record_heads FOR UPDATE TO fm_v14_m10
  USING(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'))
  WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
 CREATE POLICY gdec04_hfg_read ON fm_v14.m02_hfg_proposals FOR SELECT TO fm_v14_m02
  USING(fm_v14.has_scope(tenant_id,subject_person_id,'HEALTH_READ'));
 CREATE POLICY gdec04_hfg_insert ON fm_v14.m02_hfg_proposals FOR INSERT TO fm_v14_m02
  WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
 CREATE POLICY gdec04_evidence_read ON fm_v14.m02_fact_source_evidence FOR SELECT TO fm_v14_m02,fm_v14_m02r,fm_v14_m10
  USING(fm_v14.has_scope(tenant_id,subject_person_id,'HEALTH_READ'));
 CREATE POLICY gdec04_evidence_insert ON fm_v14.m02_fact_source_evidence FOR INSERT TO fm_v14_m02,fm_v14_m02r,fm_v14_m10
  WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
 CREATE POLICY gdec04_snapshot_read ON fm_v14.m02_fact_snapshot_manifests FOR SELECT TO fm_v14_m02,fm_v14_m04
  USING(fm_v14.has_scope(tenant_id,subject_person_id,'HEALTH_READ'));
 CREATE POLICY gdec04_snapshot_insert ON fm_v14.m02_fact_snapshot_manifests FOR INSERT TO fm_v14_m02
  WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
 CREATE POLICY gdec04_snapshot_member_read ON fm_v14.m02_fact_snapshot_members FOR SELECT TO fm_v14_m02,fm_v14_m04
  USING(tenant_id=fm_v14.ctx_tenant());
 CREATE POLICY gdec04_snapshot_member_insert ON fm_v14.m02_fact_snapshot_members FOR INSERT TO fm_v14_m02
  WITH CHECK(tenant_id=fm_v14.ctx_tenant());
 CREATE POLICY gdec04_recon_read ON fm_v14.m02_hfg_reconciliation_receipts FOR SELECT TO fm_v14_m02
  USING(fm_v14.has_scope(tenant_id,subject_person_id,'HEALTH_READ'));
 CREATE POLICY gdec04_recon_insert ON fm_v14.m02_hfg_reconciliation_receipts FOR INSERT TO fm_v14_m02
  WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
END
$policies$;

CREATE FUNCTION fm_v14.gdec04_reject_immutable_mutation() RETURNS trigger
LANGUAGE plpgsql SET search_path=pg_catalog,fm_v14 AS $$
BEGIN
 RAISE EXCEPTION USING ERRCODE='55000', MESSAGE='GDEC04_APPEND_ONLY_OBJECT';
END $$;
DO $triggers$
DECLARE t text;
BEGIN
 FOREACH t IN ARRAY ARRAY[
  'm02r_report_artifacts','m02r_report_artifact_versions','m02r_parse_runs','m02r_parse_run_events','m02r_extracted_fields',
  'm10_daily_records','m10_daily_record_versions','m10_device_sync_batches','m02_hfg_proposals',
  'm02_fact_source_evidence','m02_fact_snapshot_manifests','m02_fact_snapshot_members','m02_hfg_reconciliation_receipts'
 ] LOOP
  EXECUTE format('CREATE TRIGGER gdec04_append_only BEFORE UPDATE OR DELETE ON fm_v14.%I FOR EACH ROW EXECUTE FUNCTION fm_v14.gdec04_reject_immutable_mutation()',t);
 END LOOP;
END
$triggers$;

REVOKE ALL ON TABLE
 fm_v14.m02r_report_artifacts,fm_v14.m02r_report_artifact_versions,fm_v14.m02r_parse_runs,
 fm_v14.m02r_parse_run_events,fm_v14.m02r_extracted_fields,
 fm_v14.m10_daily_records,fm_v14.m10_daily_record_versions,fm_v14.m10_daily_record_heads,fm_v14.m10_device_sync_batches,
 fm_v14.m02_hfg_proposals,fm_v14.m02_fact_source_evidence,fm_v14.m02_fact_snapshot_manifests,
 fm_v14.m02_fact_snapshot_members,fm_v14.m02_hfg_reconciliation_receipts FROM PUBLIC;

GRANT SELECT,INSERT ON fm_v14.m02r_report_artifacts,fm_v14.m02r_report_artifact_versions,
 fm_v14.m02r_parse_runs,fm_v14.m02r_parse_run_events,fm_v14.m02r_extracted_fields TO fm_v14_m02r;
GRANT SELECT ON fm_v14.m02r_report_artifacts,fm_v14.m02r_report_artifact_versions,
 fm_v14.m02r_parse_runs,fm_v14.m02r_parse_run_events,fm_v14.m02r_extracted_fields TO fm_v14_m02;

GRANT SELECT,INSERT ON fm_v14.m10_daily_records,fm_v14.m10_daily_record_versions,
 fm_v14.m10_daily_record_heads,fm_v14.m10_device_sync_batches TO fm_v14_m10;
GRANT UPDATE(current_version_ref,current_version_no,updated_at) ON fm_v14.m10_daily_record_heads TO fm_v14_m10;
GRANT SELECT ON fm_v14.m10_daily_records,fm_v14.m10_daily_record_versions,
 fm_v14.m10_daily_record_heads,fm_v14.m10_device_sync_batches TO fm_v14_m02,fm_v14_m04;

GRANT SELECT,INSERT ON fm_v14.m02_hfg_proposals TO fm_v14_m02;
GRANT SELECT,INSERT ON fm_v14.m02_fact_source_evidence TO fm_v14_m02,fm_v14_m02r,fm_v14_m10;
GRANT SELECT,INSERT ON fm_v14.m02_fact_snapshot_manifests,fm_v14.m02_fact_snapshot_members TO fm_v14_m02;
GRANT SELECT ON fm_v14.m02_fact_snapshot_manifests,fm_v14.m02_fact_snapshot_members TO fm_v14_m04;
GRANT SELECT,INSERT ON fm_v14.m02_hfg_reconciliation_receipts TO fm_v14_m02;
),
 request_hash text NOT NULL CHECK(request_hash~'^[0-9a-f]{64}$'),
 resolution_code text NOT NULL CHECK(resolution_code IN ('MATCHED_COMMITTED','MATCHED_NOT_COMMITTED','STILL_PROCESSING','HASH_MISMATCH','MANUAL_REVIEW','NOT_FOUND_WITHIN_RETENTION')),
 original_receipt_ref text, fact_version_ref text, event_ref text,
 checked_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 PRIMARY KEY(tenant_id,reconciliation_id),
 FOREIGN KEY(tenant_id,subject_person_id) REFERENCES fm_v14.m01_subjects(tenant_id,subject_person_id)
);

-- FORCE RLS on every candidate physical table.
DO $rls$
DECLARE t text;
BEGIN
 FOREACH t IN ARRAY ARRAY[
  'm02r_report_artifacts','m02r_report_artifact_versions','m02r_parse_runs','m02r_parse_run_events','m02r_extracted_fields',
  'm10_daily_records','m10_daily_record_versions','m10_daily_record_heads','m10_device_sync_batches',
  'm02_hfg_proposals','m02_fact_source_evidence','m02_fact_snapshot_manifests','m02_fact_snapshot_members','m02_hfg_reconciliation_receipts'
 ] LOOP
  EXECUTE format('ALTER TABLE fm_v14.%I ENABLE ROW LEVEL SECURITY',t);
  EXECUTE format('ALTER TABLE fm_v14.%I FORCE ROW LEVEL SECURITY',t);
 END LOOP;
END
$rls$;

DO $policies$
DECLARE t text;
BEGIN
 FOREACH t IN ARRAY ARRAY['m02r_report_artifacts','m02r_report_artifact_versions','m02r_parse_runs','m02r_parse_run_events','m02r_extracted_fields'] LOOP
  EXECUTE format('CREATE POLICY gdec04_m02r_read ON fm_v14.%I FOR SELECT TO fm_v14_m02r,fm_v14_m02 USING(fm_v14.has_scope(tenant_id,subject_person_id,''HEALTH_READ''))',t);
  EXECUTE format('CREATE POLICY gdec04_m02r_insert ON fm_v14.%I FOR INSERT TO fm_v14_m02r WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,''FACT_WRITE''))',t);
 END LOOP;
 FOREACH t IN ARRAY ARRAY['m10_daily_records','m10_daily_record_versions','m10_daily_record_heads','m10_device_sync_batches'] LOOP
  EXECUTE format('CREATE POLICY gdec04_m10_read ON fm_v14.%I FOR SELECT TO fm_v14_m10,fm_v14_m02,fm_v14_m04 USING(fm_v14.has_scope(tenant_id,subject_person_id,''HEALTH_READ''))',t);
 END LOOP;
 FOREACH t IN ARRAY ARRAY['m10_daily_records','m10_daily_record_versions','m10_device_sync_batches'] LOOP
  EXECUTE format('CREATE POLICY gdec04_m10_insert ON fm_v14.%I FOR INSERT TO fm_v14_m10 WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,''FACT_WRITE''))',t);
 END LOOP;
 CREATE POLICY gdec04_m10_head_insert ON fm_v14.m10_daily_record_heads FOR INSERT TO fm_v14_m10
  WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
 CREATE POLICY gdec04_m10_head_update ON fm_v14.m10_daily_record_heads FOR UPDATE TO fm_v14_m10
  USING(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'))
  WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
 CREATE POLICY gdec04_hfg_read ON fm_v14.m02_hfg_proposals FOR SELECT TO fm_v14_m02
  USING(fm_v14.has_scope(tenant_id,subject_person_id,'HEALTH_READ'));
 CREATE POLICY gdec04_hfg_insert ON fm_v14.m02_hfg_proposals FOR INSERT TO fm_v14_m02
  WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
 CREATE POLICY gdec04_evidence_read ON fm_v14.m02_fact_source_evidence FOR SELECT TO fm_v14_m02,fm_v14_m02r,fm_v14_m10
  USING(fm_v14.has_scope(tenant_id,subject_person_id,'HEALTH_READ'));
 CREATE POLICY gdec04_evidence_insert ON fm_v14.m02_fact_source_evidence FOR INSERT TO fm_v14_m02,fm_v14_m02r,fm_v14_m10
  WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
 CREATE POLICY gdec04_snapshot_read ON fm_v14.m02_fact_snapshot_manifests FOR SELECT TO fm_v14_m02,fm_v14_m04
  USING(fm_v14.has_scope(tenant_id,subject_person_id,'HEALTH_READ'));
 CREATE POLICY gdec04_snapshot_insert ON fm_v14.m02_fact_snapshot_manifests FOR INSERT TO fm_v14_m02
  WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
 CREATE POLICY gdec04_snapshot_member_read ON fm_v14.m02_fact_snapshot_members FOR SELECT TO fm_v14_m02,fm_v14_m04
  USING(tenant_id=fm_v14.ctx_tenant());
 CREATE POLICY gdec04_snapshot_member_insert ON fm_v14.m02_fact_snapshot_members FOR INSERT TO fm_v14_m02
  WITH CHECK(tenant_id=fm_v14.ctx_tenant());
 CREATE POLICY gdec04_recon_read ON fm_v14.m02_hfg_reconciliation_receipts FOR SELECT TO fm_v14_m02
  USING(fm_v14.has_scope(tenant_id,subject_person_id,'HEALTH_READ'));
 CREATE POLICY gdec04_recon_insert ON fm_v14.m02_hfg_reconciliation_receipts FOR INSERT TO fm_v14_m02
  WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
END
$policies$;

CREATE FUNCTION fm_v14.gdec04_reject_immutable_mutation() RETURNS trigger
LANGUAGE plpgsql SET search_path=pg_catalog,fm_v14 AS $$
BEGIN
 RAISE EXCEPTION USING ERRCODE='55000', MESSAGE='GDEC04_APPEND_ONLY_OBJECT';
END $$;
DO $triggers$
DECLARE t text;
BEGIN
 FOREACH t IN ARRAY ARRAY[
  'm02r_report_artifacts','m02r_report_artifact_versions','m02r_parse_runs','m02r_parse_run_events','m02r_extracted_fields',
  'm10_daily_records','m10_daily_record_versions','m10_device_sync_batches','m02_hfg_proposals',
  'm02_fact_source_evidence','m02_fact_snapshot_manifests','m02_fact_snapshot_members','m02_hfg_reconciliation_receipts'
 ] LOOP
  EXECUTE format('CREATE TRIGGER gdec04_append_only BEFORE UPDATE OR DELETE ON fm_v14.%I FOR EACH ROW EXECUTE FUNCTION fm_v14.gdec04_reject_immutable_mutation()',t);
 END LOOP;
END
$triggers$;

REVOKE ALL ON TABLE
 fm_v14.m02r_report_artifacts,fm_v14.m02r_report_artifact_versions,fm_v14.m02r_parse_runs,
 fm_v14.m02r_parse_run_events,fm_v14.m02r_extracted_fields,
 fm_v14.m10_daily_records,fm_v14.m10_daily_record_versions,fm_v14.m10_daily_record_heads,fm_v14.m10_device_sync_batches,
 fm_v14.m02_hfg_proposals,fm_v14.m02_fact_source_evidence,fm_v14.m02_fact_snapshot_manifests,
 fm_v14.m02_fact_snapshot_members,fm_v14.m02_hfg_reconciliation_receipts FROM PUBLIC;

GRANT SELECT,INSERT ON fm_v14.m02r_report_artifacts,fm_v14.m02r_report_artifact_versions,
 fm_v14.m02r_parse_runs,fm_v14.m02r_parse_run_events,fm_v14.m02r_extracted_fields TO fm_v14_m02r;
GRANT SELECT ON fm_v14.m02r_report_artifacts,fm_v14.m02r_report_artifact_versions,
 fm_v14.m02r_parse_runs,fm_v14.m02r_parse_run_events,fm_v14.m02r_extracted_fields TO fm_v14_m02;

GRANT SELECT,INSERT ON fm_v14.m10_daily_records,fm_v14.m10_daily_record_versions,
 fm_v14.m10_daily_record_heads,fm_v14.m10_device_sync_batches TO fm_v14_m10;
GRANT UPDATE(current_version_ref,current_version_no,updated_at) ON fm_v14.m10_daily_record_heads TO fm_v14_m10;
GRANT SELECT ON fm_v14.m10_daily_records,fm_v14.m10_daily_record_versions,
 fm_v14.m10_daily_record_heads,fm_v14.m10_device_sync_batches TO fm_v14_m02,fm_v14_m04;

GRANT SELECT,INSERT ON fm_v14.m02_hfg_proposals TO fm_v14_m02;
GRANT SELECT,INSERT ON fm_v14.m02_fact_source_evidence TO fm_v14_m02,fm_v14_m02r,fm_v14_m10;
GRANT SELECT,INSERT ON fm_v14.m02_fact_snapshot_manifests,fm_v14.m02_fact_snapshot_members TO fm_v14_m02;
GRANT SELECT ON fm_v14.m02_fact_snapshot_manifests,fm_v14.m02_fact_snapshot_members TO fm_v14_m04;
GRANT SELECT,INSERT ON fm_v14.m02_hfg_reconciliation_receipts TO fm_v14_m02;
),
 resolution_code text NOT NULL CHECK(resolution_code IN ('MATCHED_COMMITTED','MATCHED_NOT_COMMITTED','STILL_PROCESSING','HASH_MISMATCH','MANUAL_REVIEW','NOT_FOUND_WITHIN_RETENTION')),
 original_receipt_ref text, fact_version_ref text, event_ref text,
 checked_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 PRIMARY KEY(tenant_id,reconciliation_id),
 FOREIGN KEY(tenant_id,subject_person_id) REFERENCES fm_v14.m01_subjects(tenant_id,subject_person_id)
);

-- FORCE RLS on every candidate physical table.
DO $rls$
DECLARE t text;
BEGIN
 FOREACH t IN ARRAY ARRAY[
  'm02r_report_artifacts','m02r_report_artifact_versions','m02r_parse_runs','m02r_parse_run_events','m02r_extracted_fields',
  'm10_daily_records','m10_daily_record_versions','m10_daily_record_heads','m10_device_sync_batches',
  'm02_hfg_proposals','m02_fact_source_evidence','m02_fact_snapshot_manifests','m02_fact_snapshot_members','m02_hfg_reconciliation_receipts'
 ] LOOP
  EXECUTE format('ALTER TABLE fm_v14.%I ENABLE ROW LEVEL SECURITY',t);
  EXECUTE format('ALTER TABLE fm_v14.%I FORCE ROW LEVEL SECURITY',t);
 END LOOP;
END
$rls$;

DO $policies$
DECLARE t text;
BEGIN
 FOREACH t IN ARRAY ARRAY['m02r_report_artifacts','m02r_report_artifact_versions','m02r_parse_runs','m02r_parse_run_events','m02r_extracted_fields'] LOOP
  EXECUTE format('CREATE POLICY gdec04_m02r_read ON fm_v14.%I FOR SELECT TO fm_v14_m02r,fm_v14_m02 USING(fm_v14.has_scope(tenant_id,subject_person_id,''HEALTH_READ''))',t);
  EXECUTE format('CREATE POLICY gdec04_m02r_insert ON fm_v14.%I FOR INSERT TO fm_v14_m02r WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,''FACT_WRITE''))',t);
 END LOOP;
 FOREACH t IN ARRAY ARRAY['m10_daily_records','m10_daily_record_versions','m10_daily_record_heads','m10_device_sync_batches'] LOOP
  EXECUTE format('CREATE POLICY gdec04_m10_read ON fm_v14.%I FOR SELECT TO fm_v14_m10,fm_v14_m02,fm_v14_m04 USING(fm_v14.has_scope(tenant_id,subject_person_id,''HEALTH_READ''))',t);
 END LOOP;
 FOREACH t IN ARRAY ARRAY['m10_daily_records','m10_daily_record_versions','m10_device_sync_batches'] LOOP
  EXECUTE format('CREATE POLICY gdec04_m10_insert ON fm_v14.%I FOR INSERT TO fm_v14_m10 WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,''FACT_WRITE''))',t);
 END LOOP;
 CREATE POLICY gdec04_m10_head_insert ON fm_v14.m10_daily_record_heads FOR INSERT TO fm_v14_m10
  WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
 CREATE POLICY gdec04_m10_head_update ON fm_v14.m10_daily_record_heads FOR UPDATE TO fm_v14_m10
  USING(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'))
  WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
 CREATE POLICY gdec04_hfg_read ON fm_v14.m02_hfg_proposals FOR SELECT TO fm_v14_m02
  USING(fm_v14.has_scope(tenant_id,subject_person_id,'HEALTH_READ'));
 CREATE POLICY gdec04_hfg_insert ON fm_v14.m02_hfg_proposals FOR INSERT TO fm_v14_m02
  WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
 CREATE POLICY gdec04_evidence_read ON fm_v14.m02_fact_source_evidence FOR SELECT TO fm_v14_m02,fm_v14_m02r,fm_v14_m10
  USING(fm_v14.has_scope(tenant_id,subject_person_id,'HEALTH_READ'));
 CREATE POLICY gdec04_evidence_insert ON fm_v14.m02_fact_source_evidence FOR INSERT TO fm_v14_m02,fm_v14_m02r,fm_v14_m10
  WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
 CREATE POLICY gdec04_snapshot_read ON fm_v14.m02_fact_snapshot_manifests FOR SELECT TO fm_v14_m02,fm_v14_m04
  USING(fm_v14.has_scope(tenant_id,subject_person_id,'HEALTH_READ'));
 CREATE POLICY gdec04_snapshot_insert ON fm_v14.m02_fact_snapshot_manifests FOR INSERT TO fm_v14_m02
  WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
 CREATE POLICY gdec04_snapshot_member_read ON fm_v14.m02_fact_snapshot_members FOR SELECT TO fm_v14_m02,fm_v14_m04
  USING(tenant_id=fm_v14.ctx_tenant());
 CREATE POLICY gdec04_snapshot_member_insert ON fm_v14.m02_fact_snapshot_members FOR INSERT TO fm_v14_m02
  WITH CHECK(tenant_id=fm_v14.ctx_tenant());
 CREATE POLICY gdec04_recon_read ON fm_v14.m02_hfg_reconciliation_receipts FOR SELECT TO fm_v14_m02
  USING(fm_v14.has_scope(tenant_id,subject_person_id,'HEALTH_READ'));
 CREATE POLICY gdec04_recon_insert ON fm_v14.m02_hfg_reconciliation_receipts FOR INSERT TO fm_v14_m02
  WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
END
$policies$;

CREATE FUNCTION fm_v14.gdec04_reject_immutable_mutation() RETURNS trigger
LANGUAGE plpgsql SET search_path=pg_catalog,fm_v14 AS $$
BEGIN
 RAISE EXCEPTION USING ERRCODE='55000', MESSAGE='GDEC04_APPEND_ONLY_OBJECT';
END $$;
DO $triggers$
DECLARE t text;
BEGIN
 FOREACH t IN ARRAY ARRAY[
  'm02r_report_artifacts','m02r_report_artifact_versions','m02r_parse_runs','m02r_parse_run_events','m02r_extracted_fields',
  'm10_daily_records','m10_daily_record_versions','m10_device_sync_batches','m02_hfg_proposals',
  'm02_fact_source_evidence','m02_fact_snapshot_manifests','m02_fact_snapshot_members','m02_hfg_reconciliation_receipts'
 ] LOOP
  EXECUTE format('CREATE TRIGGER gdec04_append_only BEFORE UPDATE OR DELETE ON fm_v14.%I FOR EACH ROW EXECUTE FUNCTION fm_v14.gdec04_reject_immutable_mutation()',t);
 END LOOP;
END
$triggers$;

REVOKE ALL ON TABLE
 fm_v14.m02r_report_artifacts,fm_v14.m02r_report_artifact_versions,fm_v14.m02r_parse_runs,
 fm_v14.m02r_parse_run_events,fm_v14.m02r_extracted_fields,
 fm_v14.m10_daily_records,fm_v14.m10_daily_record_versions,fm_v14.m10_daily_record_heads,fm_v14.m10_device_sync_batches,
 fm_v14.m02_hfg_proposals,fm_v14.m02_fact_source_evidence,fm_v14.m02_fact_snapshot_manifests,
 fm_v14.m02_fact_snapshot_members,fm_v14.m02_hfg_reconciliation_receipts FROM PUBLIC;

GRANT SELECT,INSERT ON fm_v14.m02r_report_artifacts,fm_v14.m02r_report_artifact_versions,
 fm_v14.m02r_parse_runs,fm_v14.m02r_parse_run_events,fm_v14.m02r_extracted_fields TO fm_v14_m02r;
GRANT SELECT ON fm_v14.m02r_report_artifacts,fm_v14.m02r_report_artifact_versions,
 fm_v14.m02r_parse_runs,fm_v14.m02r_parse_run_events,fm_v14.m02r_extracted_fields TO fm_v14_m02;

GRANT SELECT,INSERT ON fm_v14.m10_daily_records,fm_v14.m10_daily_record_versions,
 fm_v14.m10_daily_record_heads,fm_v14.m10_device_sync_batches TO fm_v14_m10;
GRANT UPDATE(current_version_ref,current_version_no,updated_at) ON fm_v14.m10_daily_record_heads TO fm_v14_m10;
GRANT SELECT ON fm_v14.m10_daily_records,fm_v14.m10_daily_record_versions,
 fm_v14.m10_daily_record_heads,fm_v14.m10_device_sync_batches TO fm_v14_m02,fm_v14_m04;

GRANT SELECT,INSERT ON fm_v14.m02_hfg_proposals TO fm_v14_m02;
GRANT SELECT,INSERT ON fm_v14.m02_fact_source_evidence TO fm_v14_m02,fm_v14_m02r,fm_v14_m10;
GRANT SELECT,INSERT ON fm_v14.m02_fact_snapshot_manifests,fm_v14.m02_fact_snapshot_members TO fm_v14_m02;
GRANT SELECT ON fm_v14.m02_fact_snapshot_manifests,fm_v14.m02_fact_snapshot_members TO fm_v14_m04;
GRANT SELECT,INSERT ON fm_v14.m02_hfg_reconciliation_receipts TO fm_v14_m02;
),
 request_hash text NOT NULL CHECK(request_hash ~ '^[0-9a-f]{64}),
 resolution_code text NOT NULL CHECK(resolution_code IN ('MATCHED_COMMITTED','MATCHED_NOT_COMMITTED','STILL_PROCESSING','HASH_MISMATCH','MANUAL_REVIEW','NOT_FOUND_WITHIN_RETENTION')),
 original_receipt_ref text, fact_version_ref text, event_ref text,
 checked_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 PRIMARY KEY(tenant_id,reconciliation_id),
 FOREIGN KEY(tenant_id,subject_person_id) REFERENCES fm_v14.m01_subjects(tenant_id,subject_person_id)
);

-- FORCE RLS on every candidate physical table.
DO $rls$
DECLARE t text;
BEGIN
 FOREACH t IN ARRAY ARRAY[
  'm02r_report_artifacts','m02r_report_artifact_versions','m02r_parse_runs','m02r_parse_run_events','m02r_extracted_fields',
  'm10_daily_records','m10_daily_record_versions','m10_daily_record_heads','m10_device_sync_batches',
  'm02_hfg_proposals','m02_fact_source_evidence','m02_fact_snapshot_manifests','m02_fact_snapshot_members','m02_hfg_reconciliation_receipts'
 ] LOOP
  EXECUTE format('ALTER TABLE fm_v14.%I ENABLE ROW LEVEL SECURITY',t);
  EXECUTE format('ALTER TABLE fm_v14.%I FORCE ROW LEVEL SECURITY',t);
 END LOOP;
END
$rls$;

DO $policies$
DECLARE t text;
BEGIN
 FOREACH t IN ARRAY ARRAY['m02r_report_artifacts','m02r_report_artifact_versions','m02r_parse_runs','m02r_parse_run_events','m02r_extracted_fields'] LOOP
  EXECUTE format('CREATE POLICY gdec04_m02r_read ON fm_v14.%I FOR SELECT TO fm_v14_m02r,fm_v14_m02 USING(fm_v14.has_scope(tenant_id,subject_person_id,''HEALTH_READ''))',t);
  EXECUTE format('CREATE POLICY gdec04_m02r_insert ON fm_v14.%I FOR INSERT TO fm_v14_m02r WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,''FACT_WRITE''))',t);
 END LOOP;
 FOREACH t IN ARRAY ARRAY['m10_daily_records','m10_daily_record_versions','m10_daily_record_heads','m10_device_sync_batches'] LOOP
  EXECUTE format('CREATE POLICY gdec04_m10_read ON fm_v14.%I FOR SELECT TO fm_v14_m10,fm_v14_m02,fm_v14_m04 USING(fm_v14.has_scope(tenant_id,subject_person_id,''HEALTH_READ''))',t);
 END LOOP;
 FOREACH t IN ARRAY ARRAY['m10_daily_records','m10_daily_record_versions','m10_device_sync_batches'] LOOP
  EXECUTE format('CREATE POLICY gdec04_m10_insert ON fm_v14.%I FOR INSERT TO fm_v14_m10 WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,''FACT_WRITE''))',t);
 END LOOP;
 CREATE POLICY gdec04_m10_head_insert ON fm_v14.m10_daily_record_heads FOR INSERT TO fm_v14_m10
  WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
 CREATE POLICY gdec04_m10_head_update ON fm_v14.m10_daily_record_heads FOR UPDATE TO fm_v14_m10
  USING(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'))
  WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
 CREATE POLICY gdec04_hfg_read ON fm_v14.m02_hfg_proposals FOR SELECT TO fm_v14_m02
  USING(fm_v14.has_scope(tenant_id,subject_person_id,'HEALTH_READ'));
 CREATE POLICY gdec04_hfg_insert ON fm_v14.m02_hfg_proposals FOR INSERT TO fm_v14_m02
  WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
 CREATE POLICY gdec04_evidence_read ON fm_v14.m02_fact_source_evidence FOR SELECT TO fm_v14_m02,fm_v14_m02r,fm_v14_m10
  USING(fm_v14.has_scope(tenant_id,subject_person_id,'HEALTH_READ'));
 CREATE POLICY gdec04_evidence_insert ON fm_v14.m02_fact_source_evidence FOR INSERT TO fm_v14_m02,fm_v14_m02r,fm_v14_m10
  WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
 CREATE POLICY gdec04_snapshot_read ON fm_v14.m02_fact_snapshot_manifests FOR SELECT TO fm_v14_m02,fm_v14_m04
  USING(fm_v14.has_scope(tenant_id,subject_person_id,'HEALTH_READ'));
 CREATE POLICY gdec04_snapshot_insert ON fm_v14.m02_fact_snapshot_manifests FOR INSERT TO fm_v14_m02
  WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
 CREATE POLICY gdec04_snapshot_member_read ON fm_v14.m02_fact_snapshot_members FOR SELECT TO fm_v14_m02,fm_v14_m04
  USING(fm_v14.has_scope(tenant_id,subject_person_id,'HEALTH_READ'));
 CREATE POLICY gdec04_snapshot_member_insert ON fm_v14.m02_fact_snapshot_members FOR INSERT TO fm_v14_m02
  WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
 CREATE POLICY gdec04_recon_read ON fm_v14.m02_hfg_reconciliation_receipts FOR SELECT TO fm_v14_m02
  USING(fm_v14.has_scope(tenant_id,subject_person_id,'HEALTH_READ'));
 CREATE POLICY gdec04_recon_insert ON fm_v14.m02_hfg_reconciliation_receipts FOR INSERT TO fm_v14_m02
  WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
END
$policies$;

CREATE FUNCTION fm_v14.gdec04_reject_immutable_mutation() RETURNS trigger
LANGUAGE plpgsql SET search_path=pg_catalog,fm_v14 AS $$
BEGIN
 RAISE EXCEPTION USING ERRCODE='55000', MESSAGE='GDEC04_APPEND_ONLY_OBJECT';
END $$;
DO $triggers$
DECLARE t text;
BEGIN
 FOREACH t IN ARRAY ARRAY[
  'm02r_report_artifacts','m02r_report_artifact_versions','m02r_parse_runs','m02r_parse_run_events','m02r_extracted_fields',
  'm10_daily_records','m10_daily_record_versions','m10_device_sync_batches','m02_hfg_proposals',
  'm02_fact_source_evidence','m02_fact_snapshot_manifests','m02_fact_snapshot_members','m02_hfg_reconciliation_receipts'
 ] LOOP
  EXECUTE format('CREATE TRIGGER gdec04_append_only BEFORE UPDATE OR DELETE ON fm_v14.%I FOR EACH ROW EXECUTE FUNCTION fm_v14.gdec04_reject_immutable_mutation()',t);
 END LOOP;
END
$triggers$;
REVOKE ALL ON FUNCTION fm_v14.gdec04_reject_immutable_mutation() FROM PUBLIC;

REVOKE ALL ON TABLE
 fm_v14.m02r_report_artifacts,fm_v14.m02r_report_artifact_versions,fm_v14.m02r_parse_runs,
 fm_v14.m02r_parse_run_events,fm_v14.m02r_extracted_fields,
 fm_v14.m10_daily_records,fm_v14.m10_daily_record_versions,fm_v14.m10_daily_record_heads,fm_v14.m10_device_sync_batches,
 fm_v14.m02_hfg_proposals,fm_v14.m02_fact_source_evidence,fm_v14.m02_fact_snapshot_manifests,
 fm_v14.m02_fact_snapshot_members,fm_v14.m02_hfg_reconciliation_receipts FROM PUBLIC;

GRANT SELECT,INSERT ON fm_v14.m02r_report_artifacts,fm_v14.m02r_report_artifact_versions,
 fm_v14.m02r_parse_runs,fm_v14.m02r_parse_run_events,fm_v14.m02r_extracted_fields TO fm_v14_m02r;
GRANT SELECT ON fm_v14.m02r_report_artifacts,fm_v14.m02r_report_artifact_versions,
 fm_v14.m02r_parse_runs,fm_v14.m02r_parse_run_events,fm_v14.m02r_extracted_fields TO fm_v14_m02;

GRANT SELECT,INSERT ON fm_v14.m10_daily_records,fm_v14.m10_daily_record_versions,
 fm_v14.m10_daily_record_heads,fm_v14.m10_device_sync_batches TO fm_v14_m10;
GRANT UPDATE(current_version_ref,current_version_no,updated_at) ON fm_v14.m10_daily_record_heads TO fm_v14_m10;
GRANT SELECT ON fm_v14.m10_daily_records,fm_v14.m10_daily_record_versions,
 fm_v14.m10_daily_record_heads,fm_v14.m10_device_sync_batches TO fm_v14_m02,fm_v14_m04;

GRANT SELECT,INSERT ON fm_v14.m02_hfg_proposals TO fm_v14_m02;
GRANT SELECT,INSERT ON fm_v14.m02_fact_source_evidence TO fm_v14_m02,fm_v14_m02r,fm_v14_m10;
GRANT SELECT,INSERT ON fm_v14.m02_fact_snapshot_manifests,fm_v14.m02_fact_snapshot_members TO fm_v14_m02;
GRANT SELECT ON fm_v14.m02_fact_snapshot_manifests,fm_v14.m02_fact_snapshot_members TO fm_v14_m04;
GRANT SELECT,INSERT ON fm_v14.m02_hfg_reconciliation_receipts TO fm_v14_m02;
), source_evidence_ref text,
 PRIMARY KEY(tenant_id,snapshot_id,fact_version_ref),
 FOREIGN KEY(tenant_id,snapshot_id,subject_person_id) REFERENCES fm_v14.m02_fact_snapshot_manifests(tenant_id,snapshot_id,subject_person_id)
);
CREATE TABLE fm_v14.m02_hfg_reconciliation_receipts (
 tenant_id uuid NOT NULL, subject_person_id uuid NOT NULL, reconciliation_id uuid NOT NULL,
 operation_ref text NOT NULL, idempotency_key_hash text NOT NULL CHECK(idempotency_key_hash ~ '^[0-9a-f]{64}),
 request_hash text NOT NULL CHECK(request_hash~'^[0-9a-f]{64}$'),
 resolution_code text NOT NULL CHECK(resolution_code IN ('MATCHED_COMMITTED','MATCHED_NOT_COMMITTED','STILL_PROCESSING','HASH_MISMATCH','MANUAL_REVIEW','NOT_FOUND_WITHIN_RETENTION')),
 original_receipt_ref text, fact_version_ref text, event_ref text,
 checked_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 PRIMARY KEY(tenant_id,reconciliation_id),
 FOREIGN KEY(tenant_id,subject_person_id) REFERENCES fm_v14.m01_subjects(tenant_id,subject_person_id)
);

-- FORCE RLS on every candidate physical table.
DO $rls$
DECLARE t text;
BEGIN
 FOREACH t IN ARRAY ARRAY[
  'm02r_report_artifacts','m02r_report_artifact_versions','m02r_parse_runs','m02r_parse_run_events','m02r_extracted_fields',
  'm10_daily_records','m10_daily_record_versions','m10_daily_record_heads','m10_device_sync_batches',
  'm02_hfg_proposals','m02_fact_source_evidence','m02_fact_snapshot_manifests','m02_fact_snapshot_members','m02_hfg_reconciliation_receipts'
 ] LOOP
  EXECUTE format('ALTER TABLE fm_v14.%I ENABLE ROW LEVEL SECURITY',t);
  EXECUTE format('ALTER TABLE fm_v14.%I FORCE ROW LEVEL SECURITY',t);
 END LOOP;
END
$rls$;

DO $policies$
DECLARE t text;
BEGIN
 FOREACH t IN ARRAY ARRAY['m02r_report_artifacts','m02r_report_artifact_versions','m02r_parse_runs','m02r_parse_run_events','m02r_extracted_fields'] LOOP
  EXECUTE format('CREATE POLICY gdec04_m02r_read ON fm_v14.%I FOR SELECT TO fm_v14_m02r,fm_v14_m02 USING(fm_v14.has_scope(tenant_id,subject_person_id,''HEALTH_READ''))',t);
  EXECUTE format('CREATE POLICY gdec04_m02r_insert ON fm_v14.%I FOR INSERT TO fm_v14_m02r WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,''FACT_WRITE''))',t);
 END LOOP;
 FOREACH t IN ARRAY ARRAY['m10_daily_records','m10_daily_record_versions','m10_daily_record_heads','m10_device_sync_batches'] LOOP
  EXECUTE format('CREATE POLICY gdec04_m10_read ON fm_v14.%I FOR SELECT TO fm_v14_m10,fm_v14_m02,fm_v14_m04 USING(fm_v14.has_scope(tenant_id,subject_person_id,''HEALTH_READ''))',t);
 END LOOP;
 FOREACH t IN ARRAY ARRAY['m10_daily_records','m10_daily_record_versions','m10_device_sync_batches'] LOOP
  EXECUTE format('CREATE POLICY gdec04_m10_insert ON fm_v14.%I FOR INSERT TO fm_v14_m10 WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,''FACT_WRITE''))',t);
 END LOOP;
 CREATE POLICY gdec04_m10_head_insert ON fm_v14.m10_daily_record_heads FOR INSERT TO fm_v14_m10
  WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
 CREATE POLICY gdec04_m10_head_update ON fm_v14.m10_daily_record_heads FOR UPDATE TO fm_v14_m10
  USING(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'))
  WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
 CREATE POLICY gdec04_hfg_read ON fm_v14.m02_hfg_proposals FOR SELECT TO fm_v14_m02
  USING(fm_v14.has_scope(tenant_id,subject_person_id,'HEALTH_READ'));
 CREATE POLICY gdec04_hfg_insert ON fm_v14.m02_hfg_proposals FOR INSERT TO fm_v14_m02
  WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
 CREATE POLICY gdec04_evidence_read ON fm_v14.m02_fact_source_evidence FOR SELECT TO fm_v14_m02,fm_v14_m02r,fm_v14_m10
  USING(fm_v14.has_scope(tenant_id,subject_person_id,'HEALTH_READ'));
 CREATE POLICY gdec04_evidence_insert ON fm_v14.m02_fact_source_evidence FOR INSERT TO fm_v14_m02,fm_v14_m02r,fm_v14_m10
  WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
 CREATE POLICY gdec04_snapshot_read ON fm_v14.m02_fact_snapshot_manifests FOR SELECT TO fm_v14_m02,fm_v14_m04
  USING(fm_v14.has_scope(tenant_id,subject_person_id,'HEALTH_READ'));
 CREATE POLICY gdec04_snapshot_insert ON fm_v14.m02_fact_snapshot_manifests FOR INSERT TO fm_v14_m02
  WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
 CREATE POLICY gdec04_snapshot_member_read ON fm_v14.m02_fact_snapshot_members FOR SELECT TO fm_v14_m02,fm_v14_m04
  USING(tenant_id=fm_v14.ctx_tenant());
 CREATE POLICY gdec04_snapshot_member_insert ON fm_v14.m02_fact_snapshot_members FOR INSERT TO fm_v14_m02
  WITH CHECK(tenant_id=fm_v14.ctx_tenant());
 CREATE POLICY gdec04_recon_read ON fm_v14.m02_hfg_reconciliation_receipts FOR SELECT TO fm_v14_m02
  USING(fm_v14.has_scope(tenant_id,subject_person_id,'HEALTH_READ'));
 CREATE POLICY gdec04_recon_insert ON fm_v14.m02_hfg_reconciliation_receipts FOR INSERT TO fm_v14_m02
  WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
END
$policies$;

CREATE FUNCTION fm_v14.gdec04_reject_immutable_mutation() RETURNS trigger
LANGUAGE plpgsql SET search_path=pg_catalog,fm_v14 AS $$
BEGIN
 RAISE EXCEPTION USING ERRCODE='55000', MESSAGE='GDEC04_APPEND_ONLY_OBJECT';
END $$;
DO $triggers$
DECLARE t text;
BEGIN
 FOREACH t IN ARRAY ARRAY[
  'm02r_report_artifacts','m02r_report_artifact_versions','m02r_parse_runs','m02r_parse_run_events','m02r_extracted_fields',
  'm10_daily_records','m10_daily_record_versions','m10_device_sync_batches','m02_hfg_proposals',
  'm02_fact_source_evidence','m02_fact_snapshot_manifests','m02_fact_snapshot_members','m02_hfg_reconciliation_receipts'
 ] LOOP
  EXECUTE format('CREATE TRIGGER gdec04_append_only BEFORE UPDATE OR DELETE ON fm_v14.%I FOR EACH ROW EXECUTE FUNCTION fm_v14.gdec04_reject_immutable_mutation()',t);
 END LOOP;
END
$triggers$;

REVOKE ALL ON TABLE
 fm_v14.m02r_report_artifacts,fm_v14.m02r_report_artifact_versions,fm_v14.m02r_parse_runs,
 fm_v14.m02r_parse_run_events,fm_v14.m02r_extracted_fields,
 fm_v14.m10_daily_records,fm_v14.m10_daily_record_versions,fm_v14.m10_daily_record_heads,fm_v14.m10_device_sync_batches,
 fm_v14.m02_hfg_proposals,fm_v14.m02_fact_source_evidence,fm_v14.m02_fact_snapshot_manifests,
 fm_v14.m02_fact_snapshot_members,fm_v14.m02_hfg_reconciliation_receipts FROM PUBLIC;

GRANT SELECT,INSERT ON fm_v14.m02r_report_artifacts,fm_v14.m02r_report_artifact_versions,
 fm_v14.m02r_parse_runs,fm_v14.m02r_parse_run_events,fm_v14.m02r_extracted_fields TO fm_v14_m02r;
GRANT SELECT ON fm_v14.m02r_report_artifacts,fm_v14.m02r_report_artifact_versions,
 fm_v14.m02r_parse_runs,fm_v14.m02r_parse_run_events,fm_v14.m02r_extracted_fields TO fm_v14_m02;

GRANT SELECT,INSERT ON fm_v14.m10_daily_records,fm_v14.m10_daily_record_versions,
 fm_v14.m10_daily_record_heads,fm_v14.m10_device_sync_batches TO fm_v14_m10;
GRANT UPDATE(current_version_ref,current_version_no,updated_at) ON fm_v14.m10_daily_record_heads TO fm_v14_m10;
GRANT SELECT ON fm_v14.m10_daily_records,fm_v14.m10_daily_record_versions,
 fm_v14.m10_daily_record_heads,fm_v14.m10_device_sync_batches TO fm_v14_m02,fm_v14_m04;

GRANT SELECT,INSERT ON fm_v14.m02_hfg_proposals TO fm_v14_m02;
GRANT SELECT,INSERT ON fm_v14.m02_fact_source_evidence TO fm_v14_m02,fm_v14_m02r,fm_v14_m10;
GRANT SELECT,INSERT ON fm_v14.m02_fact_snapshot_manifests,fm_v14.m02_fact_snapshot_members TO fm_v14_m02;
GRANT SELECT ON fm_v14.m02_fact_snapshot_manifests,fm_v14.m02_fact_snapshot_members TO fm_v14_m04;
GRANT SELECT,INSERT ON fm_v14.m02_hfg_reconciliation_receipts TO fm_v14_m02;
),
 request_hash text NOT NULL CHECK(request_hash~'^[0-9a-f]{64}$'),
 resolution_code text NOT NULL CHECK(resolution_code IN ('MATCHED_COMMITTED','MATCHED_NOT_COMMITTED','STILL_PROCESSING','HASH_MISMATCH','MANUAL_REVIEW','NOT_FOUND_WITHIN_RETENTION')),
 original_receipt_ref text, fact_version_ref text, event_ref text,
 checked_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 PRIMARY KEY(tenant_id,reconciliation_id),
 FOREIGN KEY(tenant_id,subject_person_id) REFERENCES fm_v14.m01_subjects(tenant_id,subject_person_id)
);

-- FORCE RLS on every candidate physical table.
DO $rls$
DECLARE t text;
BEGIN
 FOREACH t IN ARRAY ARRAY[
  'm02r_report_artifacts','m02r_report_artifact_versions','m02r_parse_runs','m02r_parse_run_events','m02r_extracted_fields',
  'm10_daily_records','m10_daily_record_versions','m10_daily_record_heads','m10_device_sync_batches',
  'm02_hfg_proposals','m02_fact_source_evidence','m02_fact_snapshot_manifests','m02_fact_snapshot_members','m02_hfg_reconciliation_receipts'
 ] LOOP
  EXECUTE format('ALTER TABLE fm_v14.%I ENABLE ROW LEVEL SECURITY',t);
  EXECUTE format('ALTER TABLE fm_v14.%I FORCE ROW LEVEL SECURITY',t);
 END LOOP;
END
$rls$;

DO $policies$
DECLARE t text;
BEGIN
 FOREACH t IN ARRAY ARRAY['m02r_report_artifacts','m02r_report_artifact_versions','m02r_parse_runs','m02r_parse_run_events','m02r_extracted_fields'] LOOP
  EXECUTE format('CREATE POLICY gdec04_m02r_read ON fm_v14.%I FOR SELECT TO fm_v14_m02r,fm_v14_m02 USING(fm_v14.has_scope(tenant_id,subject_person_id,''HEALTH_READ''))',t);
  EXECUTE format('CREATE POLICY gdec04_m02r_insert ON fm_v14.%I FOR INSERT TO fm_v14_m02r WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,''FACT_WRITE''))',t);
 END LOOP;
 FOREACH t IN ARRAY ARRAY['m10_daily_records','m10_daily_record_versions','m10_daily_record_heads','m10_device_sync_batches'] LOOP
  EXECUTE format('CREATE POLICY gdec04_m10_read ON fm_v14.%I FOR SELECT TO fm_v14_m10,fm_v14_m02,fm_v14_m04 USING(fm_v14.has_scope(tenant_id,subject_person_id,''HEALTH_READ''))',t);
 END LOOP;
 FOREACH t IN ARRAY ARRAY['m10_daily_records','m10_daily_record_versions','m10_device_sync_batches'] LOOP
  EXECUTE format('CREATE POLICY gdec04_m10_insert ON fm_v14.%I FOR INSERT TO fm_v14_m10 WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,''FACT_WRITE''))',t);
 END LOOP;
 CREATE POLICY gdec04_m10_head_insert ON fm_v14.m10_daily_record_heads FOR INSERT TO fm_v14_m10
  WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
 CREATE POLICY gdec04_m10_head_update ON fm_v14.m10_daily_record_heads FOR UPDATE TO fm_v14_m10
  USING(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'))
  WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
 CREATE POLICY gdec04_hfg_read ON fm_v14.m02_hfg_proposals FOR SELECT TO fm_v14_m02
  USING(fm_v14.has_scope(tenant_id,subject_person_id,'HEALTH_READ'));
 CREATE POLICY gdec04_hfg_insert ON fm_v14.m02_hfg_proposals FOR INSERT TO fm_v14_m02
  WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
 CREATE POLICY gdec04_evidence_read ON fm_v14.m02_fact_source_evidence FOR SELECT TO fm_v14_m02,fm_v14_m02r,fm_v14_m10
  USING(fm_v14.has_scope(tenant_id,subject_person_id,'HEALTH_READ'));
 CREATE POLICY gdec04_evidence_insert ON fm_v14.m02_fact_source_evidence FOR INSERT TO fm_v14_m02,fm_v14_m02r,fm_v14_m10
  WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
 CREATE POLICY gdec04_snapshot_read ON fm_v14.m02_fact_snapshot_manifests FOR SELECT TO fm_v14_m02,fm_v14_m04
  USING(fm_v14.has_scope(tenant_id,subject_person_id,'HEALTH_READ'));
 CREATE POLICY gdec04_snapshot_insert ON fm_v14.m02_fact_snapshot_manifests FOR INSERT TO fm_v14_m02
  WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
 CREATE POLICY gdec04_snapshot_member_read ON fm_v14.m02_fact_snapshot_members FOR SELECT TO fm_v14_m02,fm_v14_m04
  USING(tenant_id=fm_v14.ctx_tenant());
 CREATE POLICY gdec04_snapshot_member_insert ON fm_v14.m02_fact_snapshot_members FOR INSERT TO fm_v14_m02
  WITH CHECK(tenant_id=fm_v14.ctx_tenant());
 CREATE POLICY gdec04_recon_read ON fm_v14.m02_hfg_reconciliation_receipts FOR SELECT TO fm_v14_m02
  USING(fm_v14.has_scope(tenant_id,subject_person_id,'HEALTH_READ'));
 CREATE POLICY gdec04_recon_insert ON fm_v14.m02_hfg_reconciliation_receipts FOR INSERT TO fm_v14_m02
  WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
END
$policies$;

CREATE FUNCTION fm_v14.gdec04_reject_immutable_mutation() RETURNS trigger
LANGUAGE plpgsql SET search_path=pg_catalog,fm_v14 AS $$
BEGIN
 RAISE EXCEPTION USING ERRCODE='55000', MESSAGE='GDEC04_APPEND_ONLY_OBJECT';
END $$;
DO $triggers$
DECLARE t text;
BEGIN
 FOREACH t IN ARRAY ARRAY[
  'm02r_report_artifacts','m02r_report_artifact_versions','m02r_parse_runs','m02r_parse_run_events','m02r_extracted_fields',
  'm10_daily_records','m10_daily_record_versions','m10_device_sync_batches','m02_hfg_proposals',
  'm02_fact_source_evidence','m02_fact_snapshot_manifests','m02_fact_snapshot_members','m02_hfg_reconciliation_receipts'
 ] LOOP
  EXECUTE format('CREATE TRIGGER gdec04_append_only BEFORE UPDATE OR DELETE ON fm_v14.%I FOR EACH ROW EXECUTE FUNCTION fm_v14.gdec04_reject_immutable_mutation()',t);
 END LOOP;
END
$triggers$;

REVOKE ALL ON TABLE
 fm_v14.m02r_report_artifacts,fm_v14.m02r_report_artifact_versions,fm_v14.m02r_parse_runs,
 fm_v14.m02r_parse_run_events,fm_v14.m02r_extracted_fields,
 fm_v14.m10_daily_records,fm_v14.m10_daily_record_versions,fm_v14.m10_daily_record_heads,fm_v14.m10_device_sync_batches,
 fm_v14.m02_hfg_proposals,fm_v14.m02_fact_source_evidence,fm_v14.m02_fact_snapshot_manifests,
 fm_v14.m02_fact_snapshot_members,fm_v14.m02_hfg_reconciliation_receipts FROM PUBLIC;

GRANT SELECT,INSERT ON fm_v14.m02r_report_artifacts,fm_v14.m02r_report_artifact_versions,
 fm_v14.m02r_parse_runs,fm_v14.m02r_parse_run_events,fm_v14.m02r_extracted_fields TO fm_v14_m02r;
GRANT SELECT ON fm_v14.m02r_report_artifacts,fm_v14.m02r_report_artifact_versions,
 fm_v14.m02r_parse_runs,fm_v14.m02r_parse_run_events,fm_v14.m02r_extracted_fields TO fm_v14_m02;

GRANT SELECT,INSERT ON fm_v14.m10_daily_records,fm_v14.m10_daily_record_versions,
 fm_v14.m10_daily_record_heads,fm_v14.m10_device_sync_batches TO fm_v14_m10;
GRANT UPDATE(current_version_ref,current_version_no,updated_at) ON fm_v14.m10_daily_record_heads TO fm_v14_m10;
GRANT SELECT ON fm_v14.m10_daily_records,fm_v14.m10_daily_record_versions,
 fm_v14.m10_daily_record_heads,fm_v14.m10_device_sync_batches TO fm_v14_m02,fm_v14_m04;

GRANT SELECT,INSERT ON fm_v14.m02_hfg_proposals TO fm_v14_m02;
GRANT SELECT,INSERT ON fm_v14.m02_fact_source_evidence TO fm_v14_m02,fm_v14_m02r,fm_v14_m10;
GRANT SELECT,INSERT ON fm_v14.m02_fact_snapshot_manifests,fm_v14.m02_fact_snapshot_members TO fm_v14_m02;
GRANT SELECT ON fm_v14.m02_fact_snapshot_manifests,fm_v14.m02_fact_snapshot_members TO fm_v14_m04;
GRANT SELECT,INSERT ON fm_v14.m02_hfg_reconciliation_receipts TO fm_v14_m02;
),
 resolution_code text NOT NULL CHECK(resolution_code IN ('MATCHED_COMMITTED','MATCHED_NOT_COMMITTED','STILL_PROCESSING','HASH_MISMATCH','MANUAL_REVIEW','NOT_FOUND_WITHIN_RETENTION')),
 original_receipt_ref text, fact_version_ref text, event_ref text,
 checked_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 PRIMARY KEY(tenant_id,reconciliation_id),
 FOREIGN KEY(tenant_id,subject_person_id) REFERENCES fm_v14.m01_subjects(tenant_id,subject_person_id)
);

-- FORCE RLS on every candidate physical table.
DO $rls$
DECLARE t text;
BEGIN
 FOREACH t IN ARRAY ARRAY[
  'm02r_report_artifacts','m02r_report_artifact_versions','m02r_parse_runs','m02r_parse_run_events','m02r_extracted_fields',
  'm10_daily_records','m10_daily_record_versions','m10_daily_record_heads','m10_device_sync_batches',
  'm02_hfg_proposals','m02_fact_source_evidence','m02_fact_snapshot_manifests','m02_fact_snapshot_members','m02_hfg_reconciliation_receipts'
 ] LOOP
  EXECUTE format('ALTER TABLE fm_v14.%I ENABLE ROW LEVEL SECURITY',t);
  EXECUTE format('ALTER TABLE fm_v14.%I FORCE ROW LEVEL SECURITY',t);
 END LOOP;
END
$rls$;

DO $policies$
DECLARE t text;
BEGIN
 FOREACH t IN ARRAY ARRAY['m02r_report_artifacts','m02r_report_artifact_versions','m02r_parse_runs','m02r_parse_run_events','m02r_extracted_fields'] LOOP
  EXECUTE format('CREATE POLICY gdec04_m02r_read ON fm_v14.%I FOR SELECT TO fm_v14_m02r,fm_v14_m02 USING(fm_v14.has_scope(tenant_id,subject_person_id,''HEALTH_READ''))',t);
  EXECUTE format('CREATE POLICY gdec04_m02r_insert ON fm_v14.%I FOR INSERT TO fm_v14_m02r WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,''FACT_WRITE''))',t);
 END LOOP;
 FOREACH t IN ARRAY ARRAY['m10_daily_records','m10_daily_record_versions','m10_daily_record_heads','m10_device_sync_batches'] LOOP
  EXECUTE format('CREATE POLICY gdec04_m10_read ON fm_v14.%I FOR SELECT TO fm_v14_m10,fm_v14_m02,fm_v14_m04 USING(fm_v14.has_scope(tenant_id,subject_person_id,''HEALTH_READ''))',t);
 END LOOP;
 FOREACH t IN ARRAY ARRAY['m10_daily_records','m10_daily_record_versions','m10_device_sync_batches'] LOOP
  EXECUTE format('CREATE POLICY gdec04_m10_insert ON fm_v14.%I FOR INSERT TO fm_v14_m10 WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,''FACT_WRITE''))',t);
 END LOOP;
 CREATE POLICY gdec04_m10_head_insert ON fm_v14.m10_daily_record_heads FOR INSERT TO fm_v14_m10
  WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
 CREATE POLICY gdec04_m10_head_update ON fm_v14.m10_daily_record_heads FOR UPDATE TO fm_v14_m10
  USING(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'))
  WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
 CREATE POLICY gdec04_hfg_read ON fm_v14.m02_hfg_proposals FOR SELECT TO fm_v14_m02
  USING(fm_v14.has_scope(tenant_id,subject_person_id,'HEALTH_READ'));
 CREATE POLICY gdec04_hfg_insert ON fm_v14.m02_hfg_proposals FOR INSERT TO fm_v14_m02
  WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
 CREATE POLICY gdec04_evidence_read ON fm_v14.m02_fact_source_evidence FOR SELECT TO fm_v14_m02,fm_v14_m02r,fm_v14_m10
  USING(fm_v14.has_scope(tenant_id,subject_person_id,'HEALTH_READ'));
 CREATE POLICY gdec04_evidence_insert ON fm_v14.m02_fact_source_evidence FOR INSERT TO fm_v14_m02,fm_v14_m02r,fm_v14_m10
  WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
 CREATE POLICY gdec04_snapshot_read ON fm_v14.m02_fact_snapshot_manifests FOR SELECT TO fm_v14_m02,fm_v14_m04
  USING(fm_v14.has_scope(tenant_id,subject_person_id,'HEALTH_READ'));
 CREATE POLICY gdec04_snapshot_insert ON fm_v14.m02_fact_snapshot_manifests FOR INSERT TO fm_v14_m02
  WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
 CREATE POLICY gdec04_snapshot_member_read ON fm_v14.m02_fact_snapshot_members FOR SELECT TO fm_v14_m02,fm_v14_m04
  USING(fm_v14.has_scope(tenant_id,subject_person_id,'HEALTH_READ'));
 CREATE POLICY gdec04_snapshot_member_insert ON fm_v14.m02_fact_snapshot_members FOR INSERT TO fm_v14_m02
  WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
 CREATE POLICY gdec04_recon_read ON fm_v14.m02_hfg_reconciliation_receipts FOR SELECT TO fm_v14_m02
  USING(fm_v14.has_scope(tenant_id,subject_person_id,'HEALTH_READ'));
 CREATE POLICY gdec04_recon_insert ON fm_v14.m02_hfg_reconciliation_receipts FOR INSERT TO fm_v14_m02
  WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
END
$policies$;

CREATE FUNCTION fm_v14.gdec04_reject_immutable_mutation() RETURNS trigger
LANGUAGE plpgsql SET search_path=pg_catalog,fm_v14 AS $$
BEGIN
 RAISE EXCEPTION USING ERRCODE='55000', MESSAGE='GDEC04_APPEND_ONLY_OBJECT';
END $$;
DO $triggers$
DECLARE t text;
BEGIN
 FOREACH t IN ARRAY ARRAY[
  'm02r_report_artifacts','m02r_report_artifact_versions','m02r_parse_runs','m02r_parse_run_events','m02r_extracted_fields',
  'm10_daily_records','m10_daily_record_versions','m10_device_sync_batches','m02_hfg_proposals',
  'm02_fact_source_evidence','m02_fact_snapshot_manifests','m02_fact_snapshot_members','m02_hfg_reconciliation_receipts'
 ] LOOP
  EXECUTE format('CREATE TRIGGER gdec04_append_only BEFORE UPDATE OR DELETE ON fm_v14.%I FOR EACH ROW EXECUTE FUNCTION fm_v14.gdec04_reject_immutable_mutation()',t);
 END LOOP;
END
$triggers$;
REVOKE ALL ON FUNCTION fm_v14.gdec04_reject_immutable_mutation() FROM PUBLIC;

REVOKE ALL ON TABLE
 fm_v14.m02r_report_artifacts,fm_v14.m02r_report_artifact_versions,fm_v14.m02r_parse_runs,
 fm_v14.m02r_parse_run_events,fm_v14.m02r_extracted_fields,
 fm_v14.m10_daily_records,fm_v14.m10_daily_record_versions,fm_v14.m10_daily_record_heads,fm_v14.m10_device_sync_batches,
 fm_v14.m02_hfg_proposals,fm_v14.m02_fact_source_evidence,fm_v14.m02_fact_snapshot_manifests,
 fm_v14.m02_fact_snapshot_members,fm_v14.m02_hfg_reconciliation_receipts FROM PUBLIC;

GRANT SELECT,INSERT ON fm_v14.m02r_report_artifacts,fm_v14.m02r_report_artifact_versions,
 fm_v14.m02r_parse_runs,fm_v14.m02r_parse_run_events,fm_v14.m02r_extracted_fields TO fm_v14_m02r;
GRANT SELECT ON fm_v14.m02r_report_artifacts,fm_v14.m02r_report_artifact_versions,
 fm_v14.m02r_parse_runs,fm_v14.m02r_parse_run_events,fm_v14.m02r_extracted_fields TO fm_v14_m02;

GRANT SELECT,INSERT ON fm_v14.m10_daily_records,fm_v14.m10_daily_record_versions,
 fm_v14.m10_daily_record_heads,fm_v14.m10_device_sync_batches TO fm_v14_m10;
GRANT UPDATE(current_version_ref,current_version_no,updated_at) ON fm_v14.m10_daily_record_heads TO fm_v14_m10;
GRANT SELECT ON fm_v14.m10_daily_records,fm_v14.m10_daily_record_versions,
 fm_v14.m10_daily_record_heads,fm_v14.m10_device_sync_batches TO fm_v14_m02,fm_v14_m04;

GRANT SELECT,INSERT ON fm_v14.m02_hfg_proposals TO fm_v14_m02;
GRANT SELECT,INSERT ON fm_v14.m02_fact_source_evidence TO fm_v14_m02,fm_v14_m02r,fm_v14_m10;
GRANT SELECT,INSERT ON fm_v14.m02_fact_snapshot_manifests,fm_v14.m02_fact_snapshot_members TO fm_v14_m02;
GRANT SELECT ON fm_v14.m02_fact_snapshot_manifests,fm_v14.m02_fact_snapshot_members TO fm_v14_m04;
GRANT SELECT,INSERT ON fm_v14.m02_hfg_reconciliation_receipts TO fm_v14_m02;
), source_evidence_ref text,
 PRIMARY KEY(tenant_id,snapshot_id,fact_version_ref),
 FOREIGN KEY(tenant_id,snapshot_id,subject_person_id) REFERENCES fm_v14.m02_fact_snapshot_manifests(tenant_id,snapshot_id,subject_person_id)
);
CREATE TABLE fm_v14.m02_hfg_reconciliation_receipts (
 tenant_id uuid NOT NULL, subject_person_id uuid NOT NULL, reconciliation_id uuid NOT NULL,
 operation_ref text NOT NULL, idempotency_key_hash text NOT NULL CHECK(idempotency_key_hash ~ '^[0-9a-f]{64}),
 request_hash text NOT NULL CHECK(request_hash ~ '^[0-9a-f]{64}),
 resolution_code text NOT NULL CHECK(resolution_code IN ('MATCHED_COMMITTED','MATCHED_NOT_COMMITTED','STILL_PROCESSING','HASH_MISMATCH','MANUAL_REVIEW','NOT_FOUND_WITHIN_RETENTION')),
 original_receipt_ref text, fact_version_ref text, event_ref text,
 checked_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 PRIMARY KEY(tenant_id,reconciliation_id),
 FOREIGN KEY(tenant_id,subject_person_id) REFERENCES fm_v14.m01_subjects(tenant_id,subject_person_id)
);

-- FORCE RLS on every candidate physical table.
DO $rls$
DECLARE t text;
BEGIN
 FOREACH t IN ARRAY ARRAY[
  'm02r_report_artifacts','m02r_report_artifact_versions','m02r_parse_runs','m02r_parse_run_events','m02r_extracted_fields',
  'm10_daily_records','m10_daily_record_versions','m10_daily_record_heads','m10_device_sync_batches',
  'm02_hfg_proposals','m02_fact_source_evidence','m02_fact_snapshot_manifests','m02_fact_snapshot_members','m02_hfg_reconciliation_receipts'
 ] LOOP
  EXECUTE format('ALTER TABLE fm_v14.%I ENABLE ROW LEVEL SECURITY',t);
  EXECUTE format('ALTER TABLE fm_v14.%I FORCE ROW LEVEL SECURITY',t);
 END LOOP;
END
$rls$;

DO $policies$
DECLARE t text;
BEGIN
 FOREACH t IN ARRAY ARRAY['m02r_report_artifacts','m02r_report_artifact_versions','m02r_parse_runs','m02r_parse_run_events','m02r_extracted_fields'] LOOP
  EXECUTE format('CREATE POLICY gdec04_m02r_read ON fm_v14.%I FOR SELECT TO fm_v14_m02r,fm_v14_m02 USING(fm_v14.has_scope(tenant_id,subject_person_id,''HEALTH_READ''))',t);
  EXECUTE format('CREATE POLICY gdec04_m02r_insert ON fm_v14.%I FOR INSERT TO fm_v14_m02r WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,''FACT_WRITE''))',t);
 END LOOP;
 FOREACH t IN ARRAY ARRAY['m10_daily_records','m10_daily_record_versions','m10_daily_record_heads','m10_device_sync_batches'] LOOP
  EXECUTE format('CREATE POLICY gdec04_m10_read ON fm_v14.%I FOR SELECT TO fm_v14_m10,fm_v14_m02,fm_v14_m04 USING(fm_v14.has_scope(tenant_id,subject_person_id,''HEALTH_READ''))',t);
 END LOOP;
 FOREACH t IN ARRAY ARRAY['m10_daily_records','m10_daily_record_versions','m10_device_sync_batches'] LOOP
  EXECUTE format('CREATE POLICY gdec04_m10_insert ON fm_v14.%I FOR INSERT TO fm_v14_m10 WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,''FACT_WRITE''))',t);
 END LOOP;
 CREATE POLICY gdec04_m10_head_insert ON fm_v14.m10_daily_record_heads FOR INSERT TO fm_v14_m10
  WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
 CREATE POLICY gdec04_m10_head_update ON fm_v14.m10_daily_record_heads FOR UPDATE TO fm_v14_m10
  USING(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'))
  WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
 CREATE POLICY gdec04_hfg_read ON fm_v14.m02_hfg_proposals FOR SELECT TO fm_v14_m02
  USING(fm_v14.has_scope(tenant_id,subject_person_id,'HEALTH_READ'));
 CREATE POLICY gdec04_hfg_insert ON fm_v14.m02_hfg_proposals FOR INSERT TO fm_v14_m02
  WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
 CREATE POLICY gdec04_evidence_read ON fm_v14.m02_fact_source_evidence FOR SELECT TO fm_v14_m02,fm_v14_m02r,fm_v14_m10
  USING(fm_v14.has_scope(tenant_id,subject_person_id,'HEALTH_READ'));
 CREATE POLICY gdec04_evidence_insert ON fm_v14.m02_fact_source_evidence FOR INSERT TO fm_v14_m02,fm_v14_m02r,fm_v14_m10
  WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
 CREATE POLICY gdec04_snapshot_read ON fm_v14.m02_fact_snapshot_manifests FOR SELECT TO fm_v14_m02,fm_v14_m04
  USING(fm_v14.has_scope(tenant_id,subject_person_id,'HEALTH_READ'));
 CREATE POLICY gdec04_snapshot_insert ON fm_v14.m02_fact_snapshot_manifests FOR INSERT TO fm_v14_m02
  WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
 CREATE POLICY gdec04_snapshot_member_read ON fm_v14.m02_fact_snapshot_members FOR SELECT TO fm_v14_m02,fm_v14_m04
  USING(tenant_id=fm_v14.ctx_tenant());
 CREATE POLICY gdec04_snapshot_member_insert ON fm_v14.m02_fact_snapshot_members FOR INSERT TO fm_v14_m02
  WITH CHECK(tenant_id=fm_v14.ctx_tenant());
 CREATE POLICY gdec04_recon_read ON fm_v14.m02_hfg_reconciliation_receipts FOR SELECT TO fm_v14_m02
  USING(fm_v14.has_scope(tenant_id,subject_person_id,'HEALTH_READ'));
 CREATE POLICY gdec04_recon_insert ON fm_v14.m02_hfg_reconciliation_receipts FOR INSERT TO fm_v14_m02
  WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
END
$policies$;

CREATE FUNCTION fm_v14.gdec04_reject_immutable_mutation() RETURNS trigger
LANGUAGE plpgsql SET search_path=pg_catalog,fm_v14 AS $$
BEGIN
 RAISE EXCEPTION USING ERRCODE='55000', MESSAGE='GDEC04_APPEND_ONLY_OBJECT';
END $$;
DO $triggers$
DECLARE t text;
BEGIN
 FOREACH t IN ARRAY ARRAY[
  'm02r_report_artifacts','m02r_report_artifact_versions','m02r_parse_runs','m02r_parse_run_events','m02r_extracted_fields',
  'm10_daily_records','m10_daily_record_versions','m10_device_sync_batches','m02_hfg_proposals',
  'm02_fact_source_evidence','m02_fact_snapshot_manifests','m02_fact_snapshot_members','m02_hfg_reconciliation_receipts'
 ] LOOP
  EXECUTE format('CREATE TRIGGER gdec04_append_only BEFORE UPDATE OR DELETE ON fm_v14.%I FOR EACH ROW EXECUTE FUNCTION fm_v14.gdec04_reject_immutable_mutation()',t);
 END LOOP;
END
$triggers$;

REVOKE ALL ON TABLE
 fm_v14.m02r_report_artifacts,fm_v14.m02r_report_artifact_versions,fm_v14.m02r_parse_runs,
 fm_v14.m02r_parse_run_events,fm_v14.m02r_extracted_fields,
 fm_v14.m10_daily_records,fm_v14.m10_daily_record_versions,fm_v14.m10_daily_record_heads,fm_v14.m10_device_sync_batches,
 fm_v14.m02_hfg_proposals,fm_v14.m02_fact_source_evidence,fm_v14.m02_fact_snapshot_manifests,
 fm_v14.m02_fact_snapshot_members,fm_v14.m02_hfg_reconciliation_receipts FROM PUBLIC;

GRANT SELECT,INSERT ON fm_v14.m02r_report_artifacts,fm_v14.m02r_report_artifact_versions,
 fm_v14.m02r_parse_runs,fm_v14.m02r_parse_run_events,fm_v14.m02r_extracted_fields TO fm_v14_m02r;
GRANT SELECT ON fm_v14.m02r_report_artifacts,fm_v14.m02r_report_artifact_versions,
 fm_v14.m02r_parse_runs,fm_v14.m02r_parse_run_events,fm_v14.m02r_extracted_fields TO fm_v14_m02;

GRANT SELECT,INSERT ON fm_v14.m10_daily_records,fm_v14.m10_daily_record_versions,
 fm_v14.m10_daily_record_heads,fm_v14.m10_device_sync_batches TO fm_v14_m10;
GRANT UPDATE(current_version_ref,current_version_no,updated_at) ON fm_v14.m10_daily_record_heads TO fm_v14_m10;
GRANT SELECT ON fm_v14.m10_daily_records,fm_v14.m10_daily_record_versions,
 fm_v14.m10_daily_record_heads,fm_v14.m10_device_sync_batches TO fm_v14_m02,fm_v14_m04;

GRANT SELECT,INSERT ON fm_v14.m02_hfg_proposals TO fm_v14_m02;
GRANT SELECT,INSERT ON fm_v14.m02_fact_source_evidence TO fm_v14_m02,fm_v14_m02r,fm_v14_m10;
GRANT SELECT,INSERT ON fm_v14.m02_fact_snapshot_manifests,fm_v14.m02_fact_snapshot_members TO fm_v14_m02;
GRANT SELECT ON fm_v14.m02_fact_snapshot_manifests,fm_v14.m02_fact_snapshot_members TO fm_v14_m04;
GRANT SELECT,INSERT ON fm_v14.m02_hfg_reconciliation_receipts TO fm_v14_m02;
),
 request_hash text NOT NULL CHECK(request_hash~'^[0-9a-f]{64}$'),
 resolution_code text NOT NULL CHECK(resolution_code IN ('MATCHED_COMMITTED','MATCHED_NOT_COMMITTED','STILL_PROCESSING','HASH_MISMATCH','MANUAL_REVIEW','NOT_FOUND_WITHIN_RETENTION')),
 original_receipt_ref text, fact_version_ref text, event_ref text,
 checked_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 PRIMARY KEY(tenant_id,reconciliation_id),
 FOREIGN KEY(tenant_id,subject_person_id) REFERENCES fm_v14.m01_subjects(tenant_id,subject_person_id)
);

-- FORCE RLS on every candidate physical table.
DO $rls$
DECLARE t text;
BEGIN
 FOREACH t IN ARRAY ARRAY[
  'm02r_report_artifacts','m02r_report_artifact_versions','m02r_parse_runs','m02r_parse_run_events','m02r_extracted_fields',
  'm10_daily_records','m10_daily_record_versions','m10_daily_record_heads','m10_device_sync_batches',
  'm02_hfg_proposals','m02_fact_source_evidence','m02_fact_snapshot_manifests','m02_fact_snapshot_members','m02_hfg_reconciliation_receipts'
 ] LOOP
  EXECUTE format('ALTER TABLE fm_v14.%I ENABLE ROW LEVEL SECURITY',t);
  EXECUTE format('ALTER TABLE fm_v14.%I FORCE ROW LEVEL SECURITY',t);
 END LOOP;
END
$rls$;

DO $policies$
DECLARE t text;
BEGIN
 FOREACH t IN ARRAY ARRAY['m02r_report_artifacts','m02r_report_artifact_versions','m02r_parse_runs','m02r_parse_run_events','m02r_extracted_fields'] LOOP
  EXECUTE format('CREATE POLICY gdec04_m02r_read ON fm_v14.%I FOR SELECT TO fm_v14_m02r,fm_v14_m02 USING(fm_v14.has_scope(tenant_id,subject_person_id,''HEALTH_READ''))',t);
  EXECUTE format('CREATE POLICY gdec04_m02r_insert ON fm_v14.%I FOR INSERT TO fm_v14_m02r WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,''FACT_WRITE''))',t);
 END LOOP;
 FOREACH t IN ARRAY ARRAY['m10_daily_records','m10_daily_record_versions','m10_daily_record_heads','m10_device_sync_batches'] LOOP
  EXECUTE format('CREATE POLICY gdec04_m10_read ON fm_v14.%I FOR SELECT TO fm_v14_m10,fm_v14_m02,fm_v14_m04 USING(fm_v14.has_scope(tenant_id,subject_person_id,''HEALTH_READ''))',t);
 END LOOP;
 FOREACH t IN ARRAY ARRAY['m10_daily_records','m10_daily_record_versions','m10_device_sync_batches'] LOOP
  EXECUTE format('CREATE POLICY gdec04_m10_insert ON fm_v14.%I FOR INSERT TO fm_v14_m10 WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,''FACT_WRITE''))',t);
 END LOOP;
 CREATE POLICY gdec04_m10_head_insert ON fm_v14.m10_daily_record_heads FOR INSERT TO fm_v14_m10
  WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
 CREATE POLICY gdec04_m10_head_update ON fm_v14.m10_daily_record_heads FOR UPDATE TO fm_v14_m10
  USING(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'))
  WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
 CREATE POLICY gdec04_hfg_read ON fm_v14.m02_hfg_proposals FOR SELECT TO fm_v14_m02
  USING(fm_v14.has_scope(tenant_id,subject_person_id,'HEALTH_READ'));
 CREATE POLICY gdec04_hfg_insert ON fm_v14.m02_hfg_proposals FOR INSERT TO fm_v14_m02
  WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
 CREATE POLICY gdec04_evidence_read ON fm_v14.m02_fact_source_evidence FOR SELECT TO fm_v14_m02,fm_v14_m02r,fm_v14_m10
  USING(fm_v14.has_scope(tenant_id,subject_person_id,'HEALTH_READ'));
 CREATE POLICY gdec04_evidence_insert ON fm_v14.m02_fact_source_evidence FOR INSERT TO fm_v14_m02,fm_v14_m02r,fm_v14_m10
  WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
 CREATE POLICY gdec04_snapshot_read ON fm_v14.m02_fact_snapshot_manifests FOR SELECT TO fm_v14_m02,fm_v14_m04
  USING(fm_v14.has_scope(tenant_id,subject_person_id,'HEALTH_READ'));
 CREATE POLICY gdec04_snapshot_insert ON fm_v14.m02_fact_snapshot_manifests FOR INSERT TO fm_v14_m02
  WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
 CREATE POLICY gdec04_snapshot_member_read ON fm_v14.m02_fact_snapshot_members FOR SELECT TO fm_v14_m02,fm_v14_m04
  USING(tenant_id=fm_v14.ctx_tenant());
 CREATE POLICY gdec04_snapshot_member_insert ON fm_v14.m02_fact_snapshot_members FOR INSERT TO fm_v14_m02
  WITH CHECK(tenant_id=fm_v14.ctx_tenant());
 CREATE POLICY gdec04_recon_read ON fm_v14.m02_hfg_reconciliation_receipts FOR SELECT TO fm_v14_m02
  USING(fm_v14.has_scope(tenant_id,subject_person_id,'HEALTH_READ'));
 CREATE POLICY gdec04_recon_insert ON fm_v14.m02_hfg_reconciliation_receipts FOR INSERT TO fm_v14_m02
  WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
END
$policies$;

CREATE FUNCTION fm_v14.gdec04_reject_immutable_mutation() RETURNS trigger
LANGUAGE plpgsql SET search_path=pg_catalog,fm_v14 AS $$
BEGIN
 RAISE EXCEPTION USING ERRCODE='55000', MESSAGE='GDEC04_APPEND_ONLY_OBJECT';
END $$;
DO $triggers$
DECLARE t text;
BEGIN
 FOREACH t IN ARRAY ARRAY[
  'm02r_report_artifacts','m02r_report_artifact_versions','m02r_parse_runs','m02r_parse_run_events','m02r_extracted_fields',
  'm10_daily_records','m10_daily_record_versions','m10_device_sync_batches','m02_hfg_proposals',
  'm02_fact_source_evidence','m02_fact_snapshot_manifests','m02_fact_snapshot_members','m02_hfg_reconciliation_receipts'
 ] LOOP
  EXECUTE format('CREATE TRIGGER gdec04_append_only BEFORE UPDATE OR DELETE ON fm_v14.%I FOR EACH ROW EXECUTE FUNCTION fm_v14.gdec04_reject_immutable_mutation()',t);
 END LOOP;
END
$triggers$;

REVOKE ALL ON TABLE
 fm_v14.m02r_report_artifacts,fm_v14.m02r_report_artifact_versions,fm_v14.m02r_parse_runs,
 fm_v14.m02r_parse_run_events,fm_v14.m02r_extracted_fields,
 fm_v14.m10_daily_records,fm_v14.m10_daily_record_versions,fm_v14.m10_daily_record_heads,fm_v14.m10_device_sync_batches,
 fm_v14.m02_hfg_proposals,fm_v14.m02_fact_source_evidence,fm_v14.m02_fact_snapshot_manifests,
 fm_v14.m02_fact_snapshot_members,fm_v14.m02_hfg_reconciliation_receipts FROM PUBLIC;

GRANT SELECT,INSERT ON fm_v14.m02r_report_artifacts,fm_v14.m02r_report_artifact_versions,
 fm_v14.m02r_parse_runs,fm_v14.m02r_parse_run_events,fm_v14.m02r_extracted_fields TO fm_v14_m02r;
GRANT SELECT ON fm_v14.m02r_report_artifacts,fm_v14.m02r_report_artifact_versions,
 fm_v14.m02r_parse_runs,fm_v14.m02r_parse_run_events,fm_v14.m02r_extracted_fields TO fm_v14_m02;

GRANT SELECT,INSERT ON fm_v14.m10_daily_records,fm_v14.m10_daily_record_versions,
 fm_v14.m10_daily_record_heads,fm_v14.m10_device_sync_batches TO fm_v14_m10;
GRANT UPDATE(current_version_ref,current_version_no,updated_at) ON fm_v14.m10_daily_record_heads TO fm_v14_m10;
GRANT SELECT ON fm_v14.m10_daily_records,fm_v14.m10_daily_record_versions,
 fm_v14.m10_daily_record_heads,fm_v14.m10_device_sync_batches TO fm_v14_m02,fm_v14_m04;

GRANT SELECT,INSERT ON fm_v14.m02_hfg_proposals TO fm_v14_m02;
GRANT SELECT,INSERT ON fm_v14.m02_fact_source_evidence TO fm_v14_m02,fm_v14_m02r,fm_v14_m10;
GRANT SELECT,INSERT ON fm_v14.m02_fact_snapshot_manifests,fm_v14.m02_fact_snapshot_members TO fm_v14_m02;
GRANT SELECT ON fm_v14.m02_fact_snapshot_manifests,fm_v14.m02_fact_snapshot_members TO fm_v14_m04;
GRANT SELECT,INSERT ON fm_v14.m02_hfg_reconciliation_receipts TO fm_v14_m02;
),
 resolution_code text NOT NULL CHECK(resolution_code IN ('MATCHED_COMMITTED','MATCHED_NOT_COMMITTED','STILL_PROCESSING','HASH_MISMATCH','MANUAL_REVIEW','NOT_FOUND_WITHIN_RETENTION')),
 original_receipt_ref text, fact_version_ref text, event_ref text,
 checked_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 PRIMARY KEY(tenant_id,reconciliation_id),
 FOREIGN KEY(tenant_id,subject_person_id) REFERENCES fm_v14.m01_subjects(tenant_id,subject_person_id)
);

-- FORCE RLS on every candidate physical table.
DO $rls$
DECLARE t text;
BEGIN
 FOREACH t IN ARRAY ARRAY[
  'm02r_report_artifacts','m02r_report_artifact_versions','m02r_parse_runs','m02r_parse_run_events','m02r_extracted_fields',
  'm10_daily_records','m10_daily_record_versions','m10_daily_record_heads','m10_device_sync_batches',
  'm02_hfg_proposals','m02_fact_source_evidence','m02_fact_snapshot_manifests','m02_fact_snapshot_members','m02_hfg_reconciliation_receipts'
 ] LOOP
  EXECUTE format('ALTER TABLE fm_v14.%I ENABLE ROW LEVEL SECURITY',t);
  EXECUTE format('ALTER TABLE fm_v14.%I FORCE ROW LEVEL SECURITY',t);
 END LOOP;
END
$rls$;

DO $policies$
DECLARE t text;
BEGIN
 FOREACH t IN ARRAY ARRAY['m02r_report_artifacts','m02r_report_artifact_versions','m02r_parse_runs','m02r_parse_run_events','m02r_extracted_fields'] LOOP
  EXECUTE format('CREATE POLICY gdec04_m02r_read ON fm_v14.%I FOR SELECT TO fm_v14_m02r,fm_v14_m02 USING(fm_v14.has_scope(tenant_id,subject_person_id,''HEALTH_READ''))',t);
  EXECUTE format('CREATE POLICY gdec04_m02r_insert ON fm_v14.%I FOR INSERT TO fm_v14_m02r WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,''FACT_WRITE''))',t);
 END LOOP;
 FOREACH t IN ARRAY ARRAY['m10_daily_records','m10_daily_record_versions','m10_daily_record_heads','m10_device_sync_batches'] LOOP
  EXECUTE format('CREATE POLICY gdec04_m10_read ON fm_v14.%I FOR SELECT TO fm_v14_m10,fm_v14_m02,fm_v14_m04 USING(fm_v14.has_scope(tenant_id,subject_person_id,''HEALTH_READ''))',t);
 END LOOP;
 FOREACH t IN ARRAY ARRAY['m10_daily_records','m10_daily_record_versions','m10_device_sync_batches'] LOOP
  EXECUTE format('CREATE POLICY gdec04_m10_insert ON fm_v14.%I FOR INSERT TO fm_v14_m10 WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,''FACT_WRITE''))',t);
 END LOOP;
 CREATE POLICY gdec04_m10_head_insert ON fm_v14.m10_daily_record_heads FOR INSERT TO fm_v14_m10
  WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
 CREATE POLICY gdec04_m10_head_update ON fm_v14.m10_daily_record_heads FOR UPDATE TO fm_v14_m10
  USING(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'))
  WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
 CREATE POLICY gdec04_hfg_read ON fm_v14.m02_hfg_proposals FOR SELECT TO fm_v14_m02
  USING(fm_v14.has_scope(tenant_id,subject_person_id,'HEALTH_READ'));
 CREATE POLICY gdec04_hfg_insert ON fm_v14.m02_hfg_proposals FOR INSERT TO fm_v14_m02
  WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
 CREATE POLICY gdec04_evidence_read ON fm_v14.m02_fact_source_evidence FOR SELECT TO fm_v14_m02,fm_v14_m02r,fm_v14_m10
  USING(fm_v14.has_scope(tenant_id,subject_person_id,'HEALTH_READ'));
 CREATE POLICY gdec04_evidence_insert ON fm_v14.m02_fact_source_evidence FOR INSERT TO fm_v14_m02,fm_v14_m02r,fm_v14_m10
  WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
 CREATE POLICY gdec04_snapshot_read ON fm_v14.m02_fact_snapshot_manifests FOR SELECT TO fm_v14_m02,fm_v14_m04
  USING(fm_v14.has_scope(tenant_id,subject_person_id,'HEALTH_READ'));
 CREATE POLICY gdec04_snapshot_insert ON fm_v14.m02_fact_snapshot_manifests FOR INSERT TO fm_v14_m02
  WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
 CREATE POLICY gdec04_snapshot_member_read ON fm_v14.m02_fact_snapshot_members FOR SELECT TO fm_v14_m02,fm_v14_m04
  USING(tenant_id=fm_v14.ctx_tenant());
 CREATE POLICY gdec04_snapshot_member_insert ON fm_v14.m02_fact_snapshot_members FOR INSERT TO fm_v14_m02
  WITH CHECK(tenant_id=fm_v14.ctx_tenant());
 CREATE POLICY gdec04_recon_read ON fm_v14.m02_hfg_reconciliation_receipts FOR SELECT TO fm_v14_m02
  USING(fm_v14.has_scope(tenant_id,subject_person_id,'HEALTH_READ'));
 CREATE POLICY gdec04_recon_insert ON fm_v14.m02_hfg_reconciliation_receipts FOR INSERT TO fm_v14_m02
  WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
END
$policies$;

CREATE FUNCTION fm_v14.gdec04_reject_immutable_mutation() RETURNS trigger
LANGUAGE plpgsql SET search_path=pg_catalog,fm_v14 AS $$
BEGIN
 RAISE EXCEPTION USING ERRCODE='55000', MESSAGE='GDEC04_APPEND_ONLY_OBJECT';
END $$;
DO $triggers$
DECLARE t text;
BEGIN
 FOREACH t IN ARRAY ARRAY[
  'm02r_report_artifacts','m02r_report_artifact_versions','m02r_parse_runs','m02r_parse_run_events','m02r_extracted_fields',
  'm10_daily_records','m10_daily_record_versions','m10_device_sync_batches','m02_hfg_proposals',
  'm02_fact_source_evidence','m02_fact_snapshot_manifests','m02_fact_snapshot_members','m02_hfg_reconciliation_receipts'
 ] LOOP
  EXECUTE format('CREATE TRIGGER gdec04_append_only BEFORE UPDATE OR DELETE ON fm_v14.%I FOR EACH ROW EXECUTE FUNCTION fm_v14.gdec04_reject_immutable_mutation()',t);
 END LOOP;
END
$triggers$;

REVOKE ALL ON TABLE
 fm_v14.m02r_report_artifacts,fm_v14.m02r_report_artifact_versions,fm_v14.m02r_parse_runs,
 fm_v14.m02r_parse_run_events,fm_v14.m02r_extracted_fields,
 fm_v14.m10_daily_records,fm_v14.m10_daily_record_versions,fm_v14.m10_daily_record_heads,fm_v14.m10_device_sync_batches,
 fm_v14.m02_hfg_proposals,fm_v14.m02_fact_source_evidence,fm_v14.m02_fact_snapshot_manifests,
 fm_v14.m02_fact_snapshot_members,fm_v14.m02_hfg_reconciliation_receipts FROM PUBLIC;

GRANT SELECT,INSERT ON fm_v14.m02r_report_artifacts,fm_v14.m02r_report_artifact_versions,
 fm_v14.m02r_parse_runs,fm_v14.m02r_parse_run_events,fm_v14.m02r_extracted_fields TO fm_v14_m02r;
GRANT SELECT ON fm_v14.m02r_report_artifacts,fm_v14.m02r_report_artifact_versions,
 fm_v14.m02r_parse_runs,fm_v14.m02r_parse_run_events,fm_v14.m02r_extracted_fields TO fm_v14_m02;

GRANT SELECT,INSERT ON fm_v14.m10_daily_records,fm_v14.m10_daily_record_versions,
 fm_v14.m10_daily_record_heads,fm_v14.m10_device_sync_batches TO fm_v14_m10;
GRANT UPDATE(current_version_ref,current_version_no,updated_at) ON fm_v14.m10_daily_record_heads TO fm_v14_m10;
GRANT SELECT ON fm_v14.m10_daily_records,fm_v14.m10_daily_record_versions,
 fm_v14.m10_daily_record_heads,fm_v14.m10_device_sync_batches TO fm_v14_m02,fm_v14_m04;

GRANT SELECT,INSERT ON fm_v14.m02_hfg_proposals TO fm_v14_m02;
GRANT SELECT,INSERT ON fm_v14.m02_fact_source_evidence TO fm_v14_m02,fm_v14_m02r,fm_v14_m10;
GRANT SELECT,INSERT ON fm_v14.m02_fact_snapshot_manifests,fm_v14.m02_fact_snapshot_members TO fm_v14_m02;
GRANT SELECT ON fm_v14.m02_fact_snapshot_manifests,fm_v14.m02_fact_snapshot_members TO fm_v14_m04;
GRANT SELECT,INSERT ON fm_v14.m02_hfg_reconciliation_receipts TO fm_v14_m02;
),
 request_hash text NOT NULL CHECK(request_hash ~ '^[0-9a-f]{64}),
 resolution_code text NOT NULL CHECK(resolution_code IN ('MATCHED_COMMITTED','MATCHED_NOT_COMMITTED','STILL_PROCESSING','HASH_MISMATCH','MANUAL_REVIEW','NOT_FOUND_WITHIN_RETENTION')),
 original_receipt_ref text, fact_version_ref text, event_ref text,
 checked_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 PRIMARY KEY(tenant_id,reconciliation_id),
 FOREIGN KEY(tenant_id,subject_person_id) REFERENCES fm_v14.m01_subjects(tenant_id,subject_person_id)
);

-- FORCE RLS on every candidate physical table.
DO $rls$
DECLARE t text;
BEGIN
 FOREACH t IN ARRAY ARRAY[
  'm02r_report_artifacts','m02r_report_artifact_versions','m02r_parse_runs','m02r_parse_run_events','m02r_extracted_fields',
  'm10_daily_records','m10_daily_record_versions','m10_daily_record_heads','m10_device_sync_batches',
  'm02_hfg_proposals','m02_fact_source_evidence','m02_fact_snapshot_manifests','m02_fact_snapshot_members','m02_hfg_reconciliation_receipts'
 ] LOOP
  EXECUTE format('ALTER TABLE fm_v14.%I ENABLE ROW LEVEL SECURITY',t);
  EXECUTE format('ALTER TABLE fm_v14.%I FORCE ROW LEVEL SECURITY',t);
 END LOOP;
END
$rls$;

DO $policies$
DECLARE t text;
BEGIN
 FOREACH t IN ARRAY ARRAY['m02r_report_artifacts','m02r_report_artifact_versions','m02r_parse_runs','m02r_parse_run_events','m02r_extracted_fields'] LOOP
  EXECUTE format('CREATE POLICY gdec04_m02r_read ON fm_v14.%I FOR SELECT TO fm_v14_m02r,fm_v14_m02 USING(fm_v14.has_scope(tenant_id,subject_person_id,''HEALTH_READ''))',t);
  EXECUTE format('CREATE POLICY gdec04_m02r_insert ON fm_v14.%I FOR INSERT TO fm_v14_m02r WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,''FACT_WRITE''))',t);
 END LOOP;
 FOREACH t IN ARRAY ARRAY['m10_daily_records','m10_daily_record_versions','m10_daily_record_heads','m10_device_sync_batches'] LOOP
  EXECUTE format('CREATE POLICY gdec04_m10_read ON fm_v14.%I FOR SELECT TO fm_v14_m10,fm_v14_m02,fm_v14_m04 USING(fm_v14.has_scope(tenant_id,subject_person_id,''HEALTH_READ''))',t);
 END LOOP;
 FOREACH t IN ARRAY ARRAY['m10_daily_records','m10_daily_record_versions','m10_device_sync_batches'] LOOP
  EXECUTE format('CREATE POLICY gdec04_m10_insert ON fm_v14.%I FOR INSERT TO fm_v14_m10 WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,''FACT_WRITE''))',t);
 END LOOP;
 CREATE POLICY gdec04_m10_head_insert ON fm_v14.m10_daily_record_heads FOR INSERT TO fm_v14_m10
  WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
 CREATE POLICY gdec04_m10_head_update ON fm_v14.m10_daily_record_heads FOR UPDATE TO fm_v14_m10
  USING(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'))
  WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
 CREATE POLICY gdec04_hfg_read ON fm_v14.m02_hfg_proposals FOR SELECT TO fm_v14_m02
  USING(fm_v14.has_scope(tenant_id,subject_person_id,'HEALTH_READ'));
 CREATE POLICY gdec04_hfg_insert ON fm_v14.m02_hfg_proposals FOR INSERT TO fm_v14_m02
  WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
 CREATE POLICY gdec04_evidence_read ON fm_v14.m02_fact_source_evidence FOR SELECT TO fm_v14_m02,fm_v14_m02r,fm_v14_m10
  USING(fm_v14.has_scope(tenant_id,subject_person_id,'HEALTH_READ'));
 CREATE POLICY gdec04_evidence_insert ON fm_v14.m02_fact_source_evidence FOR INSERT TO fm_v14_m02,fm_v14_m02r,fm_v14_m10
  WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
 CREATE POLICY gdec04_snapshot_read ON fm_v14.m02_fact_snapshot_manifests FOR SELECT TO fm_v14_m02,fm_v14_m04
  USING(fm_v14.has_scope(tenant_id,subject_person_id,'HEALTH_READ'));
 CREATE POLICY gdec04_snapshot_insert ON fm_v14.m02_fact_snapshot_manifests FOR INSERT TO fm_v14_m02
  WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
 CREATE POLICY gdec04_snapshot_member_read ON fm_v14.m02_fact_snapshot_members FOR SELECT TO fm_v14_m02,fm_v14_m04
  USING(tenant_id=fm_v14.ctx_tenant());
 CREATE POLICY gdec04_snapshot_member_insert ON fm_v14.m02_fact_snapshot_members FOR INSERT TO fm_v14_m02
  WITH CHECK(tenant_id=fm_v14.ctx_tenant());
 CREATE POLICY gdec04_recon_read ON fm_v14.m02_hfg_reconciliation_receipts FOR SELECT TO fm_v14_m02
  USING(fm_v14.has_scope(tenant_id,subject_person_id,'HEALTH_READ'));
 CREATE POLICY gdec04_recon_insert ON fm_v14.m02_hfg_reconciliation_receipts FOR INSERT TO fm_v14_m02
  WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
END
$policies$;

CREATE FUNCTION fm_v14.gdec04_reject_immutable_mutation() RETURNS trigger
LANGUAGE plpgsql SET search_path=pg_catalog,fm_v14 AS $$
BEGIN
 RAISE EXCEPTION USING ERRCODE='55000', MESSAGE='GDEC04_APPEND_ONLY_OBJECT';
END $$;
DO $triggers$
DECLARE t text;
BEGIN
 FOREACH t IN ARRAY ARRAY[
  'm02r_report_artifacts','m02r_report_artifact_versions','m02r_parse_runs','m02r_parse_run_events','m02r_extracted_fields',
  'm10_daily_records','m10_daily_record_versions','m10_device_sync_batches','m02_hfg_proposals',
  'm02_fact_source_evidence','m02_fact_snapshot_manifests','m02_fact_snapshot_members','m02_hfg_reconciliation_receipts'
 ] LOOP
  EXECUTE format('CREATE TRIGGER gdec04_append_only BEFORE UPDATE OR DELETE ON fm_v14.%I FOR EACH ROW EXECUTE FUNCTION fm_v14.gdec04_reject_immutable_mutation()',t);
 END LOOP;
END
$triggers$;

REVOKE ALL ON TABLE
 fm_v14.m02r_report_artifacts,fm_v14.m02r_report_artifact_versions,fm_v14.m02r_parse_runs,
 fm_v14.m02r_parse_run_events,fm_v14.m02r_extracted_fields,
 fm_v14.m10_daily_records,fm_v14.m10_daily_record_versions,fm_v14.m10_daily_record_heads,fm_v14.m10_device_sync_batches,
 fm_v14.m02_hfg_proposals,fm_v14.m02_fact_source_evidence,fm_v14.m02_fact_snapshot_manifests,
 fm_v14.m02_fact_snapshot_members,fm_v14.m02_hfg_reconciliation_receipts FROM PUBLIC;

GRANT SELECT,INSERT ON fm_v14.m02r_report_artifacts,fm_v14.m02r_report_artifact_versions,
 fm_v14.m02r_parse_runs,fm_v14.m02r_parse_run_events,fm_v14.m02r_extracted_fields TO fm_v14_m02r;
GRANT SELECT ON fm_v14.m02r_report_artifacts,fm_v14.m02r_report_artifact_versions,
 fm_v14.m02r_parse_runs,fm_v14.m02r_parse_run_events,fm_v14.m02r_extracted_fields TO fm_v14_m02;

GRANT SELECT,INSERT ON fm_v14.m10_daily_records,fm_v14.m10_daily_record_versions,
 fm_v14.m10_daily_record_heads,fm_v14.m10_device_sync_batches TO fm_v14_m10;
GRANT UPDATE(current_version_ref,current_version_no,updated_at) ON fm_v14.m10_daily_record_heads TO fm_v14_m10;
GRANT SELECT ON fm_v14.m10_daily_records,fm_v14.m10_daily_record_versions,
 fm_v14.m10_daily_record_heads,fm_v14.m10_device_sync_batches TO fm_v14_m02,fm_v14_m04;

GRANT SELECT,INSERT ON fm_v14.m02_hfg_proposals TO fm_v14_m02;
GRANT SELECT,INSERT ON fm_v14.m02_fact_source_evidence TO fm_v14_m02,fm_v14_m02r,fm_v14_m10;
GRANT SELECT,INSERT ON fm_v14.m02_fact_snapshot_manifests,fm_v14.m02_fact_snapshot_members TO fm_v14_m02;
GRANT SELECT ON fm_v14.m02_fact_snapshot_manifests,fm_v14.m02_fact_snapshot_members TO fm_v14_m04;
GRANT SELECT,INSERT ON fm_v14.m02_hfg_reconciliation_receipts TO fm_v14_m02;
),
 resolution_code text NOT NULL CHECK(resolution_code IN ('MATCHED_COMMITTED','MATCHED_NOT_COMMITTED','STILL_PROCESSING','HASH_MISMATCH','MANUAL_REVIEW','NOT_FOUND_WITHIN_RETENTION')),
 original_receipt_ref text, fact_version_ref text, event_ref text,
 checked_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 PRIMARY KEY(tenant_id,reconciliation_id),
 FOREIGN KEY(tenant_id,subject_person_id) REFERENCES fm_v14.m01_subjects(tenant_id,subject_person_id)
);

-- FORCE RLS on every candidate physical table.
DO $rls$
DECLARE t text;
BEGIN
 FOREACH t IN ARRAY ARRAY[
  'm02r_report_artifacts','m02r_report_artifact_versions','m02r_parse_runs','m02r_parse_run_events','m02r_extracted_fields',
  'm10_daily_records','m10_daily_record_versions','m10_daily_record_heads','m10_device_sync_batches',
  'm02_hfg_proposals','m02_fact_source_evidence','m02_fact_snapshot_manifests','m02_fact_snapshot_members','m02_hfg_reconciliation_receipts'
 ] LOOP
  EXECUTE format('ALTER TABLE fm_v14.%I ENABLE ROW LEVEL SECURITY',t);
  EXECUTE format('ALTER TABLE fm_v14.%I FORCE ROW LEVEL SECURITY',t);
 END LOOP;
END
$rls$;

DO $policies$
DECLARE t text;
BEGIN
 FOREACH t IN ARRAY ARRAY['m02r_report_artifacts','m02r_report_artifact_versions','m02r_parse_runs','m02r_parse_run_events','m02r_extracted_fields'] LOOP
  EXECUTE format('CREATE POLICY gdec04_m02r_read ON fm_v14.%I FOR SELECT TO fm_v14_m02r,fm_v14_m02 USING(fm_v14.has_scope(tenant_id,subject_person_id,''HEALTH_READ''))',t);
  EXECUTE format('CREATE POLICY gdec04_m02r_insert ON fm_v14.%I FOR INSERT TO fm_v14_m02r WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,''FACT_WRITE''))',t);
 END LOOP;
 FOREACH t IN ARRAY ARRAY['m10_daily_records','m10_daily_record_versions','m10_daily_record_heads','m10_device_sync_batches'] LOOP
  EXECUTE format('CREATE POLICY gdec04_m10_read ON fm_v14.%I FOR SELECT TO fm_v14_m10,fm_v14_m02,fm_v14_m04 USING(fm_v14.has_scope(tenant_id,subject_person_id,''HEALTH_READ''))',t);
 END LOOP;
 FOREACH t IN ARRAY ARRAY['m10_daily_records','m10_daily_record_versions','m10_device_sync_batches'] LOOP
  EXECUTE format('CREATE POLICY gdec04_m10_insert ON fm_v14.%I FOR INSERT TO fm_v14_m10 WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,''FACT_WRITE''))',t);
 END LOOP;
 CREATE POLICY gdec04_m10_head_insert ON fm_v14.m10_daily_record_heads FOR INSERT TO fm_v14_m10
  WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
 CREATE POLICY gdec04_m10_head_update ON fm_v14.m10_daily_record_heads FOR UPDATE TO fm_v14_m10
  USING(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'))
  WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
 CREATE POLICY gdec04_hfg_read ON fm_v14.m02_hfg_proposals FOR SELECT TO fm_v14_m02
  USING(fm_v14.has_scope(tenant_id,subject_person_id,'HEALTH_READ'));
 CREATE POLICY gdec04_hfg_insert ON fm_v14.m02_hfg_proposals FOR INSERT TO fm_v14_m02
  WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
 CREATE POLICY gdec04_evidence_read ON fm_v14.m02_fact_source_evidence FOR SELECT TO fm_v14_m02,fm_v14_m02r,fm_v14_m10
  USING(fm_v14.has_scope(tenant_id,subject_person_id,'HEALTH_READ'));
 CREATE POLICY gdec04_evidence_insert ON fm_v14.m02_fact_source_evidence FOR INSERT TO fm_v14_m02,fm_v14_m02r,fm_v14_m10
  WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
 CREATE POLICY gdec04_snapshot_read ON fm_v14.m02_fact_snapshot_manifests FOR SELECT TO fm_v14_m02,fm_v14_m04
  USING(fm_v14.has_scope(tenant_id,subject_person_id,'HEALTH_READ'));
 CREATE POLICY gdec04_snapshot_insert ON fm_v14.m02_fact_snapshot_manifests FOR INSERT TO fm_v14_m02
  WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
 CREATE POLICY gdec04_snapshot_member_read ON fm_v14.m02_fact_snapshot_members FOR SELECT TO fm_v14_m02,fm_v14_m04
  USING(tenant_id=fm_v14.ctx_tenant());
 CREATE POLICY gdec04_snapshot_member_insert ON fm_v14.m02_fact_snapshot_members FOR INSERT TO fm_v14_m02
  WITH CHECK(tenant_id=fm_v14.ctx_tenant());
 CREATE POLICY gdec04_recon_read ON fm_v14.m02_hfg_reconciliation_receipts FOR SELECT TO fm_v14_m02
  USING(fm_v14.has_scope(tenant_id,subject_person_id,'HEALTH_READ'));
 CREATE POLICY gdec04_recon_insert ON fm_v14.m02_hfg_reconciliation_receipts FOR INSERT TO fm_v14_m02
  WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
END
$policies$;

CREATE FUNCTION fm_v14.gdec04_reject_immutable_mutation() RETURNS trigger
LANGUAGE plpgsql SET search_path=pg_catalog,fm_v14 AS $$
BEGIN
 RAISE EXCEPTION USING ERRCODE='55000', MESSAGE='GDEC04_APPEND_ONLY_OBJECT';
END $$;
DO $triggers$
DECLARE t text;
BEGIN
 FOREACH t IN ARRAY ARRAY[
  'm02r_report_artifacts','m02r_report_artifact_versions','m02r_parse_runs','m02r_parse_run_events','m02r_extracted_fields',
  'm10_daily_records','m10_daily_record_versions','m10_device_sync_batches','m02_hfg_proposals',
  'm02_fact_source_evidence','m02_fact_snapshot_manifests','m02_fact_snapshot_members','m02_hfg_reconciliation_receipts'
 ] LOOP
  EXECUTE format('CREATE TRIGGER gdec04_append_only BEFORE UPDATE OR DELETE ON fm_v14.%I FOR EACH ROW EXECUTE FUNCTION fm_v14.gdec04_reject_immutable_mutation()',t);
 END LOOP;
END
$triggers$;

REVOKE ALL ON TABLE
 fm_v14.m02r_report_artifacts,fm_v14.m02r_report_artifact_versions,fm_v14.m02r_parse_runs,
 fm_v14.m02r_parse_run_events,fm_v14.m02r_extracted_fields,
 fm_v14.m10_daily_records,fm_v14.m10_daily_record_versions,fm_v14.m10_daily_record_heads,fm_v14.m10_device_sync_batches,
 fm_v14.m02_hfg_proposals,fm_v14.m02_fact_source_evidence,fm_v14.m02_fact_snapshot_manifests,
 fm_v14.m02_fact_snapshot_members,fm_v14.m02_hfg_reconciliation_receipts FROM PUBLIC;

GRANT SELECT,INSERT ON fm_v14.m02r_report_artifacts,fm_v14.m02r_report_artifact_versions,
 fm_v14.m02r_parse_runs,fm_v14.m02r_parse_run_events,fm_v14.m02r_extracted_fields TO fm_v14_m02r;
GRANT SELECT ON fm_v14.m02r_report_artifacts,fm_v14.m02r_report_artifact_versions,
 fm_v14.m02r_parse_runs,fm_v14.m02r_parse_run_events,fm_v14.m02r_extracted_fields TO fm_v14_m02;

GRANT SELECT,INSERT ON fm_v14.m10_daily_records,fm_v14.m10_daily_record_versions,
 fm_v14.m10_daily_record_heads,fm_v14.m10_device_sync_batches TO fm_v14_m10;
GRANT UPDATE(current_version_ref,current_version_no,updated_at) ON fm_v14.m10_daily_record_heads TO fm_v14_m10;
GRANT SELECT ON fm_v14.m10_daily_records,fm_v14.m10_daily_record_versions,
 fm_v14.m10_daily_record_heads,fm_v14.m10_device_sync_batches TO fm_v14_m02,fm_v14_m04;

GRANT SELECT,INSERT ON fm_v14.m02_hfg_proposals TO fm_v14_m02;
GRANT SELECT,INSERT ON fm_v14.m02_fact_source_evidence TO fm_v14_m02,fm_v14_m02r,fm_v14_m10;
GRANT SELECT,INSERT ON fm_v14.m02_fact_snapshot_manifests,fm_v14.m02_fact_snapshot_members TO fm_v14_m02;
GRANT SELECT ON fm_v14.m02_fact_snapshot_manifests,fm_v14.m02_fact_snapshot_members TO fm_v14_m04;
GRANT SELECT,INSERT ON fm_v14.m02_hfg_reconciliation_receipts TO fm_v14_m02;
