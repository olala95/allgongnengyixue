-- Synthetic regression specification. NOT_RUN until invoked against PG16.
-- Run after core_contracts.sql using a disposable administrator connection.
\set ON_ERROR_STOP on
\encoding UTF8
BEGIN;
DO $$ BEGIN
 IF current_database() !~ '^fm_v14_synthetic_[a-z0-9_]+$' THEN
 RAISE EXCEPTION 'Synthetic database only'; END IF;
 IF EXISTS(SELECT 1 FROM pg_class c JOIN pg_namespace n ON c.relnamespace=n.oid
 WHERE n.nspname='fm_v14' AND c.relkind IN ('r','p') AND NOT(c.relrowsecurity AND c.relforcerowsecurity)) THEN
 RAISE EXCEPTION 'PG-V14-001 FORCE RLS missing'; END IF;
 IF EXISTS(SELECT 1 FROM pg_roles WHERE rolname IN ('fm_v14_m01','fm_v14_m02','fm_v14_m04','fm_v14_reader')
 AND (rolsuper OR rolbypassrls OR rolcanlogin)) THEN RAISE EXCEPTION 'PG-V14-002 unsafe role'; END IF;
END $$;
-- All identities, units, approvals and measurements below are fictional fixtures.
INSERT INTO fm_v14.m01_subjects VALUES
 ('00000000-0000-4000-8000-000000000001','00000000-0000-4000-8000-000000000011','synthetic-subject-a',1),
 ('00000000-0000-4000-8000-000000000002','00000000-0000-4000-8000-000000000022','synthetic-subject-b',1);
INSERT INTO fm_v14.m01_authorization_barriers(tenant_id,subject_person_id)
 SELECT tenant_id,subject_person_id FROM fm_v14.m01_subjects;
INSERT INTO fm_v14.m01_consents(tenant_id,consent_id,subject_person_id,grantee_actor_ref,purpose,consent_scope,
 consent_version,status,policy_release_ref,eligibility_ref,eligibility_valid_until,valid_from,valid_until)
 VALUES('00000000-0000-4000-8000-000000000001','00000000-0000-4000-8000-000000000033',
 '00000000-0000-4000-8000-000000000011','synthetic-actor-a','SYNTHETIC_TEST',
 ARRAY['HEALTH_READ','FACT_WRITE','TASK_RUN','HYPOTHESIS_WRITE'],1,'ACTIVE','synthetic-policy','synthetic-eligibility',
 clock_timestamp()+interval '1 hour',clock_timestamp()-interval '1 minute',clock_timestamp()+interval '1 hour');
SELECT set_config('fm_v14.tenant_id','00000000-0000-4000-8000-000000000001',true),
 set_config('fm_v14.subject_person_id','00000000-0000-4000-8000-000000000011',true),
 set_config('fm_v14.actor_ref','synthetic-actor-a',true),set_config('fm_v14.purpose','SYNTHETIC_TEST',true),
 set_config('fm_v14.consent_id','00000000-0000-4000-8000-000000000033',true),
 set_config('fm_v14.consent_version','1',true),set_config('fm_v14.authorization_epoch','1',true),
 set_config('fm_v14.policy_release_ref','synthetic-policy',true),
 set_config('fm_v14.eligibility_ref','synthetic-eligibility',true),set_config('fm_v14.trace_id','synthetic-trace',true);
SET LOCAL ROLE fm_v14_m02;
DO $$ BEGIN
 IF NOT fm_v14.has_scope(fm_v14.ctx_tenant(),fm_v14.ctx_subject(),'FACT_WRITE') THEN
 RAISE EXCEPTION 'PG-V14-003 valid synthetic grant not visible'; END IF;
END $$;
INSERT INTO fm_v14.m02_hfg_decisions(tenant_id,decision_id,subject_person_id,proposal_ref,idempotency_key,request_hash,outcome,submitted_by_actor_ref)
VALUES(fm_v14.ctx_tenant(),'00000000-0000-4000-8000-000000000044',fm_v14.ctx_subject(),
'00000000-0000-4000-8000-000000000045','synthetic-key',repeat('a',64),'ACCEPTED','synthetic-adapter');
INSERT INTO fm_v14.m02_fact_heads(tenant_id,subject_person_id,fact_id)
VALUES(fm_v14.ctx_tenant(),fm_v14.ctx_subject(),'00000000-0000-4000-8000-000000000055');
INSERT INTO fm_v14.m02_health_facts(tenant_id,subject_person_id,fact_id,fact_version_id,version_no,expected_version,
 fact_type,metric_code,source_ref,source_context_ref,source_tier,source_origin,ingestion_method,source_check_state,
 asserted_by_actor_ref,recorded_by_actor_ref,submitted_by_actor_ref,effective_time,effective_time_precision,
 raw_value,raw_unit,normalized_value,normalized_unit,unit_dictionary_version,hfg_decision_ref,payload_schema_ref)
VALUES(fm_v14.ctx_tenant(),fm_v14.ctx_subject(),'00000000-0000-4000-8000-000000000055',
'00000000-0000-4000-8000-000000000056',1,0,'LAB_RESULT','SYNTHETIC_METRIC','synthetic-source','synthetic-sample',
'TIER_4_USER_SELF_REPORTED','USER_INPUT','FORM_SUBMISSION','UNVERIFIED','synthetic-actor-a','synthetic-recorder','synthetic-adapter',
clock_timestamp(),'SECOND','1.25','synthetic-unit',1.25,'synthetic-unit','synthetic-unit-v1',
'00000000-0000-4000-8000-000000000044','synthetic-schema');
DO $$ BEGIN
 IF (SELECT count(*) FROM fm_v14.m02_health_facts)<>1 THEN RAISE EXCEPTION 'PG-V14-004 fact insert'; END IF;
 IF (SELECT current_version_no FROM fm_v14.m02_fact_heads)<>1 THEN RAISE EXCEPTION 'PG-V14-005 head CAS'; END IF;
 IF EXISTS(SELECT 1 FROM fm_v14.m02_decision_eligible_facts) THEN RAISE EXCEPTION 'PG-V14-006 no TTL must block'; END IF;
END $$;
SET LOCAL ROLE fm_v14_m00;
DO $$ BEGIN
 IF (SELECT count(*) FROM fm_v14.m00_outbox)<>1 OR (SELECT count(*) FROM fm_v14.m00_audit_log)<>1 THEN
 RAISE EXCEPTION 'PG-V14-007 fact/outbox/audit atomic append'; END IF;
END $$;
SET LOCAL ROLE fm_v14_m04;
DO $$ BEGIN
 BEGIN
   UPDATE fm_v14.m02_health_facts SET raw_value='tampered';
   RAISE EXCEPTION 'PG-V14-008 M04 fact update unexpectedly allowed';
 EXCEPTION WHEN insufficient_privilege THEN NULL;
 END;
 BEGIN
   DELETE FROM fm_v14.m02_health_facts;
   RAISE EXCEPTION 'PG-V14-009 fact delete unexpectedly allowed';
 EXCEPTION WHEN insufficient_privilege THEN NULL;
 END;
END $$;
SELECT set_config('fm_v14.tenant_id','00000000-0000-4000-8000-000000000002',true);
DO $$ BEGIN
 IF EXISTS(SELECT 1 FROM fm_v14.m02_health_facts) THEN RAISE EXCEPTION 'PG-V14-010 cross-tenant leak'; END IF;
END $$;
SELECT set_config('fm_v14.tenant_id','00000000-0000-4000-8000-000000000001',true),
set_config('fm_v14.subject_person_id','00000000-0000-4000-8000-000000000022',true);
DO $$ BEGIN
 IF EXISTS(SELECT 1 FROM fm_v14.m02_health_facts) THEN RAISE EXCEPTION 'PG-V14-011 cross-subject leak'; END IF;
END $$;
SELECT set_config('fm_v14.subject_person_id','00000000-0000-4000-8000-000000000011',true),
set_config('fm_v14.actor_ref','synthetic-actor-b',true);
DO $$ BEGIN
 IF EXISTS(SELECT 1 FROM fm_v14.m02_health_facts) THEN RAISE EXCEPTION 'PG-V14-012 cross-actor leak'; END IF;
END $$;
SELECT set_config('fm_v14.actor_ref','synthetic-actor-a',true);
SET LOCAL ROLE fm_v14_m01;
SELECT fm_v14.revoke_consent(fm_v14.ctx_tenant(),'00000000-0000-4000-8000-000000000033',1);
DO $$ BEGIN
 IF NOT EXISTS(SELECT 1 FROM fm_v14.m01_consents WHERE status='REVOKED' AND consent_version=2) THEN
 RAISE EXCEPTION 'PG-V14-013 revoke version'; END IF;
 IF NOT EXISTS(SELECT 1 FROM fm_v14.m01_cancellation_signals WHERE authorization_epoch=2) THEN
 RAISE EXCEPTION 'PG-V14-014 cancellation signal'; END IF;
END $$;
SET LOCAL ROLE fm_v14_m04;
DO $$ BEGIN
 IF EXISTS(SELECT 1 FROM fm_v14.m02_health_facts) THEN RAISE EXCEPTION 'PG-V14-015 old context survives revoke'; END IF;
END $$;
SET LOCAL ROLE fm_v14_m00;
DO $$ BEGIN
 IF (SELECT count(*) FROM fm_v14.m00_outbox)<>2 THEN RAISE EXCEPTION 'PG-V14-016 revoke outbox missing'; END IF;
END $$;
-- No fixture persists. No objects or databases are dropped by this script.
ROLLBACK;
SELECT '16 synthetic PG16 assertions completed; concurrency/extensions remain separate' AS result;
