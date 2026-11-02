-- PREPARED / NOT_RUN. New disposable PG16 administrator only, after core_contracts.sql.
-- Transaction fixtures roll back. No production connection or real patient data.
\set ON_ERROR_STOP on
\encoding UTF8
BEGIN;
DO $$ BEGIN
 IF current_database() !~ '^fm_v14_synthetic_[a-z0-9_]+$' OR current_setting('server_version_num')::integer NOT BETWEEN 160000 AND 169999 THEN
  RAISE EXCEPTION 'Disposable PG16 only'; END IF;
 IF has_table_privilege('fm_v14_telemetry_ingest','fm_v14.m02_health_facts','INSERT') OR
    has_table_privilege('fm_v14_m07','fm_v14.m02_health_facts','INSERT') THEN RAISE EXCEPTION 'DEEP-PG-01 raw/aggregate fact-write boundary'; END IF;
 IF EXISTS(SELECT 1 FROM pg_trigger WHERE tgrelid='fm_v14.m02_timeseries_telemetry'::regclass AND NOT tgisinternal AND tgname<>'telemetry_immutable') THEN
  RAISE EXCEPTION 'DEEP-PG-02 unexpected per-point side-effect trigger'; END IF;
 IF NOT EXISTS(SELECT 1 FROM pg_class WHERE oid='fm_v14.m02_timeseries_telemetry'::regclass AND relrowsecurity AND relforcerowsecurity) THEN
  RAISE EXCEPTION 'DEEP-PG-03 telemetry FORCE RLS'; END IF;
 IF fm_v14.m17_required_review_roles('NUTRITIONIST',false,false,false)<>ARRAY['NUTRITIONIST'] THEN RAISE EXCEPTION 'DEEP-PG-04 routine single signoff'; END IF;
 IF fm_v14.m17_required_review_roles('HEALTH_MANAGER',true,true,true)<>ARRAY['HEALTH_MANAGER','PHYSICIAN','CLINICAL_PHARMACIST'] THEN
  RAISE EXCEPTION 'DEEP-PG-05 targeted escalation/dedup'; END IF;
END $$;
INSERT INTO fm_v14.m01_subjects(tenant_id,subject_person_id,subject_ref,subject_version) VALUES
 ('77000000-0000-4000-8000-000000000001','77000000-0000-4000-8000-000000000002','SYN_DEEP_SUBJECT',1),
 ('77000000-0000-4000-8000-000000000001','77000000-0000-4000-8000-000000000003','SYN_DEEP_OTHER',1);
INSERT INTO fm_v14.m01_authorization_barriers(tenant_id,subject_person_id) VALUES
 ('77000000-0000-4000-8000-000000000001','77000000-0000-4000-8000-000000000002');
INSERT INTO fm_v14.m01_consents(tenant_id,consent_id,subject_person_id,grantee_actor_ref,purpose,consent_scope,consent_version,status,
 policy_release_ref,eligibility_ref,eligibility_valid_until,valid_from,valid_until) VALUES
 ('77000000-0000-4000-8000-000000000001','77000000-0000-4000-8000-000000000004','77000000-0000-4000-8000-000000000002',
 'SYN_DEEP_ACTOR','SYN_DEEP_PURPOSE',ARRAY['TELEMETRY_WRITE','HEALTH_READ'],1,'ACTIVE','SYN_DEEP_POLICY','SYN_DEEP_ELIGIBILITY',
 clock_timestamp()+interval '1 hour',clock_timestamp()-interval '1 minute',clock_timestamp()+interval '1 hour');
SELECT set_config('fm_v14.tenant_id','77000000-0000-4000-8000-000000000001',true),
 set_config('fm_v14.subject_person_id','77000000-0000-4000-8000-000000000002',true),
 set_config('fm_v14.actor_ref','SYN_DEEP_ACTOR',true),set_config('fm_v14.purpose','SYN_DEEP_PURPOSE',true),
 set_config('fm_v14.consent_id','77000000-0000-4000-8000-000000000004',true),set_config('fm_v14.consent_version','1',true),
 set_config('fm_v14.authorization_epoch','1',true),set_config('fm_v14.policy_release_ref','SYN_DEEP_POLICY',true),
 set_config('fm_v14.eligibility_ref','SYN_DEEP_ELIGIBILITY',true);
CREATE TEMP TABLE deep_before AS SELECT (SELECT count(*) FROM fm_v14.m00_outbox) outbox_n,(SELECT count(*) FROM fm_v14.m02_health_facts) fact_n;
SET LOCAL ROLE fm_v14_telemetry_ingest;
INSERT INTO fm_v14.m02_timeseries_telemetry(tenant_id,subject_person_id,batch_ref,device_stream_ref,metric_code,measured_at,value,unit,source_ref,quality_flag)
 SELECT fm_v14.ctx_tenant(),fm_v14.ctx_subject(),'77000000-0000-4000-8000-000000000005','SYN_DEVICE','CGM_GLUCOSE_RAW',
 '2026-11-01T00:00:00Z'::timestamptz+g*interval '5 minutes',5.5,'mmol/L','SYN_DEVICE','VALID' FROM generate_series(0,287) g;
DO $$ BEGIN
 IF (SELECT count(*) FROM fm_v14.m02_timeseries_telemetry)<>288 THEN RAISE EXCEPTION 'DEEP-PG-06 batch append'; END IF;
 BEGIN
  INSERT INTO fm_v14.m02_timeseries_telemetry(tenant_id,subject_person_id,batch_ref,device_stream_ref,metric_code,measured_at,value,unit,source_ref,quality_flag)
  VALUES(fm_v14.ctx_tenant(),'77000000-0000-4000-8000-000000000003','77000000-0000-4000-8000-000000000005','SYN_DEVICE','CGM_GLUCOSE_RAW',clock_timestamp(),5.5,'mmol/L','SYN','VALID');
  RAISE EXCEPTION 'DEEP-PG-07 cross-subject write allowed';
 EXCEPTION WHEN insufficient_privilege THEN NULL; END;
 BEGIN
  INSERT INTO fm_v14.m02_timeseries_telemetry SELECT * FROM fm_v14.m02_timeseries_telemetry LIMIT 1;
  RAISE EXCEPTION 'DEEP-PG-08 duplicate allowed';
 EXCEPTION WHEN unique_violation THEN NULL; END;
END $$;
RESET ROLE;
DO $$ BEGIN
 IF (SELECT count(*) FROM fm_v14.m00_outbox)<>(SELECT outbox_n FROM deep_before) OR
    (SELECT count(*) FROM fm_v14.m02_health_facts)<>(SELECT fact_n FROM deep_before) THEN RAISE EXCEPTION 'DEEP-PG-09 telemetry emitted fact/outbox'; END IF;
 BEGIN
  INSERT INTO fm_v14.m02_freshness_policies(tenant_id,policy_id,metric_code,purpose,source_tier,policy_version,no_expiry,approval_status,time_basis)
  VALUES('77000000-0000-4000-8000-000000000001','77000000-0000-4000-8000-000000000006','SYN_METRIC','STANDARD_PLAN','TIER_2B_USER_CONFIRMED_REPORT',1,true,'PROPOSED','USER_CONFIRMATION');
  RAISE EXCEPTION 'DEEP-PG-10 confirmation policy broadened';
 EXCEPTION WHEN check_violation THEN NULL; END;
END $$;
ROLLBACK;
