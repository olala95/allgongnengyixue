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
 sha256 text NOT NULL CHECK(sha256 ~ '^[0-9a-f]{64}$'),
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
 input_hash text NOT NULL CHECK(input_hash ~ '^[0-9a-f]{64}$'),
 output_hash text CHECK(output_hash IS NULL OR output_hash ~ '^[0-9a-f]{64}$'),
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
 FOREIGN KEY(tenant_id,subject_person_id,parse_run_id) REFERENCES fm_v14.m02r_parse_runs(tenant_id,subject_person_id,parse_run_id)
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
 record_type text NOT NULL CHECK(record_type IN ('FOOD_INTAKE','HYDRATION','SYMPTOM','SLEEP','ACTIVITY','VITAL_MEASUREMENT','MEDICATION_STATEMENT','ALLERGY_STATEMENT','HEALTH_HISTORY_STATEMENT','PREFERENCE_STATEMENT','GOAL_INTENT', 'DIARY_ENTRY')),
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
 idempotency_key text NOT NULL, request_hash text NOT NULL CHECK(request_hash ~ '^[0-9a-f]{64}$'),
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
 batch_ref text NOT NULL, batch_version integer NOT NULL DEFAULT 1 CHECK(batch_version>0),
 payload_hash text NOT NULL CHECK(payload_hash ~ '^[0-9a-f]{64}$'),
 cursor_before text, cursor_after text,
 sample_window_start timestamptz, sample_window_end timestamptz,
 expected_count integer NOT NULL DEFAULT 0 CHECK(expected_count>=0),
 received_count integer NOT NULL DEFAULT 0 CHECK(received_count>=0),
 duplicate_count integer NOT NULL DEFAULT 0 CHECK(duplicate_count>=0),
 device_release_ref text, telemetry_batch_receipt_ref text,
 sync_state text NOT NULL CHECK(sync_state IN ('RECEIVED','VALIDATING','WAITING_TELEMETRY','COMPLETED','PARTIAL','CONFLICT','NEEDS_REVIEW','FAILED')),
 reason_code text, received_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 PRIMARY KEY(tenant_id,subject_person_id,device_ref,batch_ref),
 FOREIGN KEY(tenant_id,subject_person_id) REFERENCES fm_v14.m01_subjects(tenant_id,subject_person_id),
 CHECK(sample_window_end IS NULL OR sample_window_start IS NULL OR sample_window_end>=sample_window_start)
);
CREATE TABLE fm_v14.m10_device_cursors (
 tenant_id uuid NOT NULL, subject_person_id uuid NOT NULL, device_ref text NOT NULL,
 cursor_value text, cursor_version bigint NOT NULL DEFAULT 0 CHECK(cursor_version>=0),
 last_batch_ref text, last_payload_hash text CHECK(last_payload_hash IS NULL OR last_payload_hash ~ '^[0-9a-f]{64}$'),
 updated_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 PRIMARY KEY(tenant_id,subject_person_id,device_ref),
 FOREIGN KEY(tenant_id,subject_person_id) REFERENCES fm_v14.m01_subjects(tenant_id,subject_person_id),
 CHECK((cursor_version=0 AND last_batch_ref IS NULL AND last_payload_hash IS NULL)
    OR (cursor_version>0 AND last_batch_ref IS NOT NULL AND last_payload_hash IS NOT NULL))
);

-- FACT02 proposal ledger; decision authority remains existing m02_hfg_decisions + receipt projection.
CREATE TABLE fm_v14.m02_hfg_proposals (
 tenant_id uuid NOT NULL, subject_person_id uuid NOT NULL, proposal_id uuid NOT NULL,
 proposal_version integer NOT NULL CHECK(proposal_version>0),
 source_module text NOT NULL CHECK(source_module IN ('M02-R','M10','M07','PROFESSIONAL_ENTRY','DEVICE_ADAPTER')),
 source_ref text NOT NULL, source_version_ref text NOT NULL,
 idempotency_key text NOT NULL, request_hash text NOT NULL CHECK(request_hash ~ '^[0-9a-f]{64}$'),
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
 source_hash text CHECK(source_hash IS NULL OR source_hash ~ '^[0-9a-f]{64}$'),
 source_check_state text NOT NULL,
 verification_receipt_ref text, verifier_actor_ref text, verified_at timestamptz,
 evidence_metadata jsonb NOT NULL DEFAULT '{}'::jsonb CHECK(jsonb_typeof(evidence_metadata)='object'),
 created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 PRIMARY KEY(tenant_id,evidence_id),
 UNIQUE(tenant_id,source_module,source_object_ref,source_version_ref,evidence_kind),
 FOREIGN KEY(tenant_id,subject_person_id) REFERENCES fm_v14.m01_subjects(tenant_id,subject_person_id)
);

-- FACT05 is an immutable task-scoped manifest of exact version references; it stores no fact values.
CREATE TABLE fm_v14.m02_fact_snapshot_manifests (
 tenant_id uuid NOT NULL, subject_person_id uuid NOT NULL, snapshot_id uuid NOT NULL,
 task_ref text NOT NULL, purpose_ref text NOT NULL, authorization_epoch bigint NOT NULL CHECK(authorization_epoch>0),
 effective_window_start timestamptz, effective_window_end timestamptz,
 known_at timestamptz NOT NULL, manifest_hash text NOT NULL CHECK(manifest_hash ~ '^[0-9a-f]{64}$'),
 created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 PRIMARY KEY(tenant_id,snapshot_id),
 UNIQUE(tenant_id,snapshot_id,subject_person_id),
 UNIQUE(tenant_id,task_ref,manifest_hash),
 CHECK(effective_window_end IS NULL OR effective_window_start IS NULL OR effective_window_end>=effective_window_start),
 FOREIGN KEY(tenant_id,subject_person_id) REFERENCES fm_v14.m01_subjects(tenant_id,subject_person_id)
);
CREATE TABLE fm_v14.m02_fact_snapshot_members (
 tenant_id uuid NOT NULL, subject_person_id uuid NOT NULL, snapshot_id uuid NOT NULL, fact_version_ref text NOT NULL,
 fact_hash text NOT NULL CHECK(fact_hash ~ '^[0-9a-f]{64}$'), source_evidence_ref text,
 PRIMARY KEY(tenant_id,snapshot_id,fact_version_ref),
 FOREIGN KEY(tenant_id,snapshot_id,subject_person_id) REFERENCES fm_v14.m02_fact_snapshot_manifests(tenant_id,snapshot_id,subject_person_id)
);
CREATE OR REPLACE FUNCTION fm_v14.gdec04_is_unique_text_ref_array(p_value jsonb)
RETURNS boolean
LANGUAGE sql IMMUTABLE STRICT PARALLEL SAFE
AS $function$
 SELECT CASE
  WHEN jsonb_typeof(p_value) <> 'array' THEN false
  ELSE
   NOT EXISTS (
    SELECT 1 FROM jsonb_array_elements(p_value) AS item(value)
    WHERE jsonb_typeof(item.value) <> 'string'
       OR length(item.value #>> '{}') < 1
       OR length(item.value #>> '{}') > 200
   )
   AND (
    SELECT count(*) = count(DISTINCT item.value #>> '{}')
    FROM jsonb_array_elements(p_value) AS item(value)
   )
 END
$function$;
REVOKE ALL ON FUNCTION fm_v14.gdec04_is_unique_text_ref_array(jsonb) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION fm_v14.gdec04_is_unique_text_ref_array(jsonb) TO fm_v14_m02;

CREATE TABLE fm_v14.m02_hfg_reconciliation_receipts (
 tenant_id uuid NOT NULL, subject_person_id uuid NOT NULL, reconciliation_id uuid NOT NULL,
 operation_ref text NOT NULL CHECK(length(operation_ref) BETWEEN 1 AND 160),
 idempotency_key_hash text NOT NULL CHECK(idempotency_key_hash ~ '^[0-9a-f]{64}

-- FORCE RLS on every candidate physical table.
DO $rls$
DECLARE t text;
BEGIN
 FOREACH t IN ARRAY ARRAY[
  'm02r_report_artifacts','m02r_report_artifact_versions','m02r_parse_runs','m02r_parse_run_events','m02r_extracted_fields',
  'm10_daily_records','m10_daily_record_versions','m10_daily_record_heads','m10_device_sync_batches','m10_device_cursors',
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
 FOREACH t IN ARRAY ARRAY['m10_daily_records','m10_daily_record_versions','m10_daily_record_heads','m10_device_sync_batches','m10_device_cursors'] LOOP
  EXECUTE format('CREATE POLICY gdec04_m10_read ON fm_v14.%I FOR SELECT TO fm_v14_m10,fm_v14_m02,fm_v14_m04 USING(fm_v14.has_scope(tenant_id,subject_person_id,''HEALTH_READ''))',t);
 END LOOP;
 FOREACH t IN ARRAY ARRAY['m10_daily_records','m10_daily_record_versions','m10_device_sync_batches','m10_device_cursors'] LOOP
  EXECUTE format('CREATE POLICY gdec04_m10_insert ON fm_v14.%I FOR INSERT TO fm_v14_m10 WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,''FACT_WRITE''))',t);
 END LOOP;
 CREATE POLICY gdec04_m10_head_insert ON fm_v14.m10_daily_record_heads FOR INSERT TO fm_v14_m10
  WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
 CREATE POLICY gdec04_m10_head_update ON fm_v14.m10_daily_record_heads FOR UPDATE TO fm_v14_m10
  USING(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'))
  WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
 CREATE POLICY gdec04_m10_cursor_update ON fm_v14.m10_device_cursors FOR UPDATE TO fm_v14_m10
  USING(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'))
  WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
 CREATE POLICY gdec04_hfg_read ON fm_v14.m02_hfg_proposals FOR SELECT TO fm_v14_m02
  USING(fm_v14.has_scope(tenant_id,subject_person_id,'HEALTH_READ'));
 CREATE POLICY gdec04_hfg_insert ON fm_v14.m02_hfg_proposals FOR INSERT TO fm_v14_m02
  WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
 CREATE POLICY gdec04_evidence_read ON fm_v14.m02_fact_source_evidence FOR SELECT TO fm_v14_m02,fm_v14_m02r,fm_v14_m10
  USING(fm_v14.has_scope(tenant_id,subject_person_id,'HEALTH_READ'));
 CREATE POLICY gdec04_evidence_insert ON fm_v14.m02_fact_source_evidence FOR INSERT TO fm_v14_m02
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
 fm_v14.m10_daily_record_heads,fm_v14.m10_device_sync_batches,fm_v14.m10_device_cursors TO fm_v14_m10;
GRANT UPDATE(current_version_ref,current_version_no,updated_at) ON fm_v14.m10_daily_record_heads TO fm_v14_m10;
GRANT SELECT ON fm_v14.m10_daily_records,fm_v14.m10_daily_record_versions,
 fm_v14.m10_daily_record_heads,fm_v14.m10_device_sync_batches TO fm_v14_m02,fm_v14_m04;

CREATE OR REPLACE FUNCTION fm_v14.m10_advance_device_cursor(
 p_tenant uuid,p_subject uuid,p_device_ref text,p_expected_version bigint,p_expected_cursor text,
 p_next_cursor text,p_batch_ref text,p_payload_hash text
) RETURNS text LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,fm_v14 AS $$
DECLARE current_version bigint; current_cursor text;
BEGIN
 IF NOT fm_v14.has_scope(p_tenant,p_subject,'FACT_WRITE') THEN
  RAISE EXCEPTION USING ERRCODE='42501', MESSAGE='FACT_WRITE_SCOPE_REQUIRED';
 END IF;
 IF p_expected_version<0 OR p_next_cursor IS NULL OR p_next_cursor IS NOT DISTINCT FROM p_expected_cursor
    OR p_payload_hash !~ '^[0-9a-f]{64}$' THEN
  RAISE EXCEPTION USING ERRCODE='22023', MESSAGE='INVALID_DEVICE_CURSOR_ADVANCE';
 END IF;
 IF NOT EXISTS(
  SELECT 1 FROM fm_v14.m10_device_sync_batches
  WHERE tenant_id=p_tenant AND subject_person_id=p_subject AND device_ref=p_device_ref
   AND batch_ref=p_batch_ref AND payload_hash=p_payload_hash
   AND cursor_before IS NOT DISTINCT FROM p_expected_cursor AND cursor_after=p_next_cursor
   AND sync_state IN ('COMPLETED','PARTIAL')
 ) THEN RETURN 'BATCH_NOT_CONFIRMED'; END IF;
 UPDATE fm_v14.m10_device_cursors
 SET cursor_value=p_next_cursor,cursor_version=cursor_version+1,
     last_batch_ref=p_batch_ref,last_payload_hash=p_payload_hash,updated_at=clock_timestamp()
 WHERE tenant_id=p_tenant AND subject_person_id=p_subject AND device_ref=p_device_ref
   AND cursor_version=p_expected_version AND cursor_value IS NOT DISTINCT FROM p_expected_cursor;
 IF FOUND THEN RETURN 'ADVANCED:'||(p_expected_version+1)::text; END IF;
 SELECT cursor_version,cursor_value INTO current_version,current_cursor
 FROM fm_v14.m10_device_cursors
 WHERE tenant_id=p_tenant AND subject_person_id=p_subject AND device_ref=p_device_ref FOR UPDATE;
 IF NOT FOUND THEN RETURN 'NOT_FOUND'; END IF;
 RETURN 'STALE_CURSOR:'||current_version::text;
END $$;
REVOKE ALL ON FUNCTION fm_v14.m10_advance_device_cursor(uuid,uuid,text,bigint,text,text,text,text) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION fm_v14.m10_advance_device_cursor(uuid,uuid,text,bigint,text,text,text,text) TO fm_v14_m10;

GRANT SELECT,INSERT ON fm_v14.m02_hfg_proposals TO fm_v14_m02;
GRANT SELECT,INSERT ON fm_v14.m02_fact_source_evidence TO fm_v14_m02;
GRANT SELECT,INSERT ON fm_v14.m02_fact_snapshot_manifests,fm_v14.m02_fact_snapshot_members TO fm_v14_m02;
GRANT SELECT ON fm_v14.m02_fact_snapshot_manifests,fm_v14.m02_fact_snapshot_members TO fm_v14_m04;
GRANT SELECT,INSERT ON fm_v14.m02_hfg_reconciliation_receipts TO fm_v14_m02;


-- GDEC-04 HFG batch/receipt contracts. Candidate-only tables for disposable PG16 tests.
CREATE TABLE fm_v14.m02_hfg_proposal_batches (
 tenant_id uuid NOT NULL, subject_person_id uuid NOT NULL, batch_id uuid NOT NULL,
 batch_version integer NOT NULL CHECK(batch_version>0),
 producer_module text NOT NULL CHECK(producer_module IN ('M02-R','M10','M07','PROFESSIONAL_ENTRY','DEVICE_ADAPTER')),
 operation_code text NOT NULL, source_batch_ref text,
 purpose_ref text NOT NULL, consent_ref text NOT NULL, authorization_epoch bigint NOT NULL CHECK(authorization_epoch>0),
 atomicity_mode text NOT NULL CHECK(atomicity_mode IN ('INDEPENDENT_ITEMS','ALL_OR_NOTHING')),
 item_count integer NOT NULL CHECK(item_count>0),
 idempotency_key_hash text NOT NULL CHECK(idempotency_key_hash ~ '^[0-9a-f]{64}$'),
 request_hash text NOT NULL CHECK(request_hash ~ '^[0-9a-f]{64}$'),
 created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 PRIMARY KEY(tenant_id,batch_id),
 UNIQUE(tenant_id,subject_person_id,batch_id),
 UNIQUE(tenant_id,subject_person_id,producer_module,operation_code,idempotency_key_hash),
 FOREIGN KEY(tenant_id,subject_person_id) REFERENCES fm_v14.m01_subjects(tenant_id,subject_person_id)
);
CREATE TABLE fm_v14.m02_hfg_proposal_items (
 tenant_id uuid NOT NULL, subject_person_id uuid NOT NULL, batch_id uuid NOT NULL,
 item_id uuid NOT NULL, item_index integer NOT NULL CHECK(item_index>0),
 proposal_ref text NOT NULL, proposal_version integer NOT NULL CHECK(proposal_version>0),
 source_module text NOT NULL, source_ref text NOT NULL, source_version_ref text NOT NULL,
 fact_type text NOT NULL, metric_code text NOT NULL, payload_schema_ref text NOT NULL,
 item_payload jsonb NOT NULL CHECK(jsonb_typeof(item_payload)='object'),
 expected_version integer CHECK(expected_version IS NULL OR expected_version>=0),
 request_hash text NOT NULL CHECK(request_hash ~ '^[0-9a-f]{64}$'),
 created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 PRIMARY KEY(tenant_id,batch_id,item_id),
 UNIQUE(tenant_id,subject_person_id,batch_id,item_id),
 UNIQUE(tenant_id,batch_id,item_index),
 FOREIGN KEY(tenant_id,subject_person_id,batch_id) REFERENCES fm_v14.m02_hfg_proposal_batches(tenant_id,subject_person_id,batch_id)
);
CREATE TABLE fm_v14.m02_hfg_item_receipts (
 tenant_id uuid NOT NULL, subject_person_id uuid NOT NULL, receipt_id uuid NOT NULL,
 batch_id uuid NOT NULL, item_id uuid NOT NULL,
 decision_code text NOT NULL CHECK(decision_code IN ('ACCEPTED','NEEDS_VERIFICATION','CONFLICT','REJECTED')),
 reason_codes jsonb NOT NULL DEFAULT '[]'::jsonb CHECK(jsonb_typeof(reason_codes)='array'),
 fact_version_ref uuid, verification_task_ref text, conflict_ticket_ref text,
 audit_ref text NOT NULL, event_ref text,
 receipt_hash text NOT NULL CHECK(receipt_hash ~ '^[0-9a-f]{64}$'),
 created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 PRIMARY KEY(tenant_id,receipt_id),
 UNIQUE(tenant_id,batch_id,item_id),
 FOREIGN KEY(tenant_id,subject_person_id,batch_id,item_id) REFERENCES fm_v14.m02_hfg_proposal_items(tenant_id,subject_person_id,batch_id,item_id),
 CHECK((decision_code='ACCEPTED' AND fact_version_ref IS NOT NULL AND verification_task_ref IS NULL AND conflict_ticket_ref IS NULL)
    OR (decision_code='NEEDS_VERIFICATION' AND fact_version_ref IS NULL AND verification_task_ref IS NOT NULL AND conflict_ticket_ref IS NULL)
    OR (decision_code='CONFLICT' AND fact_version_ref IS NULL AND conflict_ticket_ref IS NOT NULL AND verification_task_ref IS NULL)
    OR (decision_code='REJECTED' AND fact_version_ref IS NULL AND verification_task_ref IS NULL AND conflict_ticket_ref IS NULL))
);
CREATE TABLE fm_v14.m02_hfg_batch_receipts (
 tenant_id uuid NOT NULL, subject_person_id uuid NOT NULL, batch_receipt_id uuid NOT NULL,
 batch_id uuid NOT NULL,
 batch_outcome text NOT NULL CHECK(batch_outcome IN ('ACCEPTED','PARTIAL_ACCEPTED','NO_ACCEPTED_ITEMS','ABORTED','UNKNOWN')),
 item_count integer NOT NULL CHECK(item_count>=0),
 accepted_count integer NOT NULL CHECK(accepted_count>=0),
 verification_count integer NOT NULL CHECK(verification_count>=0),
 conflict_count integer NOT NULL CHECK(conflict_count>=0),
 rejected_count integer NOT NULL CHECK(rejected_count>=0),
 item_receipt_refs jsonb NOT NULL CHECK(jsonb_typeof(item_receipt_refs)='array'),
 receipt_hash text NOT NULL CHECK(receipt_hash ~ '^[0-9a-f]{64}$'),
 created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 PRIMARY KEY(tenant_id,batch_receipt_id),
 UNIQUE(tenant_id,batch_id),
 FOREIGN KEY(tenant_id,subject_person_id,batch_id) REFERENCES fm_v14.m02_hfg_proposal_batches(tenant_id,subject_person_id,batch_id),
 CHECK(item_count=accepted_count+verification_count+conflict_count+rejected_count)
);
CREATE TABLE fm_v14.m02_hfg_idempotency_keys (
 tenant_id uuid NOT NULL, subject_person_id uuid NOT NULL, producer_module text NOT NULL, operation_code text NOT NULL,
 idempotency_key_hash text NOT NULL CHECK(idempotency_key_hash ~ '^[0-9a-f]{64}$'),
 request_hash text NOT NULL CHECK(request_hash ~ '^[0-9a-f]{64}$'),
 processing_state text NOT NULL DEFAULT 'PROCESSING'
  CHECK(processing_state IN ('RECEIVED','PROCESSING','WAIT_INPUT','WAIT_RULE','DECIDED','CANCELLED','EXPIRED')),
 operation_ref text NOT NULL,
 original_receipt_ref text,
 created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 completed_at timestamptz,
 PRIMARY KEY(tenant_id,subject_person_id,producer_module,operation_code,idempotency_key_hash),
 UNIQUE(tenant_id,subject_person_id,operation_ref),
 FOREIGN KEY(tenant_id,subject_person_id) REFERENCES fm_v14.m01_subjects(tenant_id,subject_person_id),
 CHECK((processing_state='DECIDED' AND original_receipt_ref IS NOT NULL AND completed_at IS NOT NULL)
    OR (processing_state<>'DECIDED' AND original_receipt_ref IS NULL AND completed_at IS NULL))
);
ALTER TABLE fm_v14.m02_hfg_proposal_batches ENABLE ROW LEVEL SECURITY;
ALTER TABLE fm_v14.m02_hfg_proposal_batches FORCE ROW LEVEL SECURITY;
ALTER TABLE fm_v14.m02_hfg_proposal_items ENABLE ROW LEVEL SECURITY;
ALTER TABLE fm_v14.m02_hfg_proposal_items FORCE ROW LEVEL SECURITY;
ALTER TABLE fm_v14.m02_hfg_item_receipts ENABLE ROW LEVEL SECURITY;
ALTER TABLE fm_v14.m02_hfg_item_receipts FORCE ROW LEVEL SECURITY;
ALTER TABLE fm_v14.m02_hfg_batch_receipts ENABLE ROW LEVEL SECURITY;
ALTER TABLE fm_v14.m02_hfg_batch_receipts FORCE ROW LEVEL SECURITY;
ALTER TABLE fm_v14.m02_hfg_idempotency_keys ENABLE ROW LEVEL SECURITY;
ALTER TABLE fm_v14.m02_hfg_idempotency_keys FORCE ROW LEVEL SECURITY;
CREATE POLICY gdec04_hfg_batch_scope ON fm_v14.m02_hfg_proposal_batches FOR ALL TO fm_v14_m02
 USING(fm_v14.has_scope(tenant_id,subject_person_id,'HEALTH_READ'))
 WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
CREATE POLICY gdec04_hfg_item_scope ON fm_v14.m02_hfg_proposal_items FOR ALL TO fm_v14_m02
 USING(fm_v14.has_scope(tenant_id,subject_person_id,'HEALTH_READ'))
 WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
CREATE POLICY gdec04_hfg_item_receipt_scope ON fm_v14.m02_hfg_item_receipts FOR ALL TO fm_v14_m02
 USING(fm_v14.has_scope(tenant_id,subject_person_id,'HEALTH_READ'))
 WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
CREATE POLICY gdec04_hfg_batch_receipt_scope ON fm_v14.m02_hfg_batch_receipts FOR ALL TO fm_v14_m02
 USING(fm_v14.has_scope(tenant_id,subject_person_id,'HEALTH_READ'))
 WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
CREATE POLICY gdec04_hfg_idempotency_scope ON fm_v14.m02_hfg_idempotency_keys FOR ALL TO fm_v14_m02
 USING(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'))
 WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
REVOKE ALL ON fm_v14.m02_hfg_proposal_batches,fm_v14.m02_hfg_proposal_items,fm_v14.m02_hfg_item_receipts,
 fm_v14.m02_hfg_batch_receipts,fm_v14.m02_hfg_idempotency_keys FROM PUBLIC;
GRANT SELECT,INSERT ON fm_v14.m02_hfg_proposal_batches,fm_v14.m02_hfg_proposal_items,
 fm_v14.m02_hfg_item_receipts,fm_v14.m02_hfg_batch_receipts TO fm_v14_m02;
GRANT SELECT ON fm_v14.m02_hfg_idempotency_keys TO fm_v14_m02;
CREATE TRIGGER gdec04_batch_append_only BEFORE UPDATE OR DELETE ON fm_v14.m02_hfg_proposal_batches
 FOR EACH ROW EXECUTE FUNCTION fm_v14.gdec04_reject_immutable_mutation();
CREATE TRIGGER gdec04_item_append_only BEFORE UPDATE OR DELETE ON fm_v14.m02_hfg_proposal_items
 FOR EACH ROW EXECUTE FUNCTION fm_v14.gdec04_reject_immutable_mutation();
CREATE TRIGGER gdec04_item_receipt_append_only BEFORE UPDATE OR DELETE ON fm_v14.m02_hfg_item_receipts
 FOR EACH ROW EXECUTE FUNCTION fm_v14.gdec04_reject_immutable_mutation();
CREATE TRIGGER gdec04_batch_receipt_append_only BEFORE UPDATE OR DELETE ON fm_v14.m02_hfg_batch_receipts
 FOR EACH ROW EXECUTE FUNCTION fm_v14.gdec04_reject_immutable_mutation();

CREATE OR REPLACE FUNCTION fm_v14.gdec04_reserve_idempotency(
 p_tenant uuid,p_subject uuid,p_producer text,p_operation text,p_key_hash text,p_request_hash text,p_operation_ref text
) RETURNS text LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,fm_v14 AS $$
DECLARE old_hash text; old_state text; old_operation text; old_receipt text;
BEGIN
 IF NOT fm_v14.has_scope(p_tenant,p_subject,'FACT_WRITE') THEN
  RAISE EXCEPTION USING ERRCODE='42501', MESSAGE='FACT_WRITE_SCOPE_REQUIRED';
 END IF;
 INSERT INTO fm_v14.m02_hfg_idempotency_keys(
  tenant_id,subject_person_id,producer_module,operation_code,idempotency_key_hash,request_hash,
  processing_state,operation_ref
 ) VALUES(p_tenant,p_subject,p_producer,p_operation,p_key_hash,p_request_hash,'PROCESSING',p_operation_ref)
 ON CONFLICT DO NOTHING;
 IF FOUND THEN RETURN 'NEW:'||p_operation_ref; END IF;
 SELECT request_hash,processing_state,operation_ref,original_receipt_ref
 INTO old_hash,old_state,old_operation,old_receipt
 FROM fm_v14.m02_hfg_idempotency_keys
 WHERE tenant_id=p_tenant AND subject_person_id=p_subject AND producer_module=p_producer
 AND operation_code=p_operation AND idempotency_key_hash=p_key_hash FOR UPDATE;
 IF NOT FOUND THEN RETURN 'RETRY_LOOKUP'; END IF;
 IF old_hash IS DISTINCT FROM p_request_hash THEN RETURN 'HASH_MISMATCH'; END IF;
 IF old_state='DECIDED' THEN RETURN 'REPLAY:'||old_receipt; END IF;
 IF old_state IN ('CANCELLED','EXPIRED') THEN RETURN 'TERMINAL:'||old_state; END IF;
 RETURN 'PROCESSING:'||old_operation;
END $$;
REVOKE ALL ON FUNCTION fm_v14.gdec04_reserve_idempotency(uuid,uuid,text,text,text,text,text) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION fm_v14.gdec04_reserve_idempotency(uuid,uuid,text,text,text,text,text) TO fm_v14_m02;

CREATE OR REPLACE FUNCTION fm_v14.gdec04_complete_idempotency(
 p_tenant uuid,p_subject uuid,p_producer text,p_operation text,p_key_hash text,p_request_hash text,p_receipt_ref text
) RETURNS text LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,fm_v14 AS $$
DECLARE old_hash text; old_state text; old_receipt text;
BEGIN
 IF NOT fm_v14.has_scope(p_tenant,p_subject,'FACT_WRITE') THEN
  RAISE EXCEPTION USING ERRCODE='42501', MESSAGE='FACT_WRITE_SCOPE_REQUIRED';
 END IF;
 UPDATE fm_v14.m02_hfg_idempotency_keys
 SET processing_state='DECIDED',original_receipt_ref=p_receipt_ref,completed_at=clock_timestamp()
 WHERE tenant_id=p_tenant AND subject_person_id=p_subject AND producer_module=p_producer
 AND operation_code=p_operation AND idempotency_key_hash=p_key_hash
 AND request_hash=p_request_hash
 AND processing_state IN ('RECEIVED','PROCESSING','WAIT_INPUT','WAIT_RULE');
 IF FOUND THEN RETURN 'COMPLETED'; END IF;
 SELECT request_hash,processing_state,original_receipt_ref
 INTO old_hash,old_state,old_receipt
 FROM fm_v14.m02_hfg_idempotency_keys
 WHERE tenant_id=p_tenant AND subject_person_id=p_subject AND producer_module=p_producer
 AND operation_code=p_operation AND idempotency_key_hash=p_key_hash FOR UPDATE;
 IF NOT FOUND THEN RETURN 'NOT_FOUND'; END IF;
 IF old_hash IS DISTINCT FROM p_request_hash THEN RETURN 'HASH_MISMATCH'; END IF;
 IF old_state='DECIDED' AND old_receipt=p_receipt_ref THEN RETURN 'ALREADY_COMPLETED'; END IF;
 RETURN 'INVALID_STATE:'||old_state;
END $$;
REVOKE ALL ON FUNCTION fm_v14.gdec04_complete_idempotency(uuid,uuid,text,text,text,text,text) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION fm_v14.gdec04_complete_idempotency(uuid,uuid,text,text,text,text,text) TO fm_v14_m02;

CREATE OR REPLACE FUNCTION fm_v14.gdec04_transition_idempotency_state(
 p_tenant uuid,p_subject uuid,p_producer text,p_operation text,p_key_hash text,p_request_hash text,p_next_state text
) RETURNS text LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,fm_v14 AS $$
DECLARE old_hash text; old_state text;
BEGIN
 IF NOT fm_v14.has_scope(p_tenant,p_subject,'FACT_WRITE') THEN
  RAISE EXCEPTION USING ERRCODE='42501', MESSAGE='FACT_WRITE_SCOPE_REQUIRED';
 END IF;
 IF p_next_state NOT IN ('RECEIVED','PROCESSING','WAIT_INPUT','WAIT_RULE','CANCELLED','EXPIRED') THEN
  RAISE EXCEPTION USING ERRCODE='22023', MESSAGE='INVALID_IDEMPOTENCY_TRANSITION';
 END IF;
 UPDATE fm_v14.m02_hfg_idempotency_keys
 SET processing_state=p_next_state
 WHERE tenant_id=p_tenant AND subject_person_id=p_subject AND producer_module=p_producer
 AND operation_code=p_operation AND idempotency_key_hash=p_key_hash
 AND request_hash=p_request_hash
 AND processing_state IN ('RECEIVED','PROCESSING','WAIT_INPUT','WAIT_RULE');
 IF FOUND THEN RETURN 'UPDATED:'||p_next_state; END IF;
 SELECT request_hash,processing_state INTO old_hash,old_state
 FROM fm_v14.m02_hfg_idempotency_keys
 WHERE tenant_id=p_tenant AND subject_person_id=p_subject AND producer_module=p_producer
 AND operation_code=p_operation AND idempotency_key_hash=p_key_hash FOR UPDATE;
 IF NOT FOUND THEN RETURN 'NOT_FOUND'; END IF;
 IF old_hash IS DISTINCT FROM p_request_hash THEN RETURN 'HASH_MISMATCH'; END IF;
 IF old_state=p_next_state THEN RETURN 'UNCHANGED:'||old_state; END IF;
 RETURN 'INVALID_STATE:'||old_state;
END $$;
REVOKE ALL ON FUNCTION fm_v14.gdec04_transition_idempotency_state(uuid,uuid,text,text,text,text,text) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION fm_v14.gdec04_transition_idempotency_state(uuid,uuid,text,text,text,text,text) TO fm_v14_m02;

CREATE OR REPLACE FUNCTION fm_v14.gdec04_assert_registered_event(p_event_type text,p_schema_version integer,p_payload jsonb)
RETURNS void LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,fm_v14 AS $$
DECLARE k text;
BEGIN
 IF p_event_type<>'m00.test.echo' OR p_schema_version<>1 THEN
  RAISE EXCEPTION USING ERRCODE='P0001', MESSAGE='UNREGISTERED_EVENT';
 END IF;
 FOR k IN SELECT jsonb_object_keys(p_payload) LOOP
  IF k NOT IN ('object_ref','aggregate_version','reason_code','authorization_epoch') THEN
   RAISE EXCEPTION USING ERRCODE='P0001', MESSAGE='EVENT_PAYLOAD_FORBIDDEN';
  END IF;
 END LOOP;
END $$;
REVOKE ALL ON FUNCTION fm_v14.gdec04_assert_registered_event(text,integer,jsonb) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION fm_v14.gdec04_assert_registered_event(text,integer,jsonb) TO fm_v14_m00;

-- FACT01/F04 append-only source evidence association.
CREATE TABLE fm_v14.m02_fact_version_sources (
 tenant_id uuid NOT NULL, subject_person_id uuid NOT NULL, fact_version_ref uuid NOT NULL,
 evidence_id uuid NOT NULL, source_role text NOT NULL, linked_by_actor_ref text NOT NULL,
 linked_at timestamptz NOT NULL DEFAULT clock_timestamp(), reason_code text NOT NULL,
 PRIMARY KEY(tenant_id,fact_version_ref,evidence_id),
 FOREIGN KEY(tenant_id,evidence_id) REFERENCES fm_v14.m02_fact_source_evidence(tenant_id,evidence_id),
 FOREIGN KEY(tenant_id,subject_person_id) REFERENCES fm_v14.m01_subjects(tenant_id,subject_person_id)
);
ALTER TABLE fm_v14.m02_fact_version_sources ENABLE ROW LEVEL SECURITY;
ALTER TABLE fm_v14.m02_fact_version_sources FORCE ROW LEVEL SECURITY;
CREATE POLICY gdec04_fact_version_sources_scope ON fm_v14.m02_fact_version_sources FOR ALL TO fm_v14_m02
 USING(fm_v14.has_scope(tenant_id,subject_person_id,'HEALTH_READ'))
 WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
REVOKE ALL ON fm_v14.m02_fact_version_sources FROM PUBLIC;
GRANT SELECT,INSERT ON fm_v14.m02_fact_version_sources TO fm_v14_m02;
CREATE TRIGGER gdec04_fact_version_sources_append_only BEFORE UPDATE OR DELETE ON fm_v14.m02_fact_version_sources
 FOR EACH ROW EXECUTE FUNCTION fm_v14.gdec04_reject_immutable_mutation();
),
 request_hash text NOT NULL CHECK(request_hash ~ '^[0-9a-f]{64}

-- FORCE RLS on every candidate physical table.
DO $rls$
DECLARE t text;
BEGIN
 FOREACH t IN ARRAY ARRAY[
  'm02r_report_artifacts','m02r_report_artifact_versions','m02r_parse_runs','m02r_parse_run_events','m02r_extracted_fields',
  'm10_daily_records','m10_daily_record_versions','m10_daily_record_heads','m10_device_sync_batches','m10_device_cursors',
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
 FOREACH t IN ARRAY ARRAY['m10_daily_records','m10_daily_record_versions','m10_daily_record_heads','m10_device_sync_batches','m10_device_cursors'] LOOP
  EXECUTE format('CREATE POLICY gdec04_m10_read ON fm_v14.%I FOR SELECT TO fm_v14_m10,fm_v14_m02,fm_v14_m04 USING(fm_v14.has_scope(tenant_id,subject_person_id,''HEALTH_READ''))',t);
 END LOOP;
 FOREACH t IN ARRAY ARRAY['m10_daily_records','m10_daily_record_versions','m10_device_sync_batches','m10_device_cursors'] LOOP
  EXECUTE format('CREATE POLICY gdec04_m10_insert ON fm_v14.%I FOR INSERT TO fm_v14_m10 WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,''FACT_WRITE''))',t);
 END LOOP;
 CREATE POLICY gdec04_m10_head_insert ON fm_v14.m10_daily_record_heads FOR INSERT TO fm_v14_m10
  WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
 CREATE POLICY gdec04_m10_head_update ON fm_v14.m10_daily_record_heads FOR UPDATE TO fm_v14_m10
  USING(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'))
  WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
 CREATE POLICY gdec04_m10_cursor_update ON fm_v14.m10_device_cursors FOR UPDATE TO fm_v14_m10
  USING(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'))
  WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
 CREATE POLICY gdec04_hfg_read ON fm_v14.m02_hfg_proposals FOR SELECT TO fm_v14_m02
  USING(fm_v14.has_scope(tenant_id,subject_person_id,'HEALTH_READ'));
 CREATE POLICY gdec04_hfg_insert ON fm_v14.m02_hfg_proposals FOR INSERT TO fm_v14_m02
  WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
 CREATE POLICY gdec04_evidence_read ON fm_v14.m02_fact_source_evidence FOR SELECT TO fm_v14_m02,fm_v14_m02r,fm_v14_m10
  USING(fm_v14.has_scope(tenant_id,subject_person_id,'HEALTH_READ'));
 CREATE POLICY gdec04_evidence_insert ON fm_v14.m02_fact_source_evidence FOR INSERT TO fm_v14_m02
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
 fm_v14.m10_daily_record_heads,fm_v14.m10_device_sync_batches,fm_v14.m10_device_cursors TO fm_v14_m10;
GRANT UPDATE(current_version_ref,current_version_no,updated_at) ON fm_v14.m10_daily_record_heads TO fm_v14_m10;
GRANT SELECT ON fm_v14.m10_daily_records,fm_v14.m10_daily_record_versions,
 fm_v14.m10_daily_record_heads,fm_v14.m10_device_sync_batches TO fm_v14_m02,fm_v14_m04;

CREATE OR REPLACE FUNCTION fm_v14.m10_advance_device_cursor(
 p_tenant uuid,p_subject uuid,p_device_ref text,p_expected_version bigint,p_expected_cursor text,
 p_next_cursor text,p_batch_ref text,p_payload_hash text
) RETURNS text LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,fm_v14 AS $$
DECLARE current_version bigint; current_cursor text;
BEGIN
 IF NOT fm_v14.has_scope(p_tenant,p_subject,'FACT_WRITE') THEN
  RAISE EXCEPTION USING ERRCODE='42501', MESSAGE='FACT_WRITE_SCOPE_REQUIRED';
 END IF;
 IF p_expected_version<0 OR p_next_cursor IS NULL OR p_next_cursor IS NOT DISTINCT FROM p_expected_cursor
    OR p_payload_hash !~ '^[0-9a-f]{64}$' THEN
  RAISE EXCEPTION USING ERRCODE='22023', MESSAGE='INVALID_DEVICE_CURSOR_ADVANCE';
 END IF;
 IF NOT EXISTS(
  SELECT 1 FROM fm_v14.m10_device_sync_batches
  WHERE tenant_id=p_tenant AND subject_person_id=p_subject AND device_ref=p_device_ref
   AND batch_ref=p_batch_ref AND payload_hash=p_payload_hash
   AND cursor_before IS NOT DISTINCT FROM p_expected_cursor AND cursor_after=p_next_cursor
   AND sync_state IN ('COMPLETED','PARTIAL')
 ) THEN RETURN 'BATCH_NOT_CONFIRMED'; END IF;
 UPDATE fm_v14.m10_device_cursors
 SET cursor_value=p_next_cursor,cursor_version=cursor_version+1,
     last_batch_ref=p_batch_ref,last_payload_hash=p_payload_hash,updated_at=clock_timestamp()
 WHERE tenant_id=p_tenant AND subject_person_id=p_subject AND device_ref=p_device_ref
   AND cursor_version=p_expected_version AND cursor_value IS NOT DISTINCT FROM p_expected_cursor;
 IF FOUND THEN RETURN 'ADVANCED:'||(p_expected_version+1)::text; END IF;
 SELECT cursor_version,cursor_value INTO current_version,current_cursor
 FROM fm_v14.m10_device_cursors
 WHERE tenant_id=p_tenant AND subject_person_id=p_subject AND device_ref=p_device_ref FOR UPDATE;
 IF NOT FOUND THEN RETURN 'NOT_FOUND'; END IF;
 RETURN 'STALE_CURSOR:'||current_version::text;
END $$;
REVOKE ALL ON FUNCTION fm_v14.m10_advance_device_cursor(uuid,uuid,text,bigint,text,text,text,text) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION fm_v14.m10_advance_device_cursor(uuid,uuid,text,bigint,text,text,text,text) TO fm_v14_m10;

GRANT SELECT,INSERT ON fm_v14.m02_hfg_proposals TO fm_v14_m02;
GRANT SELECT,INSERT ON fm_v14.m02_fact_source_evidence TO fm_v14_m02;
GRANT SELECT,INSERT ON fm_v14.m02_fact_snapshot_manifests,fm_v14.m02_fact_snapshot_members TO fm_v14_m02;
GRANT SELECT ON fm_v14.m02_fact_snapshot_manifests,fm_v14.m02_fact_snapshot_members TO fm_v14_m04;
GRANT SELECT,INSERT ON fm_v14.m02_hfg_reconciliation_receipts TO fm_v14_m02;


-- GDEC-04 HFG batch/receipt contracts. Candidate-only tables for disposable PG16 tests.
CREATE TABLE fm_v14.m02_hfg_proposal_batches (
 tenant_id uuid NOT NULL, subject_person_id uuid NOT NULL, batch_id uuid NOT NULL,
 batch_version integer NOT NULL CHECK(batch_version>0),
 producer_module text NOT NULL CHECK(producer_module IN ('M02-R','M10','M07','PROFESSIONAL_ENTRY','DEVICE_ADAPTER')),
 operation_code text NOT NULL, source_batch_ref text,
 purpose_ref text NOT NULL, consent_ref text NOT NULL, authorization_epoch bigint NOT NULL CHECK(authorization_epoch>0),
 atomicity_mode text NOT NULL CHECK(atomicity_mode IN ('INDEPENDENT_ITEMS','ALL_OR_NOTHING')),
 item_count integer NOT NULL CHECK(item_count>0),
 idempotency_key_hash text NOT NULL CHECK(idempotency_key_hash ~ '^[0-9a-f]{64}$'),
 request_hash text NOT NULL CHECK(request_hash ~ '^[0-9a-f]{64}$'),
 created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 PRIMARY KEY(tenant_id,batch_id),
 UNIQUE(tenant_id,subject_person_id,batch_id),
 UNIQUE(tenant_id,subject_person_id,producer_module,operation_code,idempotency_key_hash),
 FOREIGN KEY(tenant_id,subject_person_id) REFERENCES fm_v14.m01_subjects(tenant_id,subject_person_id)
);
CREATE TABLE fm_v14.m02_hfg_proposal_items (
 tenant_id uuid NOT NULL, subject_person_id uuid NOT NULL, batch_id uuid NOT NULL,
 item_id uuid NOT NULL, item_index integer NOT NULL CHECK(item_index>0),
 proposal_ref text NOT NULL, proposal_version integer NOT NULL CHECK(proposal_version>0),
 source_module text NOT NULL, source_ref text NOT NULL, source_version_ref text NOT NULL,
 fact_type text NOT NULL, metric_code text NOT NULL, payload_schema_ref text NOT NULL,
 item_payload jsonb NOT NULL CHECK(jsonb_typeof(item_payload)='object'),
 expected_version integer CHECK(expected_version IS NULL OR expected_version>=0),
 request_hash text NOT NULL CHECK(request_hash ~ '^[0-9a-f]{64}$'),
 created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 PRIMARY KEY(tenant_id,batch_id,item_id),
 UNIQUE(tenant_id,subject_person_id,batch_id,item_id),
 UNIQUE(tenant_id,batch_id,item_index),
 FOREIGN KEY(tenant_id,subject_person_id,batch_id) REFERENCES fm_v14.m02_hfg_proposal_batches(tenant_id,subject_person_id,batch_id)
);
CREATE TABLE fm_v14.m02_hfg_item_receipts (
 tenant_id uuid NOT NULL, subject_person_id uuid NOT NULL, receipt_id uuid NOT NULL,
 batch_id uuid NOT NULL, item_id uuid NOT NULL,
 decision_code text NOT NULL CHECK(decision_code IN ('ACCEPTED','NEEDS_VERIFICATION','CONFLICT','REJECTED')),
 reason_codes jsonb NOT NULL DEFAULT '[]'::jsonb CHECK(jsonb_typeof(reason_codes)='array'),
 fact_version_ref uuid, verification_task_ref text, conflict_ticket_ref text,
 audit_ref text NOT NULL, event_ref text,
 receipt_hash text NOT NULL CHECK(receipt_hash ~ '^[0-9a-f]{64}$'),
 created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 PRIMARY KEY(tenant_id,receipt_id),
 UNIQUE(tenant_id,batch_id,item_id),
 FOREIGN KEY(tenant_id,subject_person_id,batch_id,item_id) REFERENCES fm_v14.m02_hfg_proposal_items(tenant_id,subject_person_id,batch_id,item_id),
 CHECK((decision_code='ACCEPTED' AND fact_version_ref IS NOT NULL AND verification_task_ref IS NULL AND conflict_ticket_ref IS NULL)
    OR (decision_code='NEEDS_VERIFICATION' AND fact_version_ref IS NULL AND verification_task_ref IS NOT NULL AND conflict_ticket_ref IS NULL)
    OR (decision_code='CONFLICT' AND fact_version_ref IS NULL AND conflict_ticket_ref IS NOT NULL AND verification_task_ref IS NULL)
    OR (decision_code='REJECTED' AND fact_version_ref IS NULL AND verification_task_ref IS NULL AND conflict_ticket_ref IS NULL))
);
CREATE TABLE fm_v14.m02_hfg_batch_receipts (
 tenant_id uuid NOT NULL, subject_person_id uuid NOT NULL, batch_receipt_id uuid NOT NULL,
 batch_id uuid NOT NULL,
 batch_outcome text NOT NULL CHECK(batch_outcome IN ('ACCEPTED','PARTIAL_ACCEPTED','NO_ACCEPTED_ITEMS','ABORTED','UNKNOWN')),
 item_count integer NOT NULL CHECK(item_count>=0),
 accepted_count integer NOT NULL CHECK(accepted_count>=0),
 verification_count integer NOT NULL CHECK(verification_count>=0),
 conflict_count integer NOT NULL CHECK(conflict_count>=0),
 rejected_count integer NOT NULL CHECK(rejected_count>=0),
 item_receipt_refs jsonb NOT NULL CHECK(jsonb_typeof(item_receipt_refs)='array'),
 receipt_hash text NOT NULL CHECK(receipt_hash ~ '^[0-9a-f]{64}$'),
 created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 PRIMARY KEY(tenant_id,batch_receipt_id),
 UNIQUE(tenant_id,batch_id),
 FOREIGN KEY(tenant_id,subject_person_id,batch_id) REFERENCES fm_v14.m02_hfg_proposal_batches(tenant_id,subject_person_id,batch_id),
 CHECK(item_count=accepted_count+verification_count+conflict_count+rejected_count)
);
CREATE TABLE fm_v14.m02_hfg_idempotency_keys (
 tenant_id uuid NOT NULL, subject_person_id uuid NOT NULL, producer_module text NOT NULL, operation_code text NOT NULL,
 idempotency_key_hash text NOT NULL CHECK(idempotency_key_hash ~ '^[0-9a-f]{64}$'),
 request_hash text NOT NULL CHECK(request_hash ~ '^[0-9a-f]{64}$'),
 processing_state text NOT NULL DEFAULT 'PROCESSING'
  CHECK(processing_state IN ('RECEIVED','PROCESSING','WAIT_INPUT','WAIT_RULE','DECIDED','CANCELLED','EXPIRED')),
 operation_ref text NOT NULL,
 original_receipt_ref text,
 created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 completed_at timestamptz,
 PRIMARY KEY(tenant_id,subject_person_id,producer_module,operation_code,idempotency_key_hash),
 UNIQUE(tenant_id,subject_person_id,operation_ref),
 FOREIGN KEY(tenant_id,subject_person_id) REFERENCES fm_v14.m01_subjects(tenant_id,subject_person_id),
 CHECK((processing_state='DECIDED' AND original_receipt_ref IS NOT NULL AND completed_at IS NOT NULL)
    OR (processing_state<>'DECIDED' AND original_receipt_ref IS NULL AND completed_at IS NULL))
);
ALTER TABLE fm_v14.m02_hfg_proposal_batches ENABLE ROW LEVEL SECURITY;
ALTER TABLE fm_v14.m02_hfg_proposal_batches FORCE ROW LEVEL SECURITY;
ALTER TABLE fm_v14.m02_hfg_proposal_items ENABLE ROW LEVEL SECURITY;
ALTER TABLE fm_v14.m02_hfg_proposal_items FORCE ROW LEVEL SECURITY;
ALTER TABLE fm_v14.m02_hfg_item_receipts ENABLE ROW LEVEL SECURITY;
ALTER TABLE fm_v14.m02_hfg_item_receipts FORCE ROW LEVEL SECURITY;
ALTER TABLE fm_v14.m02_hfg_batch_receipts ENABLE ROW LEVEL SECURITY;
ALTER TABLE fm_v14.m02_hfg_batch_receipts FORCE ROW LEVEL SECURITY;
ALTER TABLE fm_v14.m02_hfg_idempotency_keys ENABLE ROW LEVEL SECURITY;
ALTER TABLE fm_v14.m02_hfg_idempotency_keys FORCE ROW LEVEL SECURITY;
CREATE POLICY gdec04_hfg_batch_scope ON fm_v14.m02_hfg_proposal_batches FOR ALL TO fm_v14_m02
 USING(fm_v14.has_scope(tenant_id,subject_person_id,'HEALTH_READ'))
 WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
CREATE POLICY gdec04_hfg_item_scope ON fm_v14.m02_hfg_proposal_items FOR ALL TO fm_v14_m02
 USING(fm_v14.has_scope(tenant_id,subject_person_id,'HEALTH_READ'))
 WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
CREATE POLICY gdec04_hfg_item_receipt_scope ON fm_v14.m02_hfg_item_receipts FOR ALL TO fm_v14_m02
 USING(fm_v14.has_scope(tenant_id,subject_person_id,'HEALTH_READ'))
 WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
CREATE POLICY gdec04_hfg_batch_receipt_scope ON fm_v14.m02_hfg_batch_receipts FOR ALL TO fm_v14_m02
 USING(fm_v14.has_scope(tenant_id,subject_person_id,'HEALTH_READ'))
 WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
CREATE POLICY gdec04_hfg_idempotency_scope ON fm_v14.m02_hfg_idempotency_keys FOR ALL TO fm_v14_m02
 USING(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'))
 WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
REVOKE ALL ON fm_v14.m02_hfg_proposal_batches,fm_v14.m02_hfg_proposal_items,fm_v14.m02_hfg_item_receipts,
 fm_v14.m02_hfg_batch_receipts,fm_v14.m02_hfg_idempotency_keys FROM PUBLIC;
GRANT SELECT,INSERT ON fm_v14.m02_hfg_proposal_batches,fm_v14.m02_hfg_proposal_items,
 fm_v14.m02_hfg_item_receipts,fm_v14.m02_hfg_batch_receipts TO fm_v14_m02;
GRANT SELECT ON fm_v14.m02_hfg_idempotency_keys TO fm_v14_m02;
CREATE TRIGGER gdec04_batch_append_only BEFORE UPDATE OR DELETE ON fm_v14.m02_hfg_proposal_batches
 FOR EACH ROW EXECUTE FUNCTION fm_v14.gdec04_reject_immutable_mutation();
CREATE TRIGGER gdec04_item_append_only BEFORE UPDATE OR DELETE ON fm_v14.m02_hfg_proposal_items
 FOR EACH ROW EXECUTE FUNCTION fm_v14.gdec04_reject_immutable_mutation();
CREATE TRIGGER gdec04_item_receipt_append_only BEFORE UPDATE OR DELETE ON fm_v14.m02_hfg_item_receipts
 FOR EACH ROW EXECUTE FUNCTION fm_v14.gdec04_reject_immutable_mutation();
CREATE TRIGGER gdec04_batch_receipt_append_only BEFORE UPDATE OR DELETE ON fm_v14.m02_hfg_batch_receipts
 FOR EACH ROW EXECUTE FUNCTION fm_v14.gdec04_reject_immutable_mutation();

CREATE OR REPLACE FUNCTION fm_v14.gdec04_reserve_idempotency(
 p_tenant uuid,p_subject uuid,p_producer text,p_operation text,p_key_hash text,p_request_hash text,p_operation_ref text
) RETURNS text LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,fm_v14 AS $$
DECLARE old_hash text; old_state text; old_operation text; old_receipt text;
BEGIN
 IF NOT fm_v14.has_scope(p_tenant,p_subject,'FACT_WRITE') THEN
  RAISE EXCEPTION USING ERRCODE='42501', MESSAGE='FACT_WRITE_SCOPE_REQUIRED';
 END IF;
 INSERT INTO fm_v14.m02_hfg_idempotency_keys(
  tenant_id,subject_person_id,producer_module,operation_code,idempotency_key_hash,request_hash,
  processing_state,operation_ref
 ) VALUES(p_tenant,p_subject,p_producer,p_operation,p_key_hash,p_request_hash,'PROCESSING',p_operation_ref)
 ON CONFLICT DO NOTHING;
 IF FOUND THEN RETURN 'NEW:'||p_operation_ref; END IF;
 SELECT request_hash,processing_state,operation_ref,original_receipt_ref
 INTO old_hash,old_state,old_operation,old_receipt
 FROM fm_v14.m02_hfg_idempotency_keys
 WHERE tenant_id=p_tenant AND subject_person_id=p_subject AND producer_module=p_producer
 AND operation_code=p_operation AND idempotency_key_hash=p_key_hash FOR UPDATE;
 IF NOT FOUND THEN RETURN 'RETRY_LOOKUP'; END IF;
 IF old_hash IS DISTINCT FROM p_request_hash THEN RETURN 'HASH_MISMATCH'; END IF;
 IF old_state='DECIDED' THEN RETURN 'REPLAY:'||old_receipt; END IF;
 IF old_state IN ('CANCELLED','EXPIRED') THEN RETURN 'TERMINAL:'||old_state; END IF;
 RETURN 'PROCESSING:'||old_operation;
END $$;
REVOKE ALL ON FUNCTION fm_v14.gdec04_reserve_idempotency(uuid,uuid,text,text,text,text,text) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION fm_v14.gdec04_reserve_idempotency(uuid,uuid,text,text,text,text,text) TO fm_v14_m02;

CREATE OR REPLACE FUNCTION fm_v14.gdec04_complete_idempotency(
 p_tenant uuid,p_subject uuid,p_producer text,p_operation text,p_key_hash text,p_request_hash text,p_receipt_ref text
) RETURNS text LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,fm_v14 AS $$
DECLARE old_hash text; old_state text; old_receipt text;
BEGIN
 IF NOT fm_v14.has_scope(p_tenant,p_subject,'FACT_WRITE') THEN
  RAISE EXCEPTION USING ERRCODE='42501', MESSAGE='FACT_WRITE_SCOPE_REQUIRED';
 END IF;
 UPDATE fm_v14.m02_hfg_idempotency_keys
 SET processing_state='DECIDED',original_receipt_ref=p_receipt_ref,completed_at=clock_timestamp()
 WHERE tenant_id=p_tenant AND subject_person_id=p_subject AND producer_module=p_producer
 AND operation_code=p_operation AND idempotency_key_hash=p_key_hash
 AND request_hash=p_request_hash
 AND processing_state IN ('RECEIVED','PROCESSING','WAIT_INPUT','WAIT_RULE');
 IF FOUND THEN RETURN 'COMPLETED'; END IF;
 SELECT request_hash,processing_state,original_receipt_ref
 INTO old_hash,old_state,old_receipt
 FROM fm_v14.m02_hfg_idempotency_keys
 WHERE tenant_id=p_tenant AND subject_person_id=p_subject AND producer_module=p_producer
 AND operation_code=p_operation AND idempotency_key_hash=p_key_hash FOR UPDATE;
 IF NOT FOUND THEN RETURN 'NOT_FOUND'; END IF;
 IF old_hash IS DISTINCT FROM p_request_hash THEN RETURN 'HASH_MISMATCH'; END IF;
 IF old_state='DECIDED' AND old_receipt=p_receipt_ref THEN RETURN 'ALREADY_COMPLETED'; END IF;
 RETURN 'INVALID_STATE:'||old_state;
END $$;
REVOKE ALL ON FUNCTION fm_v14.gdec04_complete_idempotency(uuid,uuid,text,text,text,text,text) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION fm_v14.gdec04_complete_idempotency(uuid,uuid,text,text,text,text,text) TO fm_v14_m02;

CREATE OR REPLACE FUNCTION fm_v14.gdec04_transition_idempotency_state(
 p_tenant uuid,p_subject uuid,p_producer text,p_operation text,p_key_hash text,p_request_hash text,p_next_state text
) RETURNS text LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,fm_v14 AS $$
DECLARE old_hash text; old_state text;
BEGIN
 IF NOT fm_v14.has_scope(p_tenant,p_subject,'FACT_WRITE') THEN
  RAISE EXCEPTION USING ERRCODE='42501', MESSAGE='FACT_WRITE_SCOPE_REQUIRED';
 END IF;
 IF p_next_state NOT IN ('RECEIVED','PROCESSING','WAIT_INPUT','WAIT_RULE','CANCELLED','EXPIRED') THEN
  RAISE EXCEPTION USING ERRCODE='22023', MESSAGE='INVALID_IDEMPOTENCY_TRANSITION';
 END IF;
 UPDATE fm_v14.m02_hfg_idempotency_keys
 SET processing_state=p_next_state
 WHERE tenant_id=p_tenant AND subject_person_id=p_subject AND producer_module=p_producer
 AND operation_code=p_operation AND idempotency_key_hash=p_key_hash
 AND request_hash=p_request_hash
 AND processing_state IN ('RECEIVED','PROCESSING','WAIT_INPUT','WAIT_RULE');
 IF FOUND THEN RETURN 'UPDATED:'||p_next_state; END IF;
 SELECT request_hash,processing_state INTO old_hash,old_state
 FROM fm_v14.m02_hfg_idempotency_keys
 WHERE tenant_id=p_tenant AND subject_person_id=p_subject AND producer_module=p_producer
 AND operation_code=p_operation AND idempotency_key_hash=p_key_hash FOR UPDATE;
 IF NOT FOUND THEN RETURN 'NOT_FOUND'; END IF;
 IF old_hash IS DISTINCT FROM p_request_hash THEN RETURN 'HASH_MISMATCH'; END IF;
 IF old_state=p_next_state THEN RETURN 'UNCHANGED:'||old_state; END IF;
 RETURN 'INVALID_STATE:'||old_state;
END $$;
REVOKE ALL ON FUNCTION fm_v14.gdec04_transition_idempotency_state(uuid,uuid,text,text,text,text,text) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION fm_v14.gdec04_transition_idempotency_state(uuid,uuid,text,text,text,text,text) TO fm_v14_m02;

CREATE OR REPLACE FUNCTION fm_v14.gdec04_assert_registered_event(p_event_type text,p_schema_version integer,p_payload jsonb)
RETURNS void LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,fm_v14 AS $$
DECLARE k text;
BEGIN
 IF p_event_type<>'m00.test.echo' OR p_schema_version<>1 THEN
  RAISE EXCEPTION USING ERRCODE='P0001', MESSAGE='UNREGISTERED_EVENT';
 END IF;
 FOR k IN SELECT jsonb_object_keys(p_payload) LOOP
  IF k NOT IN ('object_ref','aggregate_version','reason_code','authorization_epoch') THEN
   RAISE EXCEPTION USING ERRCODE='P0001', MESSAGE='EVENT_PAYLOAD_FORBIDDEN';
  END IF;
 END LOOP;
END $$;
REVOKE ALL ON FUNCTION fm_v14.gdec04_assert_registered_event(text,integer,jsonb) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION fm_v14.gdec04_assert_registered_event(text,integer,jsonb) TO fm_v14_m00;

-- FACT01/F04 append-only source evidence association.
CREATE TABLE fm_v14.m02_fact_version_sources (
 tenant_id uuid NOT NULL, subject_person_id uuid NOT NULL, fact_version_ref uuid NOT NULL,
 evidence_id uuid NOT NULL, source_role text NOT NULL, linked_by_actor_ref text NOT NULL,
 linked_at timestamptz NOT NULL DEFAULT clock_timestamp(), reason_code text NOT NULL,
 PRIMARY KEY(tenant_id,fact_version_ref,evidence_id),
 FOREIGN KEY(tenant_id,evidence_id) REFERENCES fm_v14.m02_fact_source_evidence(tenant_id,evidence_id),
 FOREIGN KEY(tenant_id,subject_person_id) REFERENCES fm_v14.m01_subjects(tenant_id,subject_person_id)
);
ALTER TABLE fm_v14.m02_fact_version_sources ENABLE ROW LEVEL SECURITY;
ALTER TABLE fm_v14.m02_fact_version_sources FORCE ROW LEVEL SECURITY;
CREATE POLICY gdec04_fact_version_sources_scope ON fm_v14.m02_fact_version_sources FOR ALL TO fm_v14_m02
 USING(fm_v14.has_scope(tenant_id,subject_person_id,'HEALTH_READ'))
 WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
REVOKE ALL ON fm_v14.m02_fact_version_sources FROM PUBLIC;
GRANT SELECT,INSERT ON fm_v14.m02_fact_version_sources TO fm_v14_m02;
CREATE TRIGGER gdec04_fact_version_sources_append_only BEFORE UPDATE OR DELETE ON fm_v14.m02_fact_version_sources
 FOR EACH ROW EXECUTE FUNCTION fm_v14.gdec04_reject_immutable_mutation();
),
 resolution_code text NOT NULL CHECK(resolution_code IN ('MATCHED_COMMITTED','MATCHED_NOT_COMMITTED','STILL_PROCESSING','HASH_MISMATCH','MANUAL_REVIEW','NOT_FOUND_WITHIN_RETENTION')),
 original_receipt_ref text CHECK(original_receipt_ref IS NULL OR length(original_receipt_ref)<=160),
 fact_version_ref text CHECK(fact_version_ref IS NULL OR length(fact_version_ref)<=160),
 event_ref text CHECK(event_ref IS NULL OR length(event_ref)<=160),
 actor_ref jsonb NOT NULL CHECK(
  jsonb_typeof(actor_ref)='object'
  AND actor_ref ? 'value'
  AND jsonb_typeof(actor_ref->'value')='string'
  AND length(actor_ref->>'value') BETWEEN 1 AND 128
  AND (actor_ref->>'value') ~ '^[^[:space:]]+
 evidence_refs jsonb NOT NULL DEFAULT '[]'::jsonb
  CHECK(fm_v14.gdec04_is_unique_text_ref_array(evidence_refs)),
 checked_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 PRIMARY KEY(tenant_id,reconciliation_id),
 FOREIGN KEY(tenant_id,subject_person_id) REFERENCES fm_v14.m01_subjects(tenant_id,subject_person_id),
 CHECK((resolution_code='MATCHED_COMMITTED' AND original_receipt_ref IS NOT NULL)
   OR (resolution_code<>'MATCHED_COMMITTED' AND original_receipt_ref IS NULL
       AND fact_version_ref IS NULL AND event_ref IS NULL))
);

-- FORCE RLS on every candidate physical table.
DO $rls$
DECLARE t text;
BEGIN
 FOREACH t IN ARRAY ARRAY[
  'm02r_report_artifacts','m02r_report_artifact_versions','m02r_parse_runs','m02r_parse_run_events','m02r_extracted_fields',
  'm10_daily_records','m10_daily_record_versions','m10_daily_record_heads','m10_device_sync_batches','m10_device_cursors',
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
 FOREACH t IN ARRAY ARRAY['m10_daily_records','m10_daily_record_versions','m10_daily_record_heads','m10_device_sync_batches','m10_device_cursors'] LOOP
  EXECUTE format('CREATE POLICY gdec04_m10_read ON fm_v14.%I FOR SELECT TO fm_v14_m10,fm_v14_m02,fm_v14_m04 USING(fm_v14.has_scope(tenant_id,subject_person_id,''HEALTH_READ''))',t);
 END LOOP;
 FOREACH t IN ARRAY ARRAY['m10_daily_records','m10_daily_record_versions','m10_device_sync_batches','m10_device_cursors'] LOOP
  EXECUTE format('CREATE POLICY gdec04_m10_insert ON fm_v14.%I FOR INSERT TO fm_v14_m10 WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,''FACT_WRITE''))',t);
 END LOOP;
 CREATE POLICY gdec04_m10_head_insert ON fm_v14.m10_daily_record_heads FOR INSERT TO fm_v14_m10
  WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
 CREATE POLICY gdec04_m10_head_update ON fm_v14.m10_daily_record_heads FOR UPDATE TO fm_v14_m10
  USING(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'))
  WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
 CREATE POLICY gdec04_m10_cursor_update ON fm_v14.m10_device_cursors FOR UPDATE TO fm_v14_m10
  USING(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'))
  WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
 CREATE POLICY gdec04_hfg_read ON fm_v14.m02_hfg_proposals FOR SELECT TO fm_v14_m02
  USING(fm_v14.has_scope(tenant_id,subject_person_id,'HEALTH_READ'));
 CREATE POLICY gdec04_hfg_insert ON fm_v14.m02_hfg_proposals FOR INSERT TO fm_v14_m02
  WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
 CREATE POLICY gdec04_evidence_read ON fm_v14.m02_fact_source_evidence FOR SELECT TO fm_v14_m02,fm_v14_m02r,fm_v14_m10
  USING(fm_v14.has_scope(tenant_id,subject_person_id,'HEALTH_READ'));
 CREATE POLICY gdec04_evidence_insert ON fm_v14.m02_fact_source_evidence FOR INSERT TO fm_v14_m02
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
 fm_v14.m10_daily_record_heads,fm_v14.m10_device_sync_batches,fm_v14.m10_device_cursors TO fm_v14_m10;
GRANT UPDATE(current_version_ref,current_version_no,updated_at) ON fm_v14.m10_daily_record_heads TO fm_v14_m10;
GRANT SELECT ON fm_v14.m10_daily_records,fm_v14.m10_daily_record_versions,
 fm_v14.m10_daily_record_heads,fm_v14.m10_device_sync_batches TO fm_v14_m02,fm_v14_m04;

CREATE OR REPLACE FUNCTION fm_v14.m10_advance_device_cursor(
 p_tenant uuid,p_subject uuid,p_device_ref text,p_expected_version bigint,p_expected_cursor text,
 p_next_cursor text,p_batch_ref text,p_payload_hash text
) RETURNS text LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,fm_v14 AS $$
DECLARE current_version bigint; current_cursor text;
BEGIN
 IF NOT fm_v14.has_scope(p_tenant,p_subject,'FACT_WRITE') THEN
  RAISE EXCEPTION USING ERRCODE='42501', MESSAGE='FACT_WRITE_SCOPE_REQUIRED';
 END IF;
 IF p_expected_version<0 OR p_next_cursor IS NULL OR p_next_cursor IS NOT DISTINCT FROM p_expected_cursor
    OR p_payload_hash !~ '^[0-9a-f]{64}$' THEN
  RAISE EXCEPTION USING ERRCODE='22023', MESSAGE='INVALID_DEVICE_CURSOR_ADVANCE';
 END IF;
 IF NOT EXISTS(
  SELECT 1 FROM fm_v14.m10_device_sync_batches
  WHERE tenant_id=p_tenant AND subject_person_id=p_subject AND device_ref=p_device_ref
   AND batch_ref=p_batch_ref AND payload_hash=p_payload_hash
   AND cursor_before IS NOT DISTINCT FROM p_expected_cursor AND cursor_after=p_next_cursor
   AND sync_state IN ('COMPLETED','PARTIAL')
 ) THEN RETURN 'BATCH_NOT_CONFIRMED'; END IF;
 UPDATE fm_v14.m10_device_cursors
 SET cursor_value=p_next_cursor,cursor_version=cursor_version+1,
     last_batch_ref=p_batch_ref,last_payload_hash=p_payload_hash,updated_at=clock_timestamp()
 WHERE tenant_id=p_tenant AND subject_person_id=p_subject AND device_ref=p_device_ref
   AND cursor_version=p_expected_version AND cursor_value IS NOT DISTINCT FROM p_expected_cursor;
 IF FOUND THEN RETURN 'ADVANCED:'||(p_expected_version+1)::text; END IF;
 SELECT cursor_version,cursor_value INTO current_version,current_cursor
 FROM fm_v14.m10_device_cursors
 WHERE tenant_id=p_tenant AND subject_person_id=p_subject AND device_ref=p_device_ref FOR UPDATE;
 IF NOT FOUND THEN RETURN 'NOT_FOUND'; END IF;
 RETURN 'STALE_CURSOR:'||current_version::text;
END $$;
REVOKE ALL ON FUNCTION fm_v14.m10_advance_device_cursor(uuid,uuid,text,bigint,text,text,text,text) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION fm_v14.m10_advance_device_cursor(uuid,uuid,text,bigint,text,text,text,text) TO fm_v14_m10;

GRANT SELECT,INSERT ON fm_v14.m02_hfg_proposals TO fm_v14_m02;
GRANT SELECT,INSERT ON fm_v14.m02_fact_source_evidence TO fm_v14_m02;
GRANT SELECT,INSERT ON fm_v14.m02_fact_snapshot_manifests,fm_v14.m02_fact_snapshot_members TO fm_v14_m02;
GRANT SELECT ON fm_v14.m02_fact_snapshot_manifests,fm_v14.m02_fact_snapshot_members TO fm_v14_m04;
GRANT SELECT,INSERT ON fm_v14.m02_hfg_reconciliation_receipts TO fm_v14_m02;


-- GDEC-04 HFG batch/receipt contracts. Candidate-only tables for disposable PG16 tests.
CREATE TABLE fm_v14.m02_hfg_proposal_batches (
 tenant_id uuid NOT NULL, subject_person_id uuid NOT NULL, batch_id uuid NOT NULL,
 batch_version integer NOT NULL CHECK(batch_version>0),
 producer_module text NOT NULL CHECK(producer_module IN ('M02-R','M10','M07','PROFESSIONAL_ENTRY','DEVICE_ADAPTER')),
 operation_code text NOT NULL, source_batch_ref text,
 purpose_ref text NOT NULL, consent_ref text NOT NULL, authorization_epoch bigint NOT NULL CHECK(authorization_epoch>0),
 atomicity_mode text NOT NULL CHECK(atomicity_mode IN ('INDEPENDENT_ITEMS','ALL_OR_NOTHING')),
 item_count integer NOT NULL CHECK(item_count>0),
 idempotency_key_hash text NOT NULL CHECK(idempotency_key_hash ~ '^[0-9a-f]{64}$'),
 request_hash text NOT NULL CHECK(request_hash ~ '^[0-9a-f]{64}$'),
 created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 PRIMARY KEY(tenant_id,batch_id),
 UNIQUE(tenant_id,subject_person_id,batch_id),
 UNIQUE(tenant_id,subject_person_id,producer_module,operation_code,idempotency_key_hash),
 FOREIGN KEY(tenant_id,subject_person_id) REFERENCES fm_v14.m01_subjects(tenant_id,subject_person_id)
);
CREATE TABLE fm_v14.m02_hfg_proposal_items (
 tenant_id uuid NOT NULL, subject_person_id uuid NOT NULL, batch_id uuid NOT NULL,
 item_id uuid NOT NULL, item_index integer NOT NULL CHECK(item_index>0),
 proposal_ref text NOT NULL, proposal_version integer NOT NULL CHECK(proposal_version>0),
 source_module text NOT NULL, source_ref text NOT NULL, source_version_ref text NOT NULL,
 fact_type text NOT NULL, metric_code text NOT NULL, payload_schema_ref text NOT NULL,
 item_payload jsonb NOT NULL CHECK(jsonb_typeof(item_payload)='object'),
 expected_version integer CHECK(expected_version IS NULL OR expected_version>=0),
 request_hash text NOT NULL CHECK(request_hash ~ '^[0-9a-f]{64}$'),
 created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 PRIMARY KEY(tenant_id,batch_id,item_id),
 UNIQUE(tenant_id,subject_person_id,batch_id,item_id),
 UNIQUE(tenant_id,batch_id,item_index),
 FOREIGN KEY(tenant_id,subject_person_id,batch_id) REFERENCES fm_v14.m02_hfg_proposal_batches(tenant_id,subject_person_id,batch_id)
);
CREATE TABLE fm_v14.m02_hfg_item_receipts (
 tenant_id uuid NOT NULL, subject_person_id uuid NOT NULL, receipt_id uuid NOT NULL,
 batch_id uuid NOT NULL, item_id uuid NOT NULL,
 decision_code text NOT NULL CHECK(decision_code IN ('ACCEPTED','NEEDS_VERIFICATION','CONFLICT','REJECTED')),
 reason_codes jsonb NOT NULL DEFAULT '[]'::jsonb CHECK(jsonb_typeof(reason_codes)='array'),
 fact_version_ref uuid, verification_task_ref text, conflict_ticket_ref text,
 audit_ref text NOT NULL, event_ref text,
 receipt_hash text NOT NULL CHECK(receipt_hash ~ '^[0-9a-f]{64}$'),
 created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 PRIMARY KEY(tenant_id,receipt_id),
 UNIQUE(tenant_id,batch_id,item_id),
 FOREIGN KEY(tenant_id,subject_person_id,batch_id,item_id) REFERENCES fm_v14.m02_hfg_proposal_items(tenant_id,subject_person_id,batch_id,item_id),
 CHECK((decision_code='ACCEPTED' AND fact_version_ref IS NOT NULL AND verification_task_ref IS NULL AND conflict_ticket_ref IS NULL)
    OR (decision_code='NEEDS_VERIFICATION' AND fact_version_ref IS NULL AND verification_task_ref IS NOT NULL AND conflict_ticket_ref IS NULL)
    OR (decision_code='CONFLICT' AND fact_version_ref IS NULL AND conflict_ticket_ref IS NOT NULL AND verification_task_ref IS NULL)
    OR (decision_code='REJECTED' AND fact_version_ref IS NULL AND verification_task_ref IS NULL AND conflict_ticket_ref IS NULL))
);
CREATE TABLE fm_v14.m02_hfg_batch_receipts (
 tenant_id uuid NOT NULL, subject_person_id uuid NOT NULL, batch_receipt_id uuid NOT NULL,
 batch_id uuid NOT NULL,
 batch_outcome text NOT NULL CHECK(batch_outcome IN ('ACCEPTED','PARTIAL_ACCEPTED','NO_ACCEPTED_ITEMS','ABORTED','UNKNOWN')),
 item_count integer NOT NULL CHECK(item_count>=0),
 accepted_count integer NOT NULL CHECK(accepted_count>=0),
 verification_count integer NOT NULL CHECK(verification_count>=0),
 conflict_count integer NOT NULL CHECK(conflict_count>=0),
 rejected_count integer NOT NULL CHECK(rejected_count>=0),
 item_receipt_refs jsonb NOT NULL CHECK(jsonb_typeof(item_receipt_refs)='array'),
 receipt_hash text NOT NULL CHECK(receipt_hash ~ '^[0-9a-f]{64}$'),
 created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 PRIMARY KEY(tenant_id,batch_receipt_id),
 UNIQUE(tenant_id,batch_id),
 FOREIGN KEY(tenant_id,subject_person_id,batch_id) REFERENCES fm_v14.m02_hfg_proposal_batches(tenant_id,subject_person_id,batch_id),
 CHECK(item_count=accepted_count+verification_count+conflict_count+rejected_count)
);
CREATE TABLE fm_v14.m02_hfg_idempotency_keys (
 tenant_id uuid NOT NULL, subject_person_id uuid NOT NULL, producer_module text NOT NULL, operation_code text NOT NULL,
 idempotency_key_hash text NOT NULL CHECK(idempotency_key_hash ~ '^[0-9a-f]{64}$'),
 request_hash text NOT NULL CHECK(request_hash ~ '^[0-9a-f]{64}$'),
 processing_state text NOT NULL DEFAULT 'PROCESSING'
  CHECK(processing_state IN ('RECEIVED','PROCESSING','WAIT_INPUT','WAIT_RULE','DECIDED','CANCELLED','EXPIRED')),
 operation_ref text NOT NULL,
 original_receipt_ref text,
 created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 completed_at timestamptz,
 PRIMARY KEY(tenant_id,subject_person_id,producer_module,operation_code,idempotency_key_hash),
 UNIQUE(tenant_id,subject_person_id,operation_ref),
 FOREIGN KEY(tenant_id,subject_person_id) REFERENCES fm_v14.m01_subjects(tenant_id,subject_person_id),
 CHECK((processing_state='DECIDED' AND original_receipt_ref IS NOT NULL AND completed_at IS NOT NULL)
    OR (processing_state<>'DECIDED' AND original_receipt_ref IS NULL AND completed_at IS NULL))
);
ALTER TABLE fm_v14.m02_hfg_proposal_batches ENABLE ROW LEVEL SECURITY;
ALTER TABLE fm_v14.m02_hfg_proposal_batches FORCE ROW LEVEL SECURITY;
ALTER TABLE fm_v14.m02_hfg_proposal_items ENABLE ROW LEVEL SECURITY;
ALTER TABLE fm_v14.m02_hfg_proposal_items FORCE ROW LEVEL SECURITY;
ALTER TABLE fm_v14.m02_hfg_item_receipts ENABLE ROW LEVEL SECURITY;
ALTER TABLE fm_v14.m02_hfg_item_receipts FORCE ROW LEVEL SECURITY;
ALTER TABLE fm_v14.m02_hfg_batch_receipts ENABLE ROW LEVEL SECURITY;
ALTER TABLE fm_v14.m02_hfg_batch_receipts FORCE ROW LEVEL SECURITY;
ALTER TABLE fm_v14.m02_hfg_idempotency_keys ENABLE ROW LEVEL SECURITY;
ALTER TABLE fm_v14.m02_hfg_idempotency_keys FORCE ROW LEVEL SECURITY;
CREATE POLICY gdec04_hfg_batch_scope ON fm_v14.m02_hfg_proposal_batches FOR ALL TO fm_v14_m02
 USING(fm_v14.has_scope(tenant_id,subject_person_id,'HEALTH_READ'))
 WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
CREATE POLICY gdec04_hfg_item_scope ON fm_v14.m02_hfg_proposal_items FOR ALL TO fm_v14_m02
 USING(fm_v14.has_scope(tenant_id,subject_person_id,'HEALTH_READ'))
 WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
CREATE POLICY gdec04_hfg_item_receipt_scope ON fm_v14.m02_hfg_item_receipts FOR ALL TO fm_v14_m02
 USING(fm_v14.has_scope(tenant_id,subject_person_id,'HEALTH_READ'))
 WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
CREATE POLICY gdec04_hfg_batch_receipt_scope ON fm_v14.m02_hfg_batch_receipts FOR ALL TO fm_v14_m02
 USING(fm_v14.has_scope(tenant_id,subject_person_id,'HEALTH_READ'))
 WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
CREATE POLICY gdec04_hfg_idempotency_scope ON fm_v14.m02_hfg_idempotency_keys FOR ALL TO fm_v14_m02
 USING(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'))
 WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
REVOKE ALL ON fm_v14.m02_hfg_proposal_batches,fm_v14.m02_hfg_proposal_items,fm_v14.m02_hfg_item_receipts,
 fm_v14.m02_hfg_batch_receipts,fm_v14.m02_hfg_idempotency_keys FROM PUBLIC;
GRANT SELECT,INSERT ON fm_v14.m02_hfg_proposal_batches,fm_v14.m02_hfg_proposal_items,
 fm_v14.m02_hfg_item_receipts,fm_v14.m02_hfg_batch_receipts TO fm_v14_m02;
GRANT SELECT ON fm_v14.m02_hfg_idempotency_keys TO fm_v14_m02;
CREATE TRIGGER gdec04_batch_append_only BEFORE UPDATE OR DELETE ON fm_v14.m02_hfg_proposal_batches
 FOR EACH ROW EXECUTE FUNCTION fm_v14.gdec04_reject_immutable_mutation();
CREATE TRIGGER gdec04_item_append_only BEFORE UPDATE OR DELETE ON fm_v14.m02_hfg_proposal_items
 FOR EACH ROW EXECUTE FUNCTION fm_v14.gdec04_reject_immutable_mutation();
CREATE TRIGGER gdec04_item_receipt_append_only BEFORE UPDATE OR DELETE ON fm_v14.m02_hfg_item_receipts
 FOR EACH ROW EXECUTE FUNCTION fm_v14.gdec04_reject_immutable_mutation();
CREATE TRIGGER gdec04_batch_receipt_append_only BEFORE UPDATE OR DELETE ON fm_v14.m02_hfg_batch_receipts
 FOR EACH ROW EXECUTE FUNCTION fm_v14.gdec04_reject_immutable_mutation();

CREATE OR REPLACE FUNCTION fm_v14.gdec04_reserve_idempotency(
 p_tenant uuid,p_subject uuid,p_producer text,p_operation text,p_key_hash text,p_request_hash text,p_operation_ref text
) RETURNS text LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,fm_v14 AS $$
DECLARE old_hash text; old_state text; old_operation text; old_receipt text;
BEGIN
 IF NOT fm_v14.has_scope(p_tenant,p_subject,'FACT_WRITE') THEN
  RAISE EXCEPTION USING ERRCODE='42501', MESSAGE='FACT_WRITE_SCOPE_REQUIRED';
 END IF;
 INSERT INTO fm_v14.m02_hfg_idempotency_keys(
  tenant_id,subject_person_id,producer_module,operation_code,idempotency_key_hash,request_hash,
  processing_state,operation_ref
 ) VALUES(p_tenant,p_subject,p_producer,p_operation,p_key_hash,p_request_hash,'PROCESSING',p_operation_ref)
 ON CONFLICT DO NOTHING;
 IF FOUND THEN RETURN 'NEW:'||p_operation_ref; END IF;
 SELECT request_hash,processing_state,operation_ref,original_receipt_ref
 INTO old_hash,old_state,old_operation,old_receipt
 FROM fm_v14.m02_hfg_idempotency_keys
 WHERE tenant_id=p_tenant AND subject_person_id=p_subject AND producer_module=p_producer
 AND operation_code=p_operation AND idempotency_key_hash=p_key_hash FOR UPDATE;
 IF NOT FOUND THEN RETURN 'RETRY_LOOKUP'; END IF;
 IF old_hash IS DISTINCT FROM p_request_hash THEN RETURN 'HASH_MISMATCH'; END IF;
 IF old_state='DECIDED' THEN RETURN 'REPLAY:'||old_receipt; END IF;
 IF old_state IN ('CANCELLED','EXPIRED') THEN RETURN 'TERMINAL:'||old_state; END IF;
 RETURN 'PROCESSING:'||old_operation;
END $$;
REVOKE ALL ON FUNCTION fm_v14.gdec04_reserve_idempotency(uuid,uuid,text,text,text,text,text) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION fm_v14.gdec04_reserve_idempotency(uuid,uuid,text,text,text,text,text) TO fm_v14_m02;

CREATE OR REPLACE FUNCTION fm_v14.gdec04_complete_idempotency(
 p_tenant uuid,p_subject uuid,p_producer text,p_operation text,p_key_hash text,p_request_hash text,p_receipt_ref text
) RETURNS text LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,fm_v14 AS $$
DECLARE old_hash text; old_state text; old_receipt text;
BEGIN
 IF NOT fm_v14.has_scope(p_tenant,p_subject,'FACT_WRITE') THEN
  RAISE EXCEPTION USING ERRCODE='42501', MESSAGE='FACT_WRITE_SCOPE_REQUIRED';
 END IF;
 UPDATE fm_v14.m02_hfg_idempotency_keys
 SET processing_state='DECIDED',original_receipt_ref=p_receipt_ref,completed_at=clock_timestamp()
 WHERE tenant_id=p_tenant AND subject_person_id=p_subject AND producer_module=p_producer
 AND operation_code=p_operation AND idempotency_key_hash=p_key_hash
 AND request_hash=p_request_hash
 AND processing_state IN ('RECEIVED','PROCESSING','WAIT_INPUT','WAIT_RULE');
 IF FOUND THEN RETURN 'COMPLETED'; END IF;
 SELECT request_hash,processing_state,original_receipt_ref
 INTO old_hash,old_state,old_receipt
 FROM fm_v14.m02_hfg_idempotency_keys
 WHERE tenant_id=p_tenant AND subject_person_id=p_subject AND producer_module=p_producer
 AND operation_code=p_operation AND idempotency_key_hash=p_key_hash FOR UPDATE;
 IF NOT FOUND THEN RETURN 'NOT_FOUND'; END IF;
 IF old_hash IS DISTINCT FROM p_request_hash THEN RETURN 'HASH_MISMATCH'; END IF;
 IF old_state='DECIDED' AND old_receipt=p_receipt_ref THEN RETURN 'ALREADY_COMPLETED'; END IF;
 RETURN 'INVALID_STATE:'||old_state;
END $$;
REVOKE ALL ON FUNCTION fm_v14.gdec04_complete_idempotency(uuid,uuid,text,text,text,text,text) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION fm_v14.gdec04_complete_idempotency(uuid,uuid,text,text,text,text,text) TO fm_v14_m02;

CREATE OR REPLACE FUNCTION fm_v14.gdec04_transition_idempotency_state(
 p_tenant uuid,p_subject uuid,p_producer text,p_operation text,p_key_hash text,p_request_hash text,p_next_state text
) RETURNS text LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,fm_v14 AS $$
DECLARE old_hash text; old_state text;
BEGIN
 IF NOT fm_v14.has_scope(p_tenant,p_subject,'FACT_WRITE') THEN
  RAISE EXCEPTION USING ERRCODE='42501', MESSAGE='FACT_WRITE_SCOPE_REQUIRED';
 END IF;
 IF p_next_state NOT IN ('RECEIVED','PROCESSING','WAIT_INPUT','WAIT_RULE','CANCELLED','EXPIRED') THEN
  RAISE EXCEPTION USING ERRCODE='22023', MESSAGE='INVALID_IDEMPOTENCY_TRANSITION';
 END IF;
 UPDATE fm_v14.m02_hfg_idempotency_keys
 SET processing_state=p_next_state
 WHERE tenant_id=p_tenant AND subject_person_id=p_subject AND producer_module=p_producer
 AND operation_code=p_operation AND idempotency_key_hash=p_key_hash
 AND request_hash=p_request_hash
 AND processing_state IN ('RECEIVED','PROCESSING','WAIT_INPUT','WAIT_RULE');
 IF FOUND THEN RETURN 'UPDATED:'||p_next_state; END IF;
 SELECT request_hash,processing_state INTO old_hash,old_state
 FROM fm_v14.m02_hfg_idempotency_keys
 WHERE tenant_id=p_tenant AND subject_person_id=p_subject AND producer_module=p_producer
 AND operation_code=p_operation AND idempotency_key_hash=p_key_hash FOR UPDATE;
 IF NOT FOUND THEN RETURN 'NOT_FOUND'; END IF;
 IF old_hash IS DISTINCT FROM p_request_hash THEN RETURN 'HASH_MISMATCH'; END IF;
 IF old_state=p_next_state THEN RETURN 'UNCHANGED:'||old_state; END IF;
 RETURN 'INVALID_STATE:'||old_state;
END $$;
REVOKE ALL ON FUNCTION fm_v14.gdec04_transition_idempotency_state(uuid,uuid,text,text,text,text,text) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION fm_v14.gdec04_transition_idempotency_state(uuid,uuid,text,text,text,text,text) TO fm_v14_m02;

CREATE OR REPLACE FUNCTION fm_v14.gdec04_assert_registered_event(p_event_type text,p_schema_version integer,p_payload jsonb)
RETURNS void LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,fm_v14 AS $$
DECLARE k text;
BEGIN
 IF p_event_type<>'m00.test.echo' OR p_schema_version<>1 THEN
  RAISE EXCEPTION USING ERRCODE='P0001', MESSAGE='UNREGISTERED_EVENT';
 END IF;
 FOR k IN SELECT jsonb_object_keys(p_payload) LOOP
  IF k NOT IN ('object_ref','aggregate_version','reason_code','authorization_epoch') THEN
   RAISE EXCEPTION USING ERRCODE='P0001', MESSAGE='EVENT_PAYLOAD_FORBIDDEN';
  END IF;
 END LOOP;
END $$;
REVOKE ALL ON FUNCTION fm_v14.gdec04_assert_registered_event(text,integer,jsonb) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION fm_v14.gdec04_assert_registered_event(text,integer,jsonb) TO fm_v14_m00;

-- FACT01/F04 append-only source evidence association.
CREATE TABLE fm_v14.m02_fact_version_sources (
 tenant_id uuid NOT NULL, subject_person_id uuid NOT NULL, fact_version_ref uuid NOT NULL,
 evidence_id uuid NOT NULL, source_role text NOT NULL, linked_by_actor_ref text NOT NULL,
 linked_at timestamptz NOT NULL DEFAULT clock_timestamp(), reason_code text NOT NULL,
 PRIMARY KEY(tenant_id,fact_version_ref,evidence_id),
 FOREIGN KEY(tenant_id,evidence_id) REFERENCES fm_v14.m02_fact_source_evidence(tenant_id,evidence_id),
 FOREIGN KEY(tenant_id,subject_person_id) REFERENCES fm_v14.m01_subjects(tenant_id,subject_person_id)
);
ALTER TABLE fm_v14.m02_fact_version_sources ENABLE ROW LEVEL SECURITY;
ALTER TABLE fm_v14.m02_fact_version_sources FORCE ROW LEVEL SECURITY;
CREATE POLICY gdec04_fact_version_sources_scope ON fm_v14.m02_fact_version_sources FOR ALL TO fm_v14_m02
 USING(fm_v14.has_scope(tenant_id,subject_person_id,'HEALTH_READ'))
 WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
REVOKE ALL ON fm_v14.m02_fact_version_sources FROM PUBLIC;
GRANT SELECT,INSERT ON fm_v14.m02_fact_version_sources TO fm_v14_m02;
CREATE TRIGGER gdec04_fact_version_sources_append_only BEFORE UPDATE OR DELETE ON fm_v14.m02_fact_version_sources
 FOR EACH ROW EXECUTE FUNCTION fm_v14.gdec04_reject_immutable_mutation();

  AND (NOT (actor_ref ? 'kind') OR actor_ref->>'kind'='ACTOR')
  AND actor_ref - 'kind' - 'value' = '{}'::jsonb
 ),
 evidence_refs jsonb NOT NULL DEFAULT '[]'::jsonb
  CHECK(fm_v14.gdec04_is_unique_text_ref_array(evidence_refs)),
 checked_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 PRIMARY KEY(tenant_id,reconciliation_id),
 FOREIGN KEY(tenant_id,subject_person_id) REFERENCES fm_v14.m01_subjects(tenant_id,subject_person_id),
 CHECK((resolution_code='MATCHED_COMMITTED' AND original_receipt_ref IS NOT NULL)
   OR (resolution_code<>'MATCHED_COMMITTED' AND original_receipt_ref IS NULL
       AND fact_version_ref IS NULL AND event_ref IS NULL))
);

-- FORCE RLS on every candidate physical table.
DO $rls$
DECLARE t text;
BEGIN
 FOREACH t IN ARRAY ARRAY[
  'm02r_report_artifacts','m02r_report_artifact_versions','m02r_parse_runs','m02r_parse_run_events','m02r_extracted_fields',
  'm10_daily_records','m10_daily_record_versions','m10_daily_record_heads','m10_device_sync_batches','m10_device_cursors',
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
 FOREACH t IN ARRAY ARRAY['m10_daily_records','m10_daily_record_versions','m10_daily_record_heads','m10_device_sync_batches','m10_device_cursors'] LOOP
  EXECUTE format('CREATE POLICY gdec04_m10_read ON fm_v14.%I FOR SELECT TO fm_v14_m10,fm_v14_m02,fm_v14_m04 USING(fm_v14.has_scope(tenant_id,subject_person_id,''HEALTH_READ''))',t);
 END LOOP;
 FOREACH t IN ARRAY ARRAY['m10_daily_records','m10_daily_record_versions','m10_device_sync_batches','m10_device_cursors'] LOOP
  EXECUTE format('CREATE POLICY gdec04_m10_insert ON fm_v14.%I FOR INSERT TO fm_v14_m10 WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,''FACT_WRITE''))',t);
 END LOOP;
 CREATE POLICY gdec04_m10_head_insert ON fm_v14.m10_daily_record_heads FOR INSERT TO fm_v14_m10
  WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
 CREATE POLICY gdec04_m10_head_update ON fm_v14.m10_daily_record_heads FOR UPDATE TO fm_v14_m10
  USING(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'))
  WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
 CREATE POLICY gdec04_m10_cursor_update ON fm_v14.m10_device_cursors FOR UPDATE TO fm_v14_m10
  USING(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'))
  WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
 CREATE POLICY gdec04_hfg_read ON fm_v14.m02_hfg_proposals FOR SELECT TO fm_v14_m02
  USING(fm_v14.has_scope(tenant_id,subject_person_id,'HEALTH_READ'));
 CREATE POLICY gdec04_hfg_insert ON fm_v14.m02_hfg_proposals FOR INSERT TO fm_v14_m02
  WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
 CREATE POLICY gdec04_evidence_read ON fm_v14.m02_fact_source_evidence FOR SELECT TO fm_v14_m02,fm_v14_m02r,fm_v14_m10
  USING(fm_v14.has_scope(tenant_id,subject_person_id,'HEALTH_READ'));
 CREATE POLICY gdec04_evidence_insert ON fm_v14.m02_fact_source_evidence FOR INSERT TO fm_v14_m02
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
 fm_v14.m10_daily_record_heads,fm_v14.m10_device_sync_batches,fm_v14.m10_device_cursors TO fm_v14_m10;
GRANT UPDATE(current_version_ref,current_version_no,updated_at) ON fm_v14.m10_daily_record_heads TO fm_v14_m10;
GRANT SELECT ON fm_v14.m10_daily_records,fm_v14.m10_daily_record_versions,
 fm_v14.m10_daily_record_heads,fm_v14.m10_device_sync_batches TO fm_v14_m02,fm_v14_m04;

CREATE OR REPLACE FUNCTION fm_v14.m10_advance_device_cursor(
 p_tenant uuid,p_subject uuid,p_device_ref text,p_expected_version bigint,p_expected_cursor text,
 p_next_cursor text,p_batch_ref text,p_payload_hash text
) RETURNS text LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,fm_v14 AS $$
DECLARE current_version bigint; current_cursor text;
BEGIN
 IF NOT fm_v14.has_scope(p_tenant,p_subject,'FACT_WRITE') THEN
  RAISE EXCEPTION USING ERRCODE='42501', MESSAGE='FACT_WRITE_SCOPE_REQUIRED';
 END IF;
 IF p_expected_version<0 OR p_next_cursor IS NULL OR p_next_cursor IS NOT DISTINCT FROM p_expected_cursor
    OR p_payload_hash !~ '^[0-9a-f]{64}$' THEN
  RAISE EXCEPTION USING ERRCODE='22023', MESSAGE='INVALID_DEVICE_CURSOR_ADVANCE';
 END IF;
 IF NOT EXISTS(
  SELECT 1 FROM fm_v14.m10_device_sync_batches
  WHERE tenant_id=p_tenant AND subject_person_id=p_subject AND device_ref=p_device_ref
   AND batch_ref=p_batch_ref AND payload_hash=p_payload_hash
   AND cursor_before IS NOT DISTINCT FROM p_expected_cursor AND cursor_after=p_next_cursor
   AND sync_state IN ('COMPLETED','PARTIAL')
 ) THEN RETURN 'BATCH_NOT_CONFIRMED'; END IF;
 UPDATE fm_v14.m10_device_cursors
 SET cursor_value=p_next_cursor,cursor_version=cursor_version+1,
     last_batch_ref=p_batch_ref,last_payload_hash=p_payload_hash,updated_at=clock_timestamp()
 WHERE tenant_id=p_tenant AND subject_person_id=p_subject AND device_ref=p_device_ref
   AND cursor_version=p_expected_version AND cursor_value IS NOT DISTINCT FROM p_expected_cursor;
 IF FOUND THEN RETURN 'ADVANCED:'||(p_expected_version+1)::text; END IF;
 SELECT cursor_version,cursor_value INTO current_version,current_cursor
 FROM fm_v14.m10_device_cursors
 WHERE tenant_id=p_tenant AND subject_person_id=p_subject AND device_ref=p_device_ref FOR UPDATE;
 IF NOT FOUND THEN RETURN 'NOT_FOUND'; END IF;
 RETURN 'STALE_CURSOR:'||current_version::text;
END $$;
REVOKE ALL ON FUNCTION fm_v14.m10_advance_device_cursor(uuid,uuid,text,bigint,text,text,text,text) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION fm_v14.m10_advance_device_cursor(uuid,uuid,text,bigint,text,text,text,text) TO fm_v14_m10;

GRANT SELECT,INSERT ON fm_v14.m02_hfg_proposals TO fm_v14_m02;
GRANT SELECT,INSERT ON fm_v14.m02_fact_source_evidence TO fm_v14_m02;
GRANT SELECT,INSERT ON fm_v14.m02_fact_snapshot_manifests,fm_v14.m02_fact_snapshot_members TO fm_v14_m02;
GRANT SELECT ON fm_v14.m02_fact_snapshot_manifests,fm_v14.m02_fact_snapshot_members TO fm_v14_m04;
GRANT SELECT,INSERT ON fm_v14.m02_hfg_reconciliation_receipts TO fm_v14_m02;


-- GDEC-04 HFG batch/receipt contracts. Candidate-only tables for disposable PG16 tests.
CREATE TABLE fm_v14.m02_hfg_proposal_batches (
 tenant_id uuid NOT NULL, subject_person_id uuid NOT NULL, batch_id uuid NOT NULL,
 batch_version integer NOT NULL CHECK(batch_version>0),
 producer_module text NOT NULL CHECK(producer_module IN ('M02-R','M10','M07','PROFESSIONAL_ENTRY','DEVICE_ADAPTER')),
 operation_code text NOT NULL, source_batch_ref text,
 purpose_ref text NOT NULL, consent_ref text NOT NULL, authorization_epoch bigint NOT NULL CHECK(authorization_epoch>0),
 atomicity_mode text NOT NULL CHECK(atomicity_mode IN ('INDEPENDENT_ITEMS','ALL_OR_NOTHING')),
 item_count integer NOT NULL CHECK(item_count>0),
 idempotency_key_hash text NOT NULL CHECK(idempotency_key_hash ~ '^[0-9a-f]{64}$'),
 request_hash text NOT NULL CHECK(request_hash ~ '^[0-9a-f]{64}$'),
 created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 PRIMARY KEY(tenant_id,batch_id),
 UNIQUE(tenant_id,subject_person_id,batch_id),
 UNIQUE(tenant_id,subject_person_id,producer_module,operation_code,idempotency_key_hash),
 FOREIGN KEY(tenant_id,subject_person_id) REFERENCES fm_v14.m01_subjects(tenant_id,subject_person_id)
);
CREATE TABLE fm_v14.m02_hfg_proposal_items (
 tenant_id uuid NOT NULL, subject_person_id uuid NOT NULL, batch_id uuid NOT NULL,
 item_id uuid NOT NULL, item_index integer NOT NULL CHECK(item_index>0),
 proposal_ref text NOT NULL, proposal_version integer NOT NULL CHECK(proposal_version>0),
 source_module text NOT NULL, source_ref text NOT NULL, source_version_ref text NOT NULL,
 fact_type text NOT NULL, metric_code text NOT NULL, payload_schema_ref text NOT NULL,
 item_payload jsonb NOT NULL CHECK(jsonb_typeof(item_payload)='object'),
 expected_version integer CHECK(expected_version IS NULL OR expected_version>=0),
 request_hash text NOT NULL CHECK(request_hash ~ '^[0-9a-f]{64}$'),
 created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 PRIMARY KEY(tenant_id,batch_id,item_id),
 UNIQUE(tenant_id,subject_person_id,batch_id,item_id),
 UNIQUE(tenant_id,batch_id,item_index),
 FOREIGN KEY(tenant_id,subject_person_id,batch_id) REFERENCES fm_v14.m02_hfg_proposal_batches(tenant_id,subject_person_id,batch_id)
);
CREATE TABLE fm_v14.m02_hfg_item_receipts (
 tenant_id uuid NOT NULL, subject_person_id uuid NOT NULL, receipt_id uuid NOT NULL,
 batch_id uuid NOT NULL, item_id uuid NOT NULL,
 decision_code text NOT NULL CHECK(decision_code IN ('ACCEPTED','NEEDS_VERIFICATION','CONFLICT','REJECTED')),
 reason_codes jsonb NOT NULL DEFAULT '[]'::jsonb CHECK(jsonb_typeof(reason_codes)='array'),
 fact_version_ref uuid, verification_task_ref text, conflict_ticket_ref text,
 audit_ref text NOT NULL, event_ref text,
 receipt_hash text NOT NULL CHECK(receipt_hash ~ '^[0-9a-f]{64}$'),
 created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 PRIMARY KEY(tenant_id,receipt_id),
 UNIQUE(tenant_id,batch_id,item_id),
 FOREIGN KEY(tenant_id,subject_person_id,batch_id,item_id) REFERENCES fm_v14.m02_hfg_proposal_items(tenant_id,subject_person_id,batch_id,item_id),
 CHECK((decision_code='ACCEPTED' AND fact_version_ref IS NOT NULL AND verification_task_ref IS NULL AND conflict_ticket_ref IS NULL)
    OR (decision_code='NEEDS_VERIFICATION' AND fact_version_ref IS NULL AND verification_task_ref IS NOT NULL AND conflict_ticket_ref IS NULL)
    OR (decision_code='CONFLICT' AND fact_version_ref IS NULL AND conflict_ticket_ref IS NOT NULL AND verification_task_ref IS NULL)
    OR (decision_code='REJECTED' AND fact_version_ref IS NULL AND verification_task_ref IS NULL AND conflict_ticket_ref IS NULL))
);
CREATE TABLE fm_v14.m02_hfg_batch_receipts (
 tenant_id uuid NOT NULL, subject_person_id uuid NOT NULL, batch_receipt_id uuid NOT NULL,
 batch_id uuid NOT NULL,
 batch_outcome text NOT NULL CHECK(batch_outcome IN ('ACCEPTED','PARTIAL_ACCEPTED','NO_ACCEPTED_ITEMS','ABORTED','UNKNOWN')),
 item_count integer NOT NULL CHECK(item_count>=0),
 accepted_count integer NOT NULL CHECK(accepted_count>=0),
 verification_count integer NOT NULL CHECK(verification_count>=0),
 conflict_count integer NOT NULL CHECK(conflict_count>=0),
 rejected_count integer NOT NULL CHECK(rejected_count>=0),
 item_receipt_refs jsonb NOT NULL CHECK(jsonb_typeof(item_receipt_refs)='array'),
 receipt_hash text NOT NULL CHECK(receipt_hash ~ '^[0-9a-f]{64}$'),
 created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 PRIMARY KEY(tenant_id,batch_receipt_id),
 UNIQUE(tenant_id,batch_id),
 FOREIGN KEY(tenant_id,subject_person_id,batch_id) REFERENCES fm_v14.m02_hfg_proposal_batches(tenant_id,subject_person_id,batch_id),
 CHECK(item_count=accepted_count+verification_count+conflict_count+rejected_count)
);
CREATE TABLE fm_v14.m02_hfg_idempotency_keys (
 tenant_id uuid NOT NULL, subject_person_id uuid NOT NULL, producer_module text NOT NULL, operation_code text NOT NULL,
 idempotency_key_hash text NOT NULL CHECK(idempotency_key_hash ~ '^[0-9a-f]{64}$'),
 request_hash text NOT NULL CHECK(request_hash ~ '^[0-9a-f]{64}$'),
 processing_state text NOT NULL DEFAULT 'PROCESSING'
  CHECK(processing_state IN ('RECEIVED','PROCESSING','WAIT_INPUT','WAIT_RULE','DECIDED','CANCELLED','EXPIRED')),
 operation_ref text NOT NULL,
 original_receipt_ref text,
 created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 completed_at timestamptz,
 PRIMARY KEY(tenant_id,subject_person_id,producer_module,operation_code,idempotency_key_hash),
 UNIQUE(tenant_id,subject_person_id,operation_ref),
 FOREIGN KEY(tenant_id,subject_person_id) REFERENCES fm_v14.m01_subjects(tenant_id,subject_person_id),
 CHECK((processing_state='DECIDED' AND original_receipt_ref IS NOT NULL AND completed_at IS NOT NULL)
    OR (processing_state<>'DECIDED' AND original_receipt_ref IS NULL AND completed_at IS NULL))
);
ALTER TABLE fm_v14.m02_hfg_proposal_batches ENABLE ROW LEVEL SECURITY;
ALTER TABLE fm_v14.m02_hfg_proposal_batches FORCE ROW LEVEL SECURITY;
ALTER TABLE fm_v14.m02_hfg_proposal_items ENABLE ROW LEVEL SECURITY;
ALTER TABLE fm_v14.m02_hfg_proposal_items FORCE ROW LEVEL SECURITY;
ALTER TABLE fm_v14.m02_hfg_item_receipts ENABLE ROW LEVEL SECURITY;
ALTER TABLE fm_v14.m02_hfg_item_receipts FORCE ROW LEVEL SECURITY;
ALTER TABLE fm_v14.m02_hfg_batch_receipts ENABLE ROW LEVEL SECURITY;
ALTER TABLE fm_v14.m02_hfg_batch_receipts FORCE ROW LEVEL SECURITY;
ALTER TABLE fm_v14.m02_hfg_idempotency_keys ENABLE ROW LEVEL SECURITY;
ALTER TABLE fm_v14.m02_hfg_idempotency_keys FORCE ROW LEVEL SECURITY;
CREATE POLICY gdec04_hfg_batch_scope ON fm_v14.m02_hfg_proposal_batches FOR ALL TO fm_v14_m02
 USING(fm_v14.has_scope(tenant_id,subject_person_id,'HEALTH_READ'))
 WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
CREATE POLICY gdec04_hfg_item_scope ON fm_v14.m02_hfg_proposal_items FOR ALL TO fm_v14_m02
 USING(fm_v14.has_scope(tenant_id,subject_person_id,'HEALTH_READ'))
 WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
CREATE POLICY gdec04_hfg_item_receipt_scope ON fm_v14.m02_hfg_item_receipts FOR ALL TO fm_v14_m02
 USING(fm_v14.has_scope(tenant_id,subject_person_id,'HEALTH_READ'))
 WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
CREATE POLICY gdec04_hfg_batch_receipt_scope ON fm_v14.m02_hfg_batch_receipts FOR ALL TO fm_v14_m02
 USING(fm_v14.has_scope(tenant_id,subject_person_id,'HEALTH_READ'))
 WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
CREATE POLICY gdec04_hfg_idempotency_scope ON fm_v14.m02_hfg_idempotency_keys FOR ALL TO fm_v14_m02
 USING(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'))
 WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
REVOKE ALL ON fm_v14.m02_hfg_proposal_batches,fm_v14.m02_hfg_proposal_items,fm_v14.m02_hfg_item_receipts,
 fm_v14.m02_hfg_batch_receipts,fm_v14.m02_hfg_idempotency_keys FROM PUBLIC;
GRANT SELECT,INSERT ON fm_v14.m02_hfg_proposal_batches,fm_v14.m02_hfg_proposal_items,
 fm_v14.m02_hfg_item_receipts,fm_v14.m02_hfg_batch_receipts TO fm_v14_m02;
GRANT SELECT ON fm_v14.m02_hfg_idempotency_keys TO fm_v14_m02;
CREATE TRIGGER gdec04_batch_append_only BEFORE UPDATE OR DELETE ON fm_v14.m02_hfg_proposal_batches
 FOR EACH ROW EXECUTE FUNCTION fm_v14.gdec04_reject_immutable_mutation();
CREATE TRIGGER gdec04_item_append_only BEFORE UPDATE OR DELETE ON fm_v14.m02_hfg_proposal_items
 FOR EACH ROW EXECUTE FUNCTION fm_v14.gdec04_reject_immutable_mutation();
CREATE TRIGGER gdec04_item_receipt_append_only BEFORE UPDATE OR DELETE ON fm_v14.m02_hfg_item_receipts
 FOR EACH ROW EXECUTE FUNCTION fm_v14.gdec04_reject_immutable_mutation();
CREATE TRIGGER gdec04_batch_receipt_append_only BEFORE UPDATE OR DELETE ON fm_v14.m02_hfg_batch_receipts
 FOR EACH ROW EXECUTE FUNCTION fm_v14.gdec04_reject_immutable_mutation();

CREATE OR REPLACE FUNCTION fm_v14.gdec04_reserve_idempotency(
 p_tenant uuid,p_subject uuid,p_producer text,p_operation text,p_key_hash text,p_request_hash text,p_operation_ref text
) RETURNS text LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,fm_v14 AS $$
DECLARE old_hash text; old_state text; old_operation text; old_receipt text;
BEGIN
 IF NOT fm_v14.has_scope(p_tenant,p_subject,'FACT_WRITE') THEN
  RAISE EXCEPTION USING ERRCODE='42501', MESSAGE='FACT_WRITE_SCOPE_REQUIRED';
 END IF;
 INSERT INTO fm_v14.m02_hfg_idempotency_keys(
  tenant_id,subject_person_id,producer_module,operation_code,idempotency_key_hash,request_hash,
  processing_state,operation_ref
 ) VALUES(p_tenant,p_subject,p_producer,p_operation,p_key_hash,p_request_hash,'PROCESSING',p_operation_ref)
 ON CONFLICT DO NOTHING;
 IF FOUND THEN RETURN 'NEW:'||p_operation_ref; END IF;
 SELECT request_hash,processing_state,operation_ref,original_receipt_ref
 INTO old_hash,old_state,old_operation,old_receipt
 FROM fm_v14.m02_hfg_idempotency_keys
 WHERE tenant_id=p_tenant AND subject_person_id=p_subject AND producer_module=p_producer
 AND operation_code=p_operation AND idempotency_key_hash=p_key_hash FOR UPDATE;
 IF NOT FOUND THEN RETURN 'RETRY_LOOKUP'; END IF;
 IF old_hash IS DISTINCT FROM p_request_hash THEN RETURN 'HASH_MISMATCH'; END IF;
 IF old_state='DECIDED' THEN RETURN 'REPLAY:'||old_receipt; END IF;
 IF old_state IN ('CANCELLED','EXPIRED') THEN RETURN 'TERMINAL:'||old_state; END IF;
 RETURN 'PROCESSING:'||old_operation;
END $$;
REVOKE ALL ON FUNCTION fm_v14.gdec04_reserve_idempotency(uuid,uuid,text,text,text,text,text) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION fm_v14.gdec04_reserve_idempotency(uuid,uuid,text,text,text,text,text) TO fm_v14_m02;

CREATE OR REPLACE FUNCTION fm_v14.gdec04_complete_idempotency(
 p_tenant uuid,p_subject uuid,p_producer text,p_operation text,p_key_hash text,p_request_hash text,p_receipt_ref text
) RETURNS text LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,fm_v14 AS $$
DECLARE old_hash text; old_state text; old_receipt text;
BEGIN
 IF NOT fm_v14.has_scope(p_tenant,p_subject,'FACT_WRITE') THEN
  RAISE EXCEPTION USING ERRCODE='42501', MESSAGE='FACT_WRITE_SCOPE_REQUIRED';
 END IF;
 UPDATE fm_v14.m02_hfg_idempotency_keys
 SET processing_state='DECIDED',original_receipt_ref=p_receipt_ref,completed_at=clock_timestamp()
 WHERE tenant_id=p_tenant AND subject_person_id=p_subject AND producer_module=p_producer
 AND operation_code=p_operation AND idempotency_key_hash=p_key_hash
 AND request_hash=p_request_hash
 AND processing_state IN ('RECEIVED','PROCESSING','WAIT_INPUT','WAIT_RULE');
 IF FOUND THEN RETURN 'COMPLETED'; END IF;
 SELECT request_hash,processing_state,original_receipt_ref
 INTO old_hash,old_state,old_receipt
 FROM fm_v14.m02_hfg_idempotency_keys
 WHERE tenant_id=p_tenant AND subject_person_id=p_subject AND producer_module=p_producer
 AND operation_code=p_operation AND idempotency_key_hash=p_key_hash FOR UPDATE;
 IF NOT FOUND THEN RETURN 'NOT_FOUND'; END IF;
 IF old_hash IS DISTINCT FROM p_request_hash THEN RETURN 'HASH_MISMATCH'; END IF;
 IF old_state='DECIDED' AND old_receipt=p_receipt_ref THEN RETURN 'ALREADY_COMPLETED'; END IF;
 RETURN 'INVALID_STATE:'||old_state;
END $$;
REVOKE ALL ON FUNCTION fm_v14.gdec04_complete_idempotency(uuid,uuid,text,text,text,text,text) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION fm_v14.gdec04_complete_idempotency(uuid,uuid,text,text,text,text,text) TO fm_v14_m02;

CREATE OR REPLACE FUNCTION fm_v14.gdec04_transition_idempotency_state(
 p_tenant uuid,p_subject uuid,p_producer text,p_operation text,p_key_hash text,p_request_hash text,p_next_state text
) RETURNS text LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,fm_v14 AS $$
DECLARE old_hash text; old_state text;
BEGIN
 IF NOT fm_v14.has_scope(p_tenant,p_subject,'FACT_WRITE') THEN
  RAISE EXCEPTION USING ERRCODE='42501', MESSAGE='FACT_WRITE_SCOPE_REQUIRED';
 END IF;
 IF p_next_state NOT IN ('RECEIVED','PROCESSING','WAIT_INPUT','WAIT_RULE','CANCELLED','EXPIRED') THEN
  RAISE EXCEPTION USING ERRCODE='22023', MESSAGE='INVALID_IDEMPOTENCY_TRANSITION';
 END IF;
 UPDATE fm_v14.m02_hfg_idempotency_keys
 SET processing_state=p_next_state
 WHERE tenant_id=p_tenant AND subject_person_id=p_subject AND producer_module=p_producer
 AND operation_code=p_operation AND idempotency_key_hash=p_key_hash
 AND request_hash=p_request_hash
 AND processing_state IN ('RECEIVED','PROCESSING','WAIT_INPUT','WAIT_RULE');
 IF FOUND THEN RETURN 'UPDATED:'||p_next_state; END IF;
 SELECT request_hash,processing_state INTO old_hash,old_state
 FROM fm_v14.m02_hfg_idempotency_keys
 WHERE tenant_id=p_tenant AND subject_person_id=p_subject AND producer_module=p_producer
 AND operation_code=p_operation AND idempotency_key_hash=p_key_hash FOR UPDATE;
 IF NOT FOUND THEN RETURN 'NOT_FOUND'; END IF;
 IF old_hash IS DISTINCT FROM p_request_hash THEN RETURN 'HASH_MISMATCH'; END IF;
 IF old_state=p_next_state THEN RETURN 'UNCHANGED:'||old_state; END IF;
 RETURN 'INVALID_STATE:'||old_state;
END $$;
REVOKE ALL ON FUNCTION fm_v14.gdec04_transition_idempotency_state(uuid,uuid,text,text,text,text,text) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION fm_v14.gdec04_transition_idempotency_state(uuid,uuid,text,text,text,text,text) TO fm_v14_m02;

CREATE OR REPLACE FUNCTION fm_v14.gdec04_assert_registered_event(p_event_type text,p_schema_version integer,p_payload jsonb)
RETURNS void LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,fm_v14 AS $$
DECLARE k text;
BEGIN
 IF p_event_type<>'m00.test.echo' OR p_schema_version<>1 THEN
  RAISE EXCEPTION USING ERRCODE='P0001', MESSAGE='UNREGISTERED_EVENT';
 END IF;
 FOR k IN SELECT jsonb_object_keys(p_payload) LOOP
  IF k NOT IN ('object_ref','aggregate_version','reason_code','authorization_epoch') THEN
   RAISE EXCEPTION USING ERRCODE='P0001', MESSAGE='EVENT_PAYLOAD_FORBIDDEN';
  END IF;
 END LOOP;
END $$;
REVOKE ALL ON FUNCTION fm_v14.gdec04_assert_registered_event(text,integer,jsonb) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION fm_v14.gdec04_assert_registered_event(text,integer,jsonb) TO fm_v14_m00;

-- FACT01/F04 append-only source evidence association.
CREATE TABLE fm_v14.m02_fact_version_sources (
 tenant_id uuid NOT NULL, subject_person_id uuid NOT NULL, fact_version_ref uuid NOT NULL,
 evidence_id uuid NOT NULL, source_role text NOT NULL, linked_by_actor_ref text NOT NULL,
 linked_at timestamptz NOT NULL DEFAULT clock_timestamp(), reason_code text NOT NULL,
 PRIMARY KEY(tenant_id,fact_version_ref,evidence_id),
 FOREIGN KEY(tenant_id,evidence_id) REFERENCES fm_v14.m02_fact_source_evidence(tenant_id,evidence_id),
 FOREIGN KEY(tenant_id,subject_person_id) REFERENCES fm_v14.m01_subjects(tenant_id,subject_person_id)
);
ALTER TABLE fm_v14.m02_fact_version_sources ENABLE ROW LEVEL SECURITY;
ALTER TABLE fm_v14.m02_fact_version_sources FORCE ROW LEVEL SECURITY;
CREATE POLICY gdec04_fact_version_sources_scope ON fm_v14.m02_fact_version_sources FOR ALL TO fm_v14_m02
 USING(fm_v14.has_scope(tenant_id,subject_person_id,'HEALTH_READ'))
 WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
REVOKE ALL ON fm_v14.m02_fact_version_sources FROM PUBLIC;
GRANT SELECT,INSERT ON fm_v14.m02_fact_version_sources TO fm_v14_m02;
CREATE TRIGGER gdec04_fact_version_sources_append_only BEFORE UPDATE OR DELETE ON fm_v14.m02_fact_version_sources
 FOR EACH ROW EXECUTE FUNCTION fm_v14.gdec04_reject_immutable_mutation();
