-- GDEC-04 candidate regression. Run only after the M02 candidate DDL in a disposable PG16 DB.
-- This script creates test-only tables in a temporary transaction and rolls everything back.
\set ON_ERROR_STOP on
\encoding UTF8
BEGIN;
DO $guard$
BEGIN
 IF current_database() !~ '^fm_v14_synthetic_gdec04_[a-z0-9_]+$' THEN
   RAISE EXCEPTION 'GDEC04 requires a fresh fm_v14_synthetic_gdec04_* database';
 END IF;
 IF current_setting('server_version_num')::integer NOT BETWEEN 160000 AND 169999 THEN
   RAISE EXCEPTION 'GDEC04 requires PostgreSQL 16';
 END IF;
 IF to_regclass('fm_v14.m02_health_facts') IS NULL OR to_regclass('fm_v14.m00_outbox') IS NULL THEN
   RAISE EXCEPTION 'M02/M00 candidate schema not installed';
 END IF;
 IF EXISTS (
   SELECT 1 FROM information_schema.columns
   WHERE table_schema='fm_v14' AND table_name='m00_outbox'
     AND column_name IN ('metric_code','ingestion_method','fact_type','source_tier',
                         'lab_ref_low','structured_payload_json','tier2b_confirmation')
 ) THEN
   RAISE EXCEPTION 'M00 outbox still contains M02-only fact columns';
 END IF;
END
$guard$;

CREATE SCHEMA gdec04_test;
CREATE TABLE gdec04_test.report_artifacts (
 tenant_ref text NOT NULL, subject_ref text NOT NULL, artifact_ref text NOT NULL,
 artifact_version_ref text NOT NULL, sha256 text NOT NULL CHECK(sha256 ~ '^[0-9a-f]{64}$'),
 object_locator_ref text NOT NULL, received_at timestamptz NOT NULL,
 PRIMARY KEY(tenant_ref,artifact_version_ref),
 UNIQUE(tenant_ref,subject_ref,sha256)
);
CREATE TABLE gdec04_test.parse_runs (
 parse_run_ref text PRIMARY KEY, artifact_version_ref text NOT NULL,
 parser_release_ref text NOT NULL, run_no integer NOT NULL CHECK(run_no>0),
 state text NOT NULL CHECK(state IN ('QUEUED','RUNNING','SUCCEEDED','PARTIAL','NEEDS_REVIEW','FAILED','CANCELLED')),
 UNIQUE(artifact_version_ref,run_no)
);
CREATE TABLE gdec04_test.extracted_fields (
 field_ref text PRIMARY KEY, parse_run_ref text NOT NULL REFERENCES gdec04_test.parse_runs,
 page_index integer NOT NULL CHECK(page_index>0), region_ref text NOT NULL,
 metric_code_candidate text NOT NULL, raw_value_candidate text, raw_unit_candidate text,
 engine_agreement_state text NOT NULL CHECK(engine_agreement_state IN ('MATCH','MISMATCH','OCR_ONLY','VLM_ONLY','NOT_RUN','NOT_COMPARABLE')),
 extraction_confidence numeric NOT NULL CHECK(extraction_confidence BETWEEN 0 AND 1),
 field_state text NOT NULL CHECK(field_state IN ('EXTRACTED','CONSENSUS_MATCH','DISAGREEMENT','UNIT_UNKNOWN','METRIC_UNMAPPED','TIME_UNCERTAIN','NEEDS_HUMAN_CONFIRMATION','VERIFIED_FOR_PROPOSAL','REJECTED'))
);
CREATE TABLE gdec04_test.daily_record_versions (
 tenant_ref text NOT NULL, subject_ref text NOT NULL, record_ref text NOT NULL,
 record_version integer NOT NULL CHECK(record_version>0), record_type text NOT NULL,
 source_origin text NOT NULL, effective_time timestamptz, effective_precision text NOT NULL,
 recorded_at timestamptz NOT NULL, received_at timestamptz NOT NULL,
 idempotency_key text NOT NULL, request_hash text NOT NULL CHECK(request_hash ~ '^[0-9a-f]{64}$'),
 supersedes_ref text, payload jsonb NOT NULL CHECK(jsonb_typeof(payload)='object'),
 PRIMARY KEY(tenant_ref,record_ref,record_version),
 UNIQUE(tenant_ref,subject_ref,idempotency_key)
);
CREATE TABLE gdec04_test.hfg_proposals (
 tenant_ref text NOT NULL, subject_ref text NOT NULL, proposal_ref text NOT NULL,
 idempotency_key text NOT NULL, request_hash text NOT NULL CHECK(request_hash ~ '^[0-9a-f]{64}$'),
 source_ref text NOT NULL, source_version_ref text NOT NULL, state text NOT NULL,
 PRIMARY KEY(tenant_ref,proposal_ref),
 UNIQUE(tenant_ref,subject_ref,idempotency_key)
);
CREATE TABLE gdec04_test.decision_receipts (
 decision_ref text PRIMARY KEY, proposal_ref text NOT NULL,
 request_hash text NOT NULL CHECK(request_hash ~ '^[0-9a-f]{64}$'),
 decision_code text NOT NULL CHECK(decision_code IN ('ACCEPTED','NEEDS_VERIFICATION','CONFLICT','REJECTED')),
 fact_version_ref text, verification_task_ref text, conflict_ticket_ref text,
 CHECK((decision_code='ACCEPTED')=(fact_version_ref IS NOT NULL)),
 CHECK((decision_code='NEEDS_VERIFICATION')=(verification_task_ref IS NOT NULL)),
 CHECK((decision_code='CONFLICT')=(conflict_ticket_ref IS NOT NULL))
);
CREATE TABLE gdec04_test.reconciliation_receipts (
 reconciliation_ref text PRIMARY KEY, idempotency_key_hash text NOT NULL,
 request_hash text NOT NULL, resolution_code text NOT NULL CHECK(resolution_code IN
 ('MATCHED_COMMITTED','MATCHED_NOT_COMMITTED','STILL_PROCESSING','HASH_MISMATCH','MANUAL_REVIEW','NOT_FOUND_WITHIN_RETENTION')),
 checked_at timestamptz NOT NULL
);
CREATE FUNCTION gdec04_test.reject_mutation() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
 RAISE EXCEPTION USING ERRCODE='55000', MESSAGE='APPEND_ONLY_TEST_OBJECT';
END $$;
CREATE TRIGGER report_artifact_immutable BEFORE UPDATE OR DELETE ON gdec04_test.report_artifacts
 FOR EACH ROW EXECUTE FUNCTION gdec04_test.reject_mutation();
CREATE TRIGGER daily_record_immutable BEFORE UPDATE OR DELETE ON gdec04_test.daily_record_versions
 FOR EACH ROW EXECUTE FUNCTION gdec04_test.reject_mutation();
CREATE TRIGGER extracted_field_immutable BEFORE UPDATE OR DELETE ON gdec04_test.extracted_fields
 FOR EACH ROW EXECUTE FUNCTION gdec04_test.reject_mutation();

-- Entirely fictional fixtures; no user or clinical data.
INSERT INTO gdec04_test.report_artifacts VALUES
 ('tenant-syn','subject-syn','artifact-syn','artifact-version-syn',repeat('a',64),'object-locator-syn',clock_timestamp());
INSERT INTO gdec04_test.parse_runs VALUES
 ('parse-run-syn','artifact-version-syn','parser-release-syn',1,'SUCCEEDED');
INSERT INTO gdec04_test.extracted_fields VALUES
 ('field-syn','parse-run-syn',1,'page-1-region-1','SYNTHETIC_METRIC','5.6','synthetic-unit','MATCH',0.99,'CONSENSUS_MATCH');
INSERT INTO gdec04_test.daily_record_versions VALUES
 ('tenant-syn','subject-syn','daily-record-syn',1,'FOOD_INTAKE','USER_SELF_REPORT',clock_timestamp(),'SECOND',
  clock_timestamp(),clock_timestamp(),'daily-key-syn',repeat('b',64),NULL,'{"fixture":"synthetic"}'::jsonb);
INSERT INTO gdec04_test.hfg_proposals VALUES
 ('tenant-syn','subject-syn','proposal-syn','proposal-key-syn',repeat('c',64),'artifact-version-syn','field-syn','SUBMITTED');
INSERT INTO gdec04_test.decision_receipts VALUES
 ('decision-syn','proposal-syn',repeat('c',64),'NEEDS_VERIFICATION',NULL,'verification-task-syn',NULL);
INSERT INTO gdec04_test.reconciliation_receipts VALUES
 ('reconciliation-syn',repeat('d',64),repeat('c',64),'MATCHED_COMMITTED',clock_timestamp());

DO $assert_test_objects$
BEGIN
 IF (SELECT count(*) FROM gdec04_test.report_artifacts)<>1 THEN RAISE EXCEPTION 'G04-PG-001 artifact insert'; END IF;
 IF (SELECT count(*) FROM gdec04_test.extracted_fields WHERE engine_agreement_state='MATCH')<>1 THEN RAISE EXCEPTION 'G04-PG-002 extraction field'; END IF;
 IF (SELECT count(*) FROM gdec04_test.daily_record_versions)<>1 THEN RAISE EXCEPTION 'G04-PG-003 daily record'; END IF;
 IF (SELECT count(*) FROM gdec04_test.hfg_proposals)<>1 THEN RAISE EXCEPTION 'G04-PG-004 proposal'; END IF;
 IF (SELECT count(*) FROM gdec04_test.decision_receipts WHERE decision_code='NEEDS_VERIFICATION')<>1 THEN RAISE EXCEPTION 'G04-PG-005 decision'; END IF;
 IF (SELECT count(*) FROM gdec04_test.reconciliation_receipts WHERE resolution_code='MATCHED_COMMITTED')<>1 THEN RAISE EXCEPTION 'G04-PG-006 reconciliation'; END IF;
 BEGIN
  UPDATE gdec04_test.daily_record_versions SET payload='{"changed":true}'::jsonb;
  RAISE EXCEPTION 'G04-PG-007 append-only trigger did not fire';
 EXCEPTION WHEN SQLSTATE '55000' THEN NULL;
 END;
 BEGIN
  INSERT INTO gdec04_test.report_artifacts VALUES
   ('tenant-syn','subject-syn','artifact-duplicate','artifact-version-duplicate',repeat('a',64),'object-duplicate',clock_timestamp());
  RAISE EXCEPTION 'G04-PG-008 duplicate artifact hash unexpectedly accepted';
 EXCEPTION WHEN unique_violation THEN NULL;
 END;
 BEGIN
  INSERT INTO gdec04_test.hfg_proposals VALUES
   ('tenant-syn','subject-syn','proposal-duplicate','proposal-key-syn',repeat('e',64),'artifact-version-syn','field-syn','SUBMITTED');
  RAISE EXCEPTION 'G04-PG-009 same idempotency key unexpectedly accepted';
 EXCEPTION WHEN unique_violation THEN NULL;
 END;
END
$assert_test_objects$;

-- Apply the proposed M02-R/M10/HFG/FACT03/FACT05 physical contract fixture.
-- It is confined to this transaction and the synthetic PG16 database.
\ir gdec04_candidate_schema.sql

-- M02 FACT01 + FACT02 + M00 same-transaction integration using synthetic identities.
INSERT INTO fm_v14.m01_subjects VALUES
 ('00000000-0000-4000-8000-000000000001','00000000-0000-4000-8000-000000000011','gdec04-synthetic-subject',1);
INSERT INTO fm_v14.m01_authorization_barriers(tenant_id,subject_person_id)
 VALUES('00000000-0000-4000-8000-000000000001','00000000-0000-4000-8000-000000000011');
INSERT INTO fm_v14.m01_consents(tenant_id,consent_id,subject_person_id,grantee_actor_ref,purpose,consent_scope,
 consent_version,status,policy_release_ref,eligibility_ref,eligibility_valid_until,valid_from,valid_until)
 VALUES('00000000-0000-4000-8000-000000000001','00000000-0000-4000-8000-000000000033',
 '00000000-0000-4000-8000-000000000011','gdec04-synthetic-actor','GDEC04_SYNTHETIC',
 ARRAY['HEALTH_READ','FACT_WRITE'],1,'ACTIVE','gdec04-policy','gdec04-eligibility',
 clock_timestamp()+interval '1 hour',clock_timestamp()-interval '1 minute',clock_timestamp()+interval '1 hour');
SELECT set_config('fm_v14.tenant_id','00000000-0000-4000-8000-000000000001',true),
 set_config('fm_v14.subject_person_id','00000000-0000-4000-8000-000000000011',true),
 set_config('fm_v14.actor_ref','gdec04-synthetic-actor',true),
 set_config('fm_v14.purpose','GDEC04_SYNTHETIC',true),
 set_config('fm_v14.consent_id','00000000-0000-4000-8000-000000000033',true),
 set_config('fm_v14.consent_version','1',true),
 set_config('fm_v14.authorization_epoch','1',true),
 set_config('fm_v14.policy_release_ref','gdec04-policy',true),
 set_config('fm_v14.eligibility_ref','gdec04-eligibility',true),
 set_config('fm_v14.trace_id','gdec04-synthetic-trace',true);

-- M02-R role: receive immutable report version, parse run, extracted field and source evidence.
SET LOCAL ROLE fm_v14_m02r;
INSERT INTO fm_v14.m02r_report_artifacts(tenant_id,subject_person_id,artifact_id,source_actor_ref,received_by_actor_ref)
VALUES(fm_v14.ctx_tenant(),fm_v14.ctx_subject(),'00000000-0000-4000-8000-000000000081','gdec04-synthetic-source','gdec04-m02r-service');
INSERT INTO fm_v14.m02r_report_artifact_versions(tenant_id,subject_person_id,artifact_id,artifact_version_id,version_no,
 sha256,object_locator_ref,media_type,byte_size,artifact_state,purpose_ref,consent_ref,authorization_epoch,received_at)
VALUES(fm_v14.ctx_tenant(),fm_v14.ctx_subject(),'00000000-0000-4000-8000-000000000081',
 '00000000-0000-4000-8000-000000000082',1,repeat('a',64),'object-locator-syn-081','application/pdf',2048,
 'PARSED','GDEC04_SYNTHETIC','00000000-0000-4000-8000-000000000033',1,clock_timestamp());
INSERT INTO fm_v14.m02r_parse_runs(tenant_id,subject_person_id,parse_run_id,artifact_version_id,parser_release_ref,
 ocr_engine_release_ref,vlm_engine_release_ref,prompt_release_ref,schema_release_ref,run_no,input_hash,output_hash)
VALUES(fm_v14.ctx_tenant(),fm_v14.ctx_subject(),'00000000-0000-4000-8000-000000000083',
 '00000000-0000-4000-8000-000000000082','parser-syn-v1','ocr-syn-v1','vlm-syn-v1','prompt-syn-v1','schema-syn-v1',
 1,repeat('b',64),repeat('c',64));
INSERT INTO fm_v14.m02r_parse_run_events(tenant_id,subject_person_id,parse_event_id,parse_run_id,state,reason_code)
VALUES(fm_v14.ctx_tenant(),fm_v14.ctx_subject(),'00000000-0000-4000-8000-000000000084',
 '00000000-0000-4000-8000-000000000083','SUCCEEDED','SYNTHETIC_PARSE_OK');
INSERT INTO fm_v14.m02r_extracted_fields(tenant_id,subject_person_id,extracted_field_id,artifact_version_id,parse_run_id,
 page_index,region_ref,metric_code_candidate,raw_value_candidate,raw_unit_candidate,normalized_value_candidate,
 normalized_unit_candidate,ocr_result_ref,vlm_result_ref,engine_agreement_state,extraction_confidence,field_state)
VALUES(fm_v14.ctx_tenant(),fm_v14.ctx_subject(),'00000000-0000-4000-8000-000000000085',
 '00000000-0000-4000-8000-000000000082','00000000-0000-4000-8000-000000000083',
 1,'page-1-region-1','SYNTHETIC_METRIC','5.6','synthetic-unit','5.6','synthetic-unit',
 'ocr-result-syn','vlm-result-syn','MATCH',0.99,'CONSENSUS_MATCH');
RESET ROLE;
SET LOCAL ROLE fm_v14_m02;
INSERT INTO fm_v14.m02_fact_source_evidence(tenant_id,subject_person_id,evidence_id,source_module,source_object_ref,
 source_version_ref,evidence_kind,source_origin,source_hash,source_check_state)
VALUES(fm_v14.ctx_tenant(),fm_v14.ctx_subject(),'00000000-0000-4000-8000-000000000086',
 'M02-R','00000000-0000-4000-8000-000000000081','00000000-0000-4000-8000-000000000082',
 'REPORT_ARTIFACT','LAB_REPORT',repeat('a',64),'SOURCE_UNVERIFIED');
RESET ROLE;
SET LOCAL ROLE fm_v14_m02r;
DO $m02r_assert$
BEGIN
 IF (SELECT count(*) FROM fm_v14.m02r_report_artifact_versions)<>1 THEN RAISE EXCEPTION 'G04-PG-018 M02-R artifact version'; END IF;
 IF (SELECT count(*) FROM fm_v14.m02r_extracted_fields WHERE field_state='CONSENSUS_MATCH')<>1 THEN RAISE EXCEPTION 'G04-PG-019 M02-R extracted field'; END IF;
 IF has_table_privilege(current_user,'fm_v14.m02_health_facts','INSERT') THEN RAISE EXCEPTION 'G04-PG-020 M02-R must not write FACT01'; END IF;
 IF has_table_privilege(current_user,'fm_v14.m02_hfg_proposals','INSERT') THEN RAISE EXCEPTION 'G04-PG-021 M02-R must submit via HFG Port'; END IF;
  IF has_table_privilege(current_user,'fm_v14.m02_fact_source_evidence','INSERT') THEN RAISE EXCEPTION 'G04-PG-032 M02-R must not write FACT01/F04 SourceEvidenceRef'; END IF;
END
$m02r_assert$;
DO $m02r_rls$
DECLARE n integer;
BEGIN
 PERFORM set_config('fm_v14.tenant_id','00000000-0000-4000-8000-000000000002',true);
 PERFORM set_config('fm_v14.subject_person_id','00000000-0000-4000-8000-000000000022',true);
 SELECT count(*) INTO n FROM fm_v14.m02r_report_artifacts;
 IF n<>0 THEN RAISE EXCEPTION 'G04-PG-022 M02-R cross-tenant/subject RLS leak'; END IF;
 PERFORM set_config('fm_v14.tenant_id','00000000-0000-4000-8000-000000000001',true);
 PERFORM set_config('fm_v14.subject_person_id','00000000-0000-4000-8000-000000000011',true);
END
$m02r_rls$;

-- M10 has no direct FACT01/F04 source-reference write permission.
RESET ROLE;
SET LOCAL ROLE fm_v14_m10;
DO $evidence_owner_m10$
BEGIN
 IF has_table_privilege(current_user,'fm_v14.m02_fact_source_evidence','INSERT') THEN RAISE EXCEPTION 'G04-PG-033 M10 must not write FACT01/F04 SourceEvidenceRef'; END IF;
END
$evidence_owner_m10$;

-- M10 role: immutable daily record versions, mutable CAS head, and device batch.
INSERT INTO fm_v14.m10_daily_records(tenant_id,subject_person_id,record_id,record_type)
VALUES(fm_v14.ctx_tenant(),fm_v14.ctx_subject(),'00000000-0000-4000-8000-000000000091','FOOD_INTAKE');
INSERT INTO fm_v14.m10_daily_record_versions(tenant_id,subject_person_id,record_id,record_version_ref,record_version,
 source_origin,effective_time,effective_time_precision,recorded_at,received_at,idempotency_key,request_hash,payload)
VALUES(fm_v14.ctx_tenant(),fm_v14.ctx_subject(),'00000000-0000-4000-8000-000000000091',
 '00000000-0000-4000-8000-000000000092',1,'USER_SELF_REPORT',clock_timestamp(),'SECOND',
 clock_timestamp(),clock_timestamp(),'daily-syn-key-001',repeat('d',64),'{"fixture":"synthetic-meal-v1"}'::jsonb);
INSERT INTO fm_v14.m10_daily_record_heads(tenant_id,subject_person_id,record_id,current_version_ref,current_version_no)
VALUES(fm_v14.ctx_tenant(),fm_v14.ctx_subject(),'00000000-0000-4000-8000-000000000091',
 '00000000-0000-4000-8000-000000000092',1);
INSERT INTO fm_v14.m10_daily_record_versions(tenant_id,subject_person_id,record_id,record_version_ref,record_version,
 source_origin,effective_time,effective_time_precision,recorded_at,received_at,idempotency_key,request_hash,
 supersedes_record_version_ref,payload)
VALUES(fm_v14.ctx_tenant(),fm_v14.ctx_subject(),'00000000-0000-4000-8000-000000000091',
 '00000000-0000-4000-8000-000000000093',2,'USER_SELF_REPORT',clock_timestamp(),'SECOND',
 clock_timestamp(),clock_timestamp(),'daily-syn-key-002',repeat('e',64),
 '00000000-0000-4000-8000-000000000092','{"fixture":"synthetic-meal-v2"}'::jsonb);
DO $m10_cas$
DECLARE n integer;
BEGIN
 UPDATE fm_v14.m10_daily_record_heads
 SET current_version_ref='00000000-0000-4000-8000-000000000093',
     current_version_no=2,updated_at=clock_timestamp()
 WHERE record_id='00000000-0000-4000-8000-000000000091' AND current_version_no=1;
 GET DIAGNOSTICS n=ROW_COUNT;
 IF n<>1 THEN RAISE EXCEPTION 'G04-PG-023 M10 CAS update failed'; END IF;
 IF has_table_privilege(current_user,'fm_v14.m02_health_facts','INSERT') THEN RAISE EXCEPTION 'G04-PG-024 M10 must not write FACT01'; END IF;
 IF has_table_privilege(current_user,'fm_v14.m02_hfg_proposals','INSERT') THEN RAISE EXCEPTION 'G04-PG-025 M10 must submit via HFG Port'; END IF;
END
$m10_cas$;
-- DeviceSyncBatch stores cursor_before/cursor_after; DeviceCursor is advanced only through the controlled Port.
INSERT INTO fm_v14.m10_device_sync_batches(
 tenant_id,subject_person_id,device_ref,batch_ref,payload_hash,cursor_before,cursor_after,sync_state
) VALUES(
 fm_v14.ctx_tenant(),fm_v14.ctx_subject(),'device-syn-001','batch-syn-001',
 repeat('f',64),NULL,'cursor-syn-001','COMPLETED'
);
INSERT INTO fm_v14.m10_device_cursors(
 tenant_id,subject_person_id,device_ref,cursor_value,cursor_version,last_batch_ref,last_payload_hash
) VALUES(fm_v14.ctx_tenant(),fm_v14.ctx_subject(),'device-syn-001',NULL,0,NULL,NULL);
DO $m10_cursor$
DECLARE advanced text; stale text; unconfirmed text;
BEGIN
 IF has_table_privilege(current_user,'fm_v14.m10_device_cursors','UPDATE') THEN
  RAISE EXCEPTION 'G04-PG-044 M10 role must not directly UPDATE DeviceCursor';
 END IF;
 advanced:=fm_v14.m10_advance_device_cursor(
  fm_v14.ctx_tenant(),fm_v14.ctx_subject(),'device-syn-001',0,NULL,
  'cursor-syn-001','batch-syn-001',repeat('f',64)
 );
 IF advanced<>'ADVANCED:1' THEN RAISE EXCEPTION 'G04-PG-044 controlled cursor advance failed: %',advanced; END IF;
 stale:=fm_v14.m10_advance_device_cursor(
  fm_v14.ctx_tenant(),fm_v14.ctx_subject(),'device-syn-001',0,NULL,
  'cursor-syn-001','batch-syn-001',repeat('f',64)
 );
 IF stale<>'STALE_CURSOR:1' THEN RAISE EXCEPTION 'G04-PG-045 stale cursor was not rejected: %',stale; END IF;
 INSERT INTO fm_v14.m10_device_sync_batches(
  tenant_id,subject_person_id,device_ref,batch_ref,payload_hash,cursor_before,cursor_after,sync_state
 ) VALUES(
  fm_v14.ctx_tenant(),fm_v14.ctx_subject(),'device-syn-001','batch-syn-unconfirmed',
  repeat('a',64),'cursor-syn-001','cursor-syn-002','RECEIVED'
 );
 unconfirmed:=fm_v14.m10_advance_device_cursor(
  fm_v14.ctx_tenant(),fm_v14.ctx_subject(),'device-syn-001',1,'cursor-syn-001',
  'cursor-syn-002','batch-syn-unconfirmed',repeat('a',64)
 );
 IF unconfirmed<>'BATCH_NOT_CONFIRMED' THEN RAISE EXCEPTION 'G04-PG-045 unconfirmed batch advanced cursor: %',unconfirmed; END IF;
 IF (SELECT cursor_version FROM fm_v14.m10_device_cursors WHERE device_ref='device-syn-001')<>1
    OR (SELECT cursor_value FROM fm_v14.m10_device_cursors WHERE device_ref='device-syn-001')<>'cursor-syn-001' THEN
  RAISE EXCEPTION 'G04-PG-045 failed/unconfirmed cursor transition mutated DeviceCursor';
 END IF;
END
$m10_cursor$;
DO $m10_boundary$
BEGIN
 BEGIN
  INSERT INTO fm_v14.m10_daily_records(tenant_id,subject_person_id,record_id,record_type)
  VALUES(fm_v14.ctx_tenant(),fm_v14.ctx_subject(),'00000000-0000-4000-8000-000000000118','DEVICE_RAW_STREAM');
  RAISE EXCEPTION 'G04-PG-040 DEVICE_RAW_STREAM unexpectedly accepted as DailyRecord';
 EXCEPTION WHEN check_violation THEN NULL;
 END;
END
$m10_boundary$;

-- HFG/FACT02, FACT03, FACT05 and reconciliation objects are written only by M02.
SET LOCAL ROLE fm_v14_m02;
INSERT INTO fm_v14.m02_hfg_proposals(tenant_id,subject_person_id,proposal_id,proposal_version,source_module,
 source_ref,source_version_ref,idempotency_key,request_hash,proposal_state,proposal_payload)
VALUES(fm_v14.ctx_tenant(),fm_v14.ctx_subject(),'00000000-0000-4000-8000-000000000101',1,'M02-R',
 '00000000-0000-4000-8000-000000000081','00000000-0000-4000-8000-000000000085',
 'hfg-syn-key-001',repeat('1',64),'SUBMITTED','{"fact_type":"LAB_RESULT","metric_code":"SYNTHETIC_METRIC"}'::jsonb);
INSERT INTO fm_v14.m02_fact_snapshot_manifests(tenant_id,subject_person_id,snapshot_id,task_ref,purpose_ref,
 authorization_epoch,known_at,manifest_hash)
VALUES(fm_v14.ctx_tenant(),fm_v14.ctx_subject(),'00000000-0000-4000-8000-000000000102',
 'task-syn-001','GDEC04_SYNTHETIC',1,clock_timestamp(),repeat('2',64));
INSERT INTO fm_v14.m02_fact_snapshot_members(tenant_id,subject_person_id,snapshot_id,fact_version_ref,fact_hash,source_evidence_ref)
VALUES(fm_v14.ctx_tenant(),fm_v14.ctx_subject(),'00000000-0000-4000-8000-000000000102',
 'fact-version-syn-001',repeat('3',64),'00000000-0000-4000-8000-000000000086');
INSERT INTO fm_v14.m02_hfg_reconciliation_receipts(
 tenant_id,subject_person_id,reconciliation_id,operation_ref,idempotency_key_hash,request_hash,
 resolution_code,original_receipt_ref,fact_version_ref,event_ref,actor_ref,evidence_refs,checked_at
) VALUES
 (fm_v14.ctx_tenant(),fm_v14.ctx_subject(),'00000000-0000-4000-8000-000000000103',
  'proposal-syn-001',repeat('4',64),repeat('1',64),'MATCHED_NOT_COMMITTED',NULL,NULL,NULL,
  '{"kind":"ACTOR","value":"synthetic-actor-m02"}'::jsonb,'["reconcile-evidence-001"]'::jsonb,clock_timestamp()),
 (fm_v14.ctx_tenant(),fm_v14.ctx_subject(),'00000000-0000-4000-8000-000000000104',
  'proposal-syn-committed',repeat('5',64),repeat('2',64),'MATCHED_COMMITTED','decision-syn-committed',
  'fact-version-syn-committed','event-syn-committed','{"kind":"ACTOR","value":"synthetic-actor-m02"}'::jsonb,
  '["reconcile-evidence-002"]'::jsonb,clock_timestamp()),
 (fm_v14.ctx_tenant(),fm_v14.ctx_subject(),'00000000-0000-4000-8000-000000000105',
  'proposal-syn-processing',repeat('6',64),repeat('3',64),'STILL_PROCESSING',NULL,NULL,NULL,
  '{"kind":"ACTOR","value":"synthetic-actor-m02"}'::jsonb,'["reconcile-evidence-003"]'::jsonb,clock_timestamp()),
 (fm_v14.ctx_tenant(),fm_v14.ctx_subject(),'00000000-0000-4000-8000-000000000106',
  'proposal-syn-hash-mismatch',repeat('7',64),repeat('4',64),'HASH_MISMATCH',NULL,NULL,NULL,
  '{"kind":"ACTOR","value":"synthetic-actor-m02"}'::jsonb,'["reconcile-evidence-004"]'::jsonb,clock_timestamp()),
 (fm_v14.ctx_tenant(),fm_v14.ctx_subject(),'00000000-0000-4000-8000-000000000107',
  'proposal-syn-manual-review',repeat('8',64),repeat('5',64),'MANUAL_REVIEW',NULL,NULL,NULL,
  '{"kind":"ACTOR","value":"synthetic-actor-m02"}'::jsonb,'["reconcile-evidence-005"]'::jsonb,clock_timestamp()),
 (fm_v14.ctx_tenant(),fm_v14.ctx_subject(),'00000000-0000-4000-8000-000000000108',
  'proposal-syn-not-found',repeat('9',64),repeat('6',64),'NOT_FOUND_WITHIN_RETENTION',NULL,NULL,NULL,
  '{"kind":"ACTOR","value":"synthetic-actor-m02"}'::jsonb,'["reconcile-evidence-006"]'::jsonb,clock_timestamp());
DO $reconciliation_assert$
BEGIN
 IF (SELECT count(*) FROM fm_v14.m02_hfg_reconciliation_receipts)<>6 THEN
  RAISE EXCEPTION 'G04-PG-046 all six ReconciliationReceipt resolution codes were not persisted';
 END IF;
 IF NOT EXISTS(SELECT 1 FROM fm_v14.m02_hfg_reconciliation_receipts
   WHERE resolution_code='MATCHED_COMMITTED' AND original_receipt_ref='decision-syn-committed') THEN
  RAISE EXCEPTION 'G04-PG-046 MATCHED_COMMITTED did not preserve the original receipt';
 END IF;
 IF NOT EXISTS(SELECT 1 FROM fm_v14.m02_hfg_reconciliation_receipts
   WHERE resolution_code='MATCHED_NOT_COMMITTED' AND original_receipt_ref IS NULL
     AND fact_version_ref IS NULL AND event_ref IS NULL) THEN
  RAISE EXCEPTION 'G04-PG-046 MATCHED_NOT_COMMITTED exposed a committed receipt';
 END IF;
 BEGIN
  INSERT INTO fm_v14.m02_hfg_reconciliation_receipts(
   tenant_id,subject_person_id,reconciliation_id,operation_ref,idempotency_key_hash,request_hash,
   resolution_code,original_receipt_ref,actor_ref,evidence_refs
  ) VALUES(fm_v14.ctx_tenant(),fm_v14.ctx_subject(),'00000000-0000-4000-8000-000000000109',
   'proposal-syn-invalid-not-committed',repeat('a',64),repeat('7',64),'MATCHED_NOT_COMMITTED',
   'must-not-exist','{"kind":"ACTOR","value":"synthetic-actor-m02"}'::jsonb,'[]'::jsonb);
  RAISE EXCEPTION 'G04-PG-047 MATCHED_NOT_COMMITTED accepted an original receipt';
 EXCEPTION WHEN check_violation THEN NULL;
 END;
 BEGIN
  INSERT INTO fm_v14.m02_hfg_reconciliation_receipts(
   tenant_id,subject_person_id,reconciliation_id,operation_ref,idempotency_key_hash,request_hash,
   resolution_code,actor_ref,evidence_refs
  ) VALUES(fm_v14.ctx_tenant(),fm_v14.ctx_subject(),'00000000-0000-4000-8000-000000000110',
   'proposal-syn-invalid-unknown',repeat('b',64),repeat('8',64),'UNKNOWN',
   '{"kind":"ACTOR","value":"synthetic-actor-m02"}'::jsonb,'[]'::jsonb);
  RAISE EXCEPTION 'G04-PG-048 UNKNOWN was accepted as a server resolution code';
 EXCEPTION WHEN check_violation THEN NULL;
 END;
 BEGIN
  INSERT INTO fm_v14.m02_hfg_reconciliation_receipts(
   tenant_id,subject_person_id,reconciliation_id,operation_ref,idempotency_key_hash,request_hash,
   resolution_code,actor_ref,evidence_refs
  ) VALUES(fm_v14.ctx_tenant(),fm_v14.ctx_subject(),'00000000-0000-4000-8000-000000000111',
   'proposal-syn-invalid-duplicate-evidence',repeat('c',64),repeat('9',64),'STILL_PROCESSING',
   '{"kind":"ACTOR","value":"synthetic-actor-m02"}'::jsonb,'["duplicate-ref","duplicate-ref"]'::jsonb);
  RAISE EXCEPTION 'G04-PG-049 duplicate evidence_refs were accepted';
 EXCEPTION WHEN check_violation THEN NULL;
 END;
END
$reconciliation_assert$;
DO $reconciliation_actor_null_kind$
BEGIN
 BEGIN
  INSERT INTO fm_v14.m02_hfg_reconciliation_receipts(
   tenant_id,subject_person_id,reconciliation_id,operation_ref,idempotency_key_hash,request_hash,
   resolution_code,actor_ref,evidence_refs
  ) VALUES(fm_v14.ctx_tenant(),fm_v14.ctx_subject(),'00000000-0000-4000-8000-000000000119',
   'proposal-syn-invalid-null-kind',repeat('d',64),repeat('9',64),'STILL_PROCESSING',
   '{"kind":null,"value":"synthetic-actor-m02"}'::jsonb,'[]'::jsonb);
  RAISE EXCEPTION 'G04-PG-050 JSON null ActorRef kind was accepted';
 EXCEPTION WHEN check_violation THEN NULL;
 END;
END
$reconciliation_actor_null_kind$;
DO $hfg_assert$
BEGIN
 IF (SELECT count(*) FROM fm_v14.m02_hfg_proposals)<>1 THEN RAISE EXCEPTION 'G04-PG-026 FACT02 proposal persistence'; END IF;
 IF (SELECT count(*) FROM fm_v14.m02_fact_source_evidence)<>1 THEN RAISE EXCEPTION 'G04-PG-027 FACT01/F04 SourceEvidenceRef'; END IF;
 IF (SELECT count(*) FROM fm_v14.m02_fact_snapshot_members)<>1 THEN RAISE EXCEPTION 'G04-PG-028 FACT05 reference manifest'; END IF;
 IF (SELECT count(*) FROM fm_v14.m02_hfg_reconciliation_receipts)<>6 THEN RAISE EXCEPTION 'G04-PG-029 reconciliation receipt'; END IF;
END
$hfg_assert$;



-- G04-PG-035: HFG batch receipt preserves item-level partial success.
INSERT INTO fm_v14.m02_hfg_proposal_batches(tenant_id,subject_person_id,batch_id,batch_version,producer_module,operation_code,
 purpose_ref,consent_ref,authorization_epoch,atomicity_mode,item_count,idempotency_key_hash,request_hash)
VALUES(fm_v14.ctx_tenant(),fm_v14.ctx_subject(),'00000000-0000-4000-8000-000000000111',1,'M02-R','REPORT_FIELD_IMPORT',
 'HEALTH_MANAGEMENT','consent-syn-01',1,'INDEPENDENT_ITEMS',2,repeat('5',64),repeat('6',64));
INSERT INTO fm_v14.m02_hfg_proposal_items(tenant_id,subject_person_id,batch_id,item_id,item_index,proposal_ref,proposal_version,
 source_module,source_ref,source_version_ref,fact_type,metric_code,payload_schema_ref,item_payload,expected_version,request_hash)
VALUES
(fm_v14.ctx_tenant(),fm_v14.ctx_subject(),'00000000-0000-4000-8000-000000000111','00000000-0000-4000-8000-000000000112',1,'proposal-syn-1',1,'M02-R','report-field-1','report-version-1','LAB_RESULT','SYNTHETIC_A','schema-v1','{"synthetic":true}'::jsonb,0,repeat('7',64)),
(fm_v14.ctx_tenant(),fm_v14.ctx_subject(),'00000000-0000-4000-8000-000000000111','00000000-0000-4000-8000-000000000113',2,'proposal-syn-2',1,'M02-R','report-field-2','report-version-1','LAB_RESULT','SYNTHETIC_B','schema-v1','{"synthetic":true}'::jsonb,0,repeat('8',64));
INSERT INTO fm_v14.m02_hfg_item_receipts(tenant_id,subject_person_id,receipt_id,batch_id,item_id,decision_code,reason_codes,
 fact_version_ref,verification_task_ref,audit_ref,receipt_hash)
VALUES
(fm_v14.ctx_tenant(),fm_v14.ctx_subject(),'00000000-0000-4000-8000-000000000114','00000000-0000-4000-8000-000000000111',
 '00000000-0000-4000-8000-000000000112','ACCEPTED','[]'::jsonb,'00000000-0000-4000-8000-000000000056',NULL,'audit-syn-1',repeat('9',64)),
(fm_v14.ctx_tenant(),fm_v14.ctx_subject(),'00000000-0000-4000-8000-000000000115','00000000-0000-4000-8000-000000000111',
 '00000000-0000-4000-8000-000000000113','NEEDS_VERIFICATION','["EVIDENCE_INCOMPLETE"]'::jsonb,NULL,'verify-syn-1','audit-syn-2',repeat('a',64));
INSERT INTO fm_v14.m02_hfg_batch_receipts(tenant_id,subject_person_id,batch_receipt_id,batch_id,batch_outcome,item_count,
 accepted_count,verification_count,conflict_count,rejected_count,item_receipt_refs,receipt_hash)
VALUES(fm_v14.ctx_tenant(),fm_v14.ctx_subject(),'00000000-0000-4000-8000-000000000116',
 '00000000-0000-4000-8000-000000000111','PARTIAL_ACCEPTED',2,1,1,0,0,
 '["00000000-0000-4000-8000-000000000114","00000000-0000-4000-8000-000000000115"]'::jsonb,repeat('b',64));
DO $batch_receipt_assert$
BEGIN
 IF (SELECT batch_outcome FROM fm_v14.m02_hfg_batch_receipts WHERE batch_id='00000000-0000-4000-8000-000000000111')<>'PARTIAL_ACCEPTED' THEN
  RAISE EXCEPTION 'G04-PG-035 partial batch receipt lost item outcomes';
 END IF;
END
$batch_receipt_assert$;

-- G04-PG-036/037: wait-state transitions, completion, replay, terminal and hash mismatch.
DO $idempotency_replay$
DECLARE v1 text; v2 text; v3 text; v4 text; v5 text; v6 text; v7 text; v8 text;
BEGIN
 v1:=fm_v14.gdec04_reserve_idempotency(fm_v14.ctx_tenant(),fm_v14.ctx_subject(),'M02-R','REPORT_IMPORT',repeat('c',64),repeat('d',64),'operation-syn-001');
 IF v1<>'NEW:operation-syn-001' THEN RAISE EXCEPTION 'G04-PG-036 new idempotency reservation failed'; END IF;
 v2:=fm_v14.gdec04_transition_idempotency_state(fm_v14.ctx_tenant(),fm_v14.ctx_subject(),'M02-R','REPORT_IMPORT',repeat('c',64),repeat('d',64),'WAIT_INPUT');
 v3:=fm_v14.gdec04_transition_idempotency_state(fm_v14.ctx_tenant(),fm_v14.ctx_subject(),'M02-R','REPORT_IMPORT',repeat('c',64),repeat('d',64),'WAIT_RULE');
 IF v2<>'UPDATED:WAIT_INPUT' OR v3<>'UPDATED:WAIT_RULE' THEN RAISE EXCEPTION 'G04-PG-036 wait-state transition failed'; END IF;
 v4:=fm_v14.gdec04_reserve_idempotency(fm_v14.ctx_tenant(),fm_v14.ctx_subject(),'M02-R','REPORT_IMPORT',repeat('c',64),repeat('d',64),'operation-syn-002');
 IF v4<>'PROCESSING:operation-syn-001' THEN RAISE EXCEPTION 'G04-PG-036 same key/hash while waiting did not return original operation'; END IF;
 v5:=fm_v14.gdec04_transition_idempotency_state(fm_v14.ctx_tenant(),fm_v14.ctx_subject(),'M02-R','REPORT_IMPORT',repeat('c',64),repeat('d',64),'PROCESSING');
 IF v5<>'UPDATED:PROCESSING' THEN RAISE EXCEPTION 'G04-PG-036 wait-to-processing transition failed'; END IF;
 v6:=fm_v14.gdec04_complete_idempotency(fm_v14.ctx_tenant(),fm_v14.ctx_subject(),'M02-R','REPORT_IMPORT',repeat('c',64),repeat('d',64),'receipt-syn-001');
 IF v6<>'COMPLETED' THEN RAISE EXCEPTION 'G04-PG-036 processing operation did not complete'; END IF;
 v7:=fm_v14.gdec04_reserve_idempotency(fm_v14.ctx_tenant(),fm_v14.ctx_subject(),'M02-R','REPORT_IMPORT',repeat('c',64),repeat('d',64),'operation-syn-003');
 IF v7<>'REPLAY:receipt-syn-001' THEN RAISE EXCEPTION 'G04-PG-036 completed replay did not reuse original receipt'; END IF;
 v8:=fm_v14.gdec04_transition_idempotency_state(fm_v14.ctx_tenant(),fm_v14.ctx_subject(),'M02-R','REPORT_IMPORT',repeat('c',64),repeat('d',64),'CANCELLED');
 IF v7<>'REPLAY:receipt-syn-001' OR v8<>'INVALID_STATE:DECIDED' THEN RAISE EXCEPTION 'G04-PG-036 completed replay or terminal guard failed'; END IF;
END
$idempotency_replay$;
DO $idempotency_terminal$
DECLARE v1 text; v2 text; v3 text;
BEGIN
 v1:=fm_v14.gdec04_reserve_idempotency(fm_v14.ctx_tenant(),fm_v14.ctx_subject(),'M10','DAILY_RECORD_IMPORT',repeat('f',64),repeat('1',64),'operation-syn-cancel-001');
 v2:=fm_v14.gdec04_transition_idempotency_state(fm_v14.ctx_tenant(),fm_v14.ctx_subject(),'M10','DAILY_RECORD_IMPORT',repeat('f',64),repeat('1',64),'CANCELLED');
 v3:=fm_v14.gdec04_reserve_idempotency(fm_v14.ctx_tenant(),fm_v14.ctx_subject(),'M10','DAILY_RECORD_IMPORT',repeat('f',64),repeat('1',64),'operation-syn-cancel-002');
 IF v1<>'NEW:operation-syn-cancel-001' OR v2<>'UPDATED:CANCELLED' OR v3<>'TERMINAL:CANCELLED' THEN
  RAISE EXCEPTION 'G04-PG-037 cancelled idempotency operation was not terminal';
 END IF;
END
$idempotency_terminal$;
DO $idempotency_mismatch$
DECLARE v text;
BEGIN
 v:=fm_v14.gdec04_reserve_idempotency(fm_v14.ctx_tenant(),fm_v14.ctx_subject(),'M02-R','REPORT_IMPORT',repeat('c',64),repeat('e',64),'operation-syn-004');
 IF v<>'HASH_MISMATCH' THEN RAISE EXCEPTION 'G04-PG-037 idempotency key reuse with different hash was not rejected'; END IF;
END
$idempotency_mismatch$;

RESET ROLE;
SET LOCAL ROLE fm_v14_m00;
DO $event_registry_gate$
BEGIN
 BEGIN
  PERFORM fm_v14.gdec04_assert_registered_event('m02.health_fact.accepted',1,'{"object_ref":"fact-syn","aggregate_version":1}'::jsonb);
  RAISE EXCEPTION 'G04-PG-038 unregistered domain event unexpectedly accepted';
 EXCEPTION WHEN SQLSTATE 'P0001' THEN
  IF SQLERRM<>'UNREGISTERED_EVENT' THEN RAISE; END IF;
 END;
END
$event_registry_gate$;
DO $event_payload_allowlist$
BEGIN
 PERFORM fm_v14.gdec04_assert_registered_event('m00.test.echo',1,'{"object_ref":"test-ref","aggregate_version":1,"reason_code":"TEST"}'::jsonb);
 BEGIN
  PERFORM fm_v14.gdec04_assert_registered_event('m00.test.echo',1,'{"object_ref":"test-ref","ocr_text":"sensitive"}'::jsonb);
  RAISE EXCEPTION 'G04-PG-039 sensitive event payload unexpectedly accepted';
 EXCEPTION WHEN SQLSTATE 'P0001' THEN
  IF SQLERRM<>'EVENT_PAYLOAD_FORBIDDEN' THEN RAISE; END IF;
 END;
END
$event_payload_allowlist$;
RESET ROLE;
SET LOCAL ROLE fm_v14_m10;
DO $m10_stale_cas$
DECLARE n integer;
BEGIN
 UPDATE fm_v14.m10_daily_record_heads SET current_version_no=3
 WHERE record_id='00000000-0000-4000-8000-000000000091' AND current_version_no=1;
 GET DIAGNOSTICS n=ROW_COUNT;
 IF n<>0 THEN RAISE EXCEPTION 'G04-PG-040 stale expected_version CAS unexpectedly advanced'; END IF;
END
$m10_stale_cas$;

-- G04-PG-041/042/043: M10 device cursor advances only after a confirmed batch and by CAS.
INSERT INTO fm_v14.m10_device_cursors(tenant_id,subject_person_id,device_ref,cursor_value,cursor_version)
VALUES(fm_v14.ctx_tenant(),fm_v14.ctx_subject(),'device-syn-cas-002',NULL,0);
INSERT INTO fm_v14.m10_device_sync_batches(
 tenant_id,subject_person_id,device_ref,batch_ref,payload_hash,cursor_before,cursor_after,
 expected_count,received_count,duplicate_count,telemetry_batch_receipt_ref,sync_state
) VALUES
 (fm_v14.ctx_tenant(),fm_v14.ctx_subject(),'device-syn-cas-002','batch-syn-cas-001',repeat('a',64),NULL,'cursor-001',2,2,0,'telemetry-receipt-syn-001','COMPLETED'),
 (fm_v14.ctx_tenant(),fm_v14.ctx_subject(),'device-syn-cas-002','batch-syn-cas-002',repeat('b',64),NULL,'cursor-002',2,2,0,'telemetry-receipt-syn-002','COMPLETED');
DO $m10_device_cursor_cas$
DECLARE v1 text; v2 text; n integer;
BEGIN
 IF has_table_privilege(current_user,'fm_v14.m10_device_cursors','UPDATE') THEN
  RAISE EXCEPTION 'G04-PG-043 M10 must not directly update DeviceCursor';
 END IF;
 v1:=fm_v14.m10_advance_device_cursor(fm_v14.ctx_tenant(),fm_v14.ctx_subject(),'device-syn-cas-002',0,NULL,'cursor-001','batch-syn-cas-001',repeat('a',64));
 IF v1<>'ADVANCED:1' THEN RAISE EXCEPTION 'G04-PG-041 confirmed device batch did not advance cursor'; END IF;
 v2:=fm_v14.m10_advance_device_cursor(fm_v14.ctx_tenant(),fm_v14.ctx_subject(),'device-syn-cas-002',0,NULL,'cursor-002','batch-syn-cas-002',repeat('b',64));
 IF v2<>'STALE_CURSOR:1' THEN RAISE EXCEPTION 'G04-PG-042 stale device cursor unexpectedly advanced'; END IF;
 SELECT count(*) INTO n FROM fm_v14.m10_device_cursors
 WHERE device_ref='device-syn-cas-002' AND cursor_version=1 AND cursor_value='cursor-001'
  AND last_batch_ref='batch-syn-cas-001' AND last_payload_hash=repeat('a',64);
 IF n<>1 THEN RAISE EXCEPTION 'G04-PG-042 stale cursor changed the accepted cursor state'; END IF;
END
$m10_device_cursor_cas$;
RESET ROLE;
DO $immutable_assert$
BEGIN
 BEGIN
  UPDATE fm_v14.m02r_report_artifact_versions SET artifact_state='WITHDRAWN';
  RAISE EXCEPTION 'G04-PG-030 report artifact version mutation unexpectedly allowed';
 EXCEPTION WHEN SQLSTATE '55000' THEN NULL;
 END;
 BEGIN
  UPDATE fm_v14.m10_daily_record_versions SET payload='{"mutated":true}'::jsonb;
  RAISE EXCEPTION 'G04-PG-031 daily record version mutation unexpectedly allowed';
 EXCEPTION WHEN SQLSTATE '55000' THEN NULL;
 END;
END
$immutable_assert$;

SET LOCAL ROLE fm_v14_m02;
INSERT INTO fm_v14.m02_hfg_decisions(tenant_id,decision_id,subject_person_id,proposal_ref,idempotency_key,request_hash,outcome,submitted_by_actor_ref)
VALUES(fm_v14.ctx_tenant(),'00000000-0000-4000-8000-000000000044',fm_v14.ctx_subject(),
 '00000000-0000-4000-8000-000000000045','gdec04-fact-key',repeat('f',64),'ACCEPTED','gdec04-hfg-service');
INSERT INTO fm_v14.m02_fact_heads(tenant_id,subject_person_id,fact_id)
VALUES(fm_v14.ctx_tenant(),fm_v14.ctx_subject(),'00000000-0000-4000-8000-000000000055');
INSERT INTO fm_v14.m02_health_facts(tenant_id,subject_person_id,fact_id,fact_version_id,version_no,expected_version,
 fact_type,metric_code,source_ref,source_context_ref,source_tier,source_origin,ingestion_method,source_check_state,
 asserted_by_actor_ref,recorded_by_actor_ref,submitted_by_actor_ref,effective_time,effective_time_precision,
 raw_value,raw_unit,normalized_value,normalized_unit,unit_dictionary_version,hfg_decision_ref,payload_schema_ref)
VALUES(fm_v14.ctx_tenant(),fm_v14.ctx_subject(),'00000000-0000-4000-8000-000000000055',
 '00000000-0000-4000-8000-000000000056',1,0,'VITAL_SIGN','SYNTHETIC_METRIC',
 'gdec04-synthetic-source','gdec04-synthetic-context','TIER_4_USER_SELF_REPORTED',
 'USER_SELF_REPORT','FORM_SUBMISSION','USER_ASSERTED','gdec04-synthetic-actor','gdec04-synthetic-recorder',
 'gdec04-hfg-service',clock_timestamp(),'SECOND','120.5','synthetic-unit',120.5,'synthetic-unit',
 'synthetic-unit-dict-v1','00000000-0000-4000-8000-000000000044','synthetic-vital-schema');

-- G04-PG-034: FACT01/F04 stores an append-only N:N source-to-version association.
INSERT INTO fm_v14.m02_fact_version_sources(tenant_id,subject_person_id,fact_version_ref,evidence_id,source_role,linked_by_actor_ref,reason_code)
VALUES(fm_v14.ctx_tenant(),fm_v14.ctx_subject(),'00000000-0000-4000-8000-000000000056',
 '00000000-0000-4000-8000-000000000086','PRIMARY','gdec04-m02-service','INITIAL_ACCEPTANCE');
DO $fact_source_link$
BEGIN
 IF (SELECT count(*) FROM fm_v14.m02_fact_version_sources WHERE fact_version_ref='00000000-0000-4000-8000-000000000056')<>1 THEN
  RAISE EXCEPTION 'G04-PG-034 FactVersionSource missing';
 END IF;
END
$fact_source_link$;
-- Test the append-only trigger as the database owner. The M02 runtime role
-- intentionally has no UPDATE grant; checking with that role would only test ACL denial.
RESET ROLE;
DO $fact_source_link_immutable$
BEGIN
 BEGIN
  UPDATE fm_v14.m02_fact_version_sources SET reason_code='MUTATED';
  RAISE EXCEPTION 'G04-PG-034 FactVersionSource mutation unexpectedly allowed';
 EXCEPTION WHEN SQLSTATE '55000' THEN NULL;
 END;
END
$fact_source_link_immutable$;
DO $fact_assert$
BEGIN
 IF (SELECT current_version_no FROM fm_v14.m02_fact_heads WHERE fact_id='00000000-0000-4000-8000-000000000055')<>1 THEN
  RAISE EXCEPTION 'G04-PG-010 FACT01 head did not advance';
 END IF;
 IF EXISTS(SELECT 1 FROM fm_v14.m02_decision_eligible_facts WHERE fact_id='00000000-0000-4000-8000-000000000055') THEN
  RAISE EXCEPTION 'G04-PG-011 no approved TTL must not be decision eligible';
 END IF;
 BEGIN
  INSERT INTO fm_v14.m02_hfg_decisions(tenant_id,decision_id,subject_person_id,proposal_ref,idempotency_key,request_hash,outcome,submitted_by_actor_ref)
  VALUES(fm_v14.ctx_tenant(),'00000000-0000-4000-8000-000000000046',fm_v14.ctx_subject(),
   '00000000-0000-4000-8000-000000000047','gdec04-fact-key',repeat('0',64),'ACCEPTED','gdec04-hfg-service');
  RAISE EXCEPTION 'G04-PG-012 duplicate idempotency key unexpectedly accepted';
 EXCEPTION WHEN unique_violation THEN NULL;
 END;
END
$fact_assert$;
SET LOCAL ROLE fm_v14_m00;
DO $outbox_assert$
BEGIN
 IF (SELECT count(*) FROM fm_v14.m00_outbox WHERE event_type='m02.health_fact.accepted')<>1 THEN
  RAISE EXCEPTION 'G04-PG-013 fact/outbox event missing or duplicated';
 END IF;
 IF EXISTS(SELECT 1 FROM fm_v14.m00_outbox WHERE event_type='m02.health_fact.accepted'
           AND (payload ? 'raw_value' OR payload ? 'normalized_value' OR payload ? 'ocr_text' OR payload ? 'symptom_text')) THEN
  RAISE EXCEPTION 'G04-PG-014 sensitive value leaked into event payload';
 END IF;
 IF (SELECT count(*) FROM fm_v14.m00_audit_log WHERE action_code='m02.health_fact.accepted')<>1 THEN
  RAISE EXCEPTION 'G04-PG-015 audit event missing';
 END IF;
END
$outbox_assert$;

-- Rollback proof: FACT02, FACT01 and Outbox writes in this savepoint disappear together.
SET LOCAL ROLE fm_v14_m02;
SAVEPOINT gdec04_atomic_rollback;
INSERT INTO fm_v14.m02_hfg_decisions(tenant_id,decision_id,subject_person_id,proposal_ref,idempotency_key,request_hash,outcome,submitted_by_actor_ref)
VALUES(fm_v14.ctx_tenant(),'00000000-0000-4000-8000-000000000064',fm_v14.ctx_subject(),
 '00000000-0000-4000-8000-000000000065','gdec04-rollback-key',repeat('1',64),'ACCEPTED','gdec04-hfg-service');
INSERT INTO fm_v14.m02_fact_heads(tenant_id,subject_person_id,fact_id)
VALUES(fm_v14.ctx_tenant(),fm_v14.ctx_subject(),'00000000-0000-4000-8000-000000000075');
INSERT INTO fm_v14.m02_health_facts(tenant_id,subject_person_id,fact_id,fact_version_id,version_no,expected_version,
 fact_type,metric_code,source_ref,source_context_ref,source_tier,source_origin,ingestion_method,source_check_state,
 asserted_by_actor_ref,recorded_by_actor_ref,submitted_by_actor_ref,effective_time,effective_time_precision,
 raw_value,raw_unit,normalized_value,normalized_unit,unit_dictionary_version,hfg_decision_ref,payload_schema_ref)
VALUES(fm_v14.ctx_tenant(),fm_v14.ctx_subject(),'00000000-0000-4000-8000-000000000075',
 '00000000-0000-4000-8000-000000000076',1,0,'VITAL_SIGN','SYNTHETIC_ROLLBACK',
 'gdec04-synthetic-source','gdec04-synthetic-context','TIER_4_USER_SELF_REPORTED',
 'USER_SELF_REPORT','FORM_SUBMISSION','USER_ASSERTED','gdec04-synthetic-actor','gdec04-synthetic-recorder',
 'gdec04-hfg-service',clock_timestamp(),'SECOND','1','synthetic-unit',1,'synthetic-unit',
 'synthetic-unit-dict-v1','00000000-0000-4000-8000-000000000064','synthetic-vital-schema');
ROLLBACK TO SAVEPOINT gdec04_atomic_rollback;
RESET ROLE;
DO $rollback_assert$
BEGIN
 IF EXISTS(SELECT 1 FROM fm_v14.m02_health_facts WHERE fact_id='00000000-0000-4000-8000-000000000075') THEN
  RAISE EXCEPTION 'G04-PG-016 rollback left fact';
 END IF;
 IF EXISTS(SELECT 1 FROM fm_v14.m00_outbox WHERE aggregate_id='00000000-0000-4000-8000-000000000075'::text) THEN
  RAISE EXCEPTION 'G04-PG-017 rollback left Outbox event';
 END IF;
END
$rollback_assert$;

ROLLBACK;
SELECT 'GDEC-04 PG16 candidate SQL assertions completed; this is not an integration PASS without the full runtime tests' AS result;
