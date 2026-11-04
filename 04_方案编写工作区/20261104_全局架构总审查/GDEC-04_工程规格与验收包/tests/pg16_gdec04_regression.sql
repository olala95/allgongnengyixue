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
SET LOCAL ROLE fm_v14_m00;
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
