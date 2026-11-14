-- Issue #26 synthetic PostgreSQL 16 acceptance.
-- Run only after the complete root SingleSource DDL in fm_v14_synthetic_*.
-- All rows/functions/triggers created here are rolled back at the end.
\set ON_ERROR_STOP on
\encoding UTF8
BEGIN;

DO $$
DECLARE
  n integer;
  def text;
  v_relation text;
BEGIN
  IF current_database() !~ '^fm_v14_synthetic_[a-z0-9_]+$' THEN
    RAISE EXCEPTION 'I26: synthetic database name required';
  END IF;
  IF current_setting('server_version_num')::integer NOT BETWEEN 160000 AND 169999 THEN
    RAISE EXCEPTION 'I26: PostgreSQL 16 required';
  END IF;

  SELECT count(*) INTO n
  FROM information_schema.columns
  WHERE table_schema='fm_v14' AND table_name='m00_outbox';
  IF n <> 16 THEN RAISE EXCEPTION 'I26: expected 16 Outbox columns, got %',n; END IF;

  SELECT count(*) INTO n FROM pg_constraint
  WHERE conrelid='fm_v14.m00_outbox'::regclass AND contype='c';
  IF n <> 8 THEN
    RAISE EXCEPTION 'I26: expected 8 Outbox-native CHECK constraints (5 scalar + 3 payload), got %',n;
  END IF;

  SELECT coalesce(string_agg(pg_get_constraintdef(oid),' '),'') INTO def
  FROM pg_constraint
  WHERE conrelid='fm_v14.m00_outbox'::regclass AND contype='c';
  IF def ~* '(metric_code|ingestion_method|observation_granularity|fact_type|aggregation_receipt_ref|lab_ref_low|lab_ref_high|functional_opt_low|functional_opt_high|normalized_unit|assay_method_code|structured_payload_json|source_tier|tier2b_confirmation|source_check_state|effective_time_precision)' THEN
    RAISE EXCEPTION 'I26: M02-only CHECK reference remains on M00 Outbox';
  END IF;

  SELECT count(*) INTO n FROM pg_constraint
  WHERE conrelid='fm_v14.m02_health_facts'::regclass AND contype='c';
  IF n < 12 THEN RAISE EXCEPTION 'I26: M02 health-fact CHECK constraints missing; found %',n; END IF;

  FOREACH def IN ARRAY ARRAY[
    'CGM_GLUCOSE_RAW','CGM_TIR_24H','lab_ref_low','lab_ref_high',
    'functional_opt_low','functional_opt_high','structured_payload_json',
    'TIER_2B_USER_CONFIRMED_REPORT','observation_granularity','assay_method_code',
    'lab_ref_low <= lab_ref_high','functional_opt_low <= functional_opt_high'
  ] LOOP
    IF NOT EXISTS (
      SELECT 1 FROM pg_constraint
      WHERE conrelid='fm_v14.m02_health_facts'::regclass AND contype='c'
        AND pg_get_constraintdef(oid) ILIKE '%'||def||'%'
    ) THEN RAISE EXCEPTION 'I26: expected M02 constraint signature absent: %',def; END IF;
  END LOOP;

  FOREACH v_relation IN ARRAY ARRAY[
    'm00_event_identity','m00_outbox','m00_outbox_default',
    'm00_inbox','m00_audit_log','m00_audit_log_default'
  ] LOOP
    IF NOT EXISTS (
      SELECT 1 FROM pg_class
      WHERE oid=to_regclass('fm_v14.'||v_relation)
        AND relrowsecurity AND relforcerowsecurity
    ) THEN
      RAISE EXCEPTION 'I26: FORCE RLS missing on %',v_relation;
    END IF;
  END LOOP;

  IF NOT EXISTS (
    SELECT 1 FROM pg_constraint
    WHERE conrelid='fm_v14.m00_outbox'::regclass
      AND contype='f' AND confrelid='fm_v14.m00_event_identity'::regclass
  ) THEN RAISE EXCEPTION 'I26: Outbox event-identity FK missing'; END IF;

  IF EXISTS (
    SELECT 1 FROM pg_roles WHERE rolname IN ('fm_v14_m00','fm_v14_m02')
      AND (rolsuper OR rolbypassrls OR rolcanlogin)
  ) THEN RAISE EXCEPTION 'I26: unsafe M00/M02 role attributes'; END IF;

  IF NOT has_table_privilege('fm_v14_m00','fm_v14.m00_outbox','INSERT')
     OR NOT has_table_privilege('fm_v14_m00','fm_v14.m00_outbox','SELECT')
     OR NOT has_table_privilege('fm_v14_m00','fm_v14.m00_outbox','UPDATE')
     OR has_table_privilege('fm_v14_m00','fm_v14.m00_outbox','DELETE')
     OR NOT has_table_privilege('fm_v14_m01','fm_v14.m00_outbox','INSERT')
     OR has_table_privilege('fm_v14_m01','fm_v14.m00_outbox','UPDATE')
     OR NOT has_table_privilege('fm_v14_m02','fm_v14.m00_outbox','INSERT')
     OR has_table_privilege('fm_v14_m02','fm_v14.m00_outbox','SELECT')
     OR has_table_privilege('fm_v14_m02','fm_v14.m00_outbox','UPDATE')
     OR has_table_privilege('fm_v14_m02','fm_v14.m00_outbox','DELETE')
     OR NOT has_table_privilege('fm_v14_m04','fm_v14.m00_outbox','INSERT')
     OR has_table_privilege('fm_v14_m04','fm_v14.m00_outbox','UPDATE')
     OR has_table_privilege('fm_v14_reader','fm_v14.m00_outbox','SELECT')
     OR NOT has_table_privilege('fm_v14_m00','fm_v14.m00_inbox','INSERT')
     OR has_table_privilege('fm_v14_m00','fm_v14.m02_health_facts','SELECT')
     OR NOT has_table_privilege('fm_v14_m02','fm_v14.m02_health_facts','INSERT')
     OR NOT has_function_privilege('fm_v14_m02','fm_v14.emit_local_event(uuid,uuid,bigint,text,text,text,text)','EXECUTE')
     OR has_function_privilege('fm_v14_m00','fm_v14.emit_local_event(uuid,uuid,bigint,text,text,text,text)','EXECUTE')
  THEN RAISE EXCEPTION 'I26: M00/M01/M02/M04/reader least-privilege matrix mismatch'; END IF;
END $$;

-- M02 preservation probe: all three non-finite normalized values must still be rejected by the M02-specific CHECK.
DO $i26_m02_nonfinite$
DECLARE
  v_tenant uuid := '00000000-0000-4000-8000-000000000081';
  v_subject uuid := '00000000-0000-4000-8000-000000000082';
  v_label text;
  v_value numeric;
  v_fact uuid;
  v_fact_version uuid;
  v_decision uuid;
  v_constraint text;
  v_definition text;
BEGIN
  INSERT INTO fm_v14.m01_subjects(tenant_id,subject_person_id,subject_ref,subject_version)
  VALUES(v_tenant,v_subject,'issue26-m02-check-probe',1);

  FOR v_label, v_value IN
    SELECT label, value FROM (VALUES
      ('NaN','NaN'::numeric),
      ('Infinity','Infinity'::numeric),
      ('-Infinity','-Infinity'::numeric)
    ) AS cases(label,value)
  LOOP
    v_fact := gen_random_uuid();
    v_fact_version := gen_random_uuid();
    v_decision := gen_random_uuid();

    INSERT INTO fm_v14.m02_fact_heads(tenant_id,subject_person_id,fact_id,current_version_no)
    VALUES(v_tenant,v_subject,v_fact,0);

    INSERT INTO fm_v14.m02_hfg_decisions(
      tenant_id,decision_id,subject_person_id,proposal_ref,idempotency_key,
      request_hash,outcome,submitted_by_actor_ref
    ) VALUES(
      v_tenant,v_decision,v_subject,gen_random_uuid(),
      'issue26-m02-'||v_decision::text,repeat('a',64),'ACCEPTED','synthetic-qa'
    );

    BEGIN
      INSERT INTO fm_v14.m02_health_facts(
        tenant_id,subject_person_id,fact_id,fact_version_id,version_no,expected_version,
        fact_type,metric_code,source_ref,source_context_ref,source_tier,
        source_origin,ingestion_method,source_check_state,
        asserted_by_actor_ref,recorded_by_actor_ref,submitted_by_actor_ref,
        effective_time_precision,normalized_value,normalized_unit,unit_dictionary_version,
        hfg_decision_ref,payload_schema_ref,payload
      ) VALUES(
        v_tenant,v_subject,v_fact,v_fact_version,1,0,
        'LAB_RESULT','SYNTHETIC_LAB_VALUE','synthetic-source','synthetic-context',
        'TIER_4_USER_SELF_REPORTED','SYNTHETIC','MANUAL','USER_ASSERTED',
        'synthetic-qa','synthetic-qa','synthetic-qa',
        'UNKNOWN',v_value,'mg/dL','synthetic-units-v1',
        v_decision,'synthetic.fact.v1',jsonb_build_object('record_kind','FACT')
      );
      RAISE EXCEPTION 'I26: M02 accepted non-finite normalized_value %',v_label;
    EXCEPTION WHEN check_violation THEN
      GET STACKED DIAGNOSTICS v_constraint = CONSTRAINT_NAME;
      SELECT pg_get_constraintdef(oid) INTO v_definition
      FROM pg_constraint
      WHERE conrelid='fm_v14.m02_health_facts'::regclass AND conname=v_constraint;
      IF v_definition IS NULL
         OR v_definition NOT ILIKE '%normalized_value%'
         OR v_definition NOT ILIKE '%NaN%'
         OR v_definition NOT ILIKE '%Infinity%' THEN
        RAISE EXCEPTION 'I26: expected normalized_value finite-value CHECK for %, got constraint %: %',
          v_label,v_constraint,v_definition;
      END IF;
    END;
  END LOOP;
END $i26_m02_nonfinite$;

CREATE FUNCTION fm_v14.i26_assert_outbox_rejected(
  p_label text, p_aggregate_version bigint, p_event_type text,
  p_schema_version integer, p_sequence_no bigint, p_payload jsonb,
  p_missing_identity boolean DEFAULT false,
  p_delivery_state text DEFAULT 'PENDING'
) RETURNS void LANGUAGE plpgsql
SET search_path=pg_catalog,fm_v14 AS $$
DECLARE
  e uuid := gen_random_uuid();
  tm timestamptz := clock_timestamp();
  rejected boolean := false;
BEGIN
  IF NOT p_missing_identity THEN
    INSERT INTO fm_v14.m00_event_identity(tenant_id,event_id,producer,payload_hash,occurred_at)
    VALUES(fm_v14.ctx_tenant(),e,'I26_TEST',repeat('a',64),tm);
  END IF;
  BEGIN
    INSERT INTO fm_v14.m00_outbox(
      tenant_id,event_id,occurred_at,aggregate_ref,aggregate_version,event_type,
      schema_version,producer,aggregate_type,aggregate_id,sequence_no,trace_id,
      payload,delivery_state
    ) VALUES(
      fm_v14.ctx_tenant(),e,tm,'00000000-0000-4000-8000-000000000099',
      p_aggregate_version,p_event_type,p_schema_version,'I26_TEST','i26',
      'i26-object',p_sequence_no,'i26-trace',p_payload,p_delivery_state
    );
  EXCEPTION WHEN check_violation OR foreign_key_violation THEN
    rejected := true;
  END;
  IF NOT rejected THEN RAISE EXCEPTION 'I26 expected Outbox rejection: %',p_label; END IF;
END $$;
REVOKE ALL ON FUNCTION fm_v14.i26_assert_outbox_rejected(text,bigint,text,integer,bigint,jsonb,boolean,text) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION fm_v14.i26_assert_outbox_rejected(text,bigint,text,integer,bigint,jsonb,boolean,text) TO fm_v14_m00;

CREATE FUNCTION fm_v14.i26_fail_audit() RETURNS trigger LANGUAGE plpgsql
SET search_path=pg_catalog,fm_v14 AS $$
BEGIN
  IF NEW.action_code='m00.issue26.rollback' THEN
    RAISE EXCEPTION 'I26 forced audit failure' USING ERRCODE='P0001';
  END IF;
  RETURN NEW;
END $$;
CREATE TRIGGER i26_force_audit_failure
BEFORE INSERT ON fm_v14.m00_audit_log
FOR EACH ROW EXECUTE FUNCTION fm_v14.i26_fail_audit();

SELECT set_config('fm_v14.tenant_id','00000000-0000-4000-8000-000000000026',true),
       set_config('fm_v14.actor_ref','synthetic-i26-actor',true),
       set_config('fm_v14.trace_id','synthetic-i26-trace',true);

-- emit_local_event is granted to M02/M01/M04, not to M00.
SET LOCAL ROLE fm_v14_m02;
DO $i26_positive$
DECLARE
  e uuid;
BEGIN
  e := fm_v14.emit_local_event(
    fm_v14.ctx_tenant(),'00000000-0000-4000-8000-000000000099',1,
    'I26_TEST','issue26','m00.issue26.valid','ISSUE26_TEST'
  );
  PERFORM set_config('fm_v14.i26_event_id',e::text,true);
END $i26_positive$;
RESET ROLE;

DO $i26_positive_assert$
DECLARE
  e uuid := current_setting('fm_v14.i26_event_id')::uuid;
BEGIN
  IF (SELECT count(*) FROM fm_v14.m00_event_identity WHERE event_id=e)<>1
     OR (SELECT count(*) FROM fm_v14.m00_outbox WHERE event_id=e)<>1
     OR (SELECT count(*) FROM fm_v14.m00_audit_log WHERE object_ref='00000000-0000-4000-8000-000000000099')<1
  THEN RAISE EXCEPTION 'I26 positive M02 event/Outbox/Audit atomic append failed'; END IF;
END $i26_positive_assert$;

-- M00 executes delivery, Inbox receipt, idempotency and tenant-RLS operations.
SET LOCAL ROLE fm_v14_m00;
DO $i26_m00_assertions$
DECLARE
  e uuid := current_setting('fm_v14.i26_event_id')::uuid;
  inserted bigint;
  cross_event uuid := gen_random_uuid();
  cross_time timestamptz := clock_timestamp();
BEGIN
  INSERT INTO fm_v14.m00_event_identity(tenant_id,event_id,producer,payload_hash,occurred_at)
  SELECT tenant_id,event_id,producer,payload_hash,occurred_at
  FROM fm_v14.m00_event_identity
  WHERE tenant_id=fm_v14.ctx_tenant() AND event_id=e
  ON CONFLICT(tenant_id,event_id) DO NOTHING;
  GET DIAGNOSTICS inserted=ROW_COUNT;
  IF inserted<>0 THEN RAISE EXCEPTION 'I26 EventIdentity duplicate was not idempotent'; END IF;

  INSERT INTO fm_v14.m00_outbox(
    tenant_id,event_id,occurred_at,aggregate_ref,aggregate_version,event_type,
    schema_version,producer,aggregate_type,aggregate_id,sequence_no,trace_id,
    correlation_id,causation_id,payload,delivery_state
  )
  SELECT tenant_id,event_id,occurred_at,aggregate_ref,aggregate_version,event_type,
    schema_version,producer,aggregate_type,aggregate_id,sequence_no,trace_id,
    correlation_id,causation_id,payload,delivery_state
  FROM fm_v14.m00_outbox
  WHERE tenant_id=fm_v14.ctx_tenant() AND event_id=e
  ON CONFLICT(tenant_id,occurred_at,event_id) DO NOTHING;
  GET DIAGNOSTICS inserted=ROW_COUNT;
  IF inserted<>0 THEN RAISE EXCEPTION 'I26 Outbox duplicate was not idempotent'; END IF;

  INSERT INTO fm_v14.m00_inbox(tenant_id,consumer,event_id,payload_hash,receipt_ref)
  VALUES(fm_v14.ctx_tenant(),'i26-consumer',e,repeat('b',64),'i26-receipt-1')
  ON CONFLICT(tenant_id,consumer,event_id) DO NOTHING;
  GET DIAGNOSTICS inserted=ROW_COUNT;
  IF inserted<>1 THEN RAISE EXCEPTION 'I26 first Inbox receipt was not inserted'; END IF;

  INSERT INTO fm_v14.m00_inbox(tenant_id,consumer,event_id,payload_hash,receipt_ref)
  VALUES(fm_v14.ctx_tenant(),'i26-consumer',e,repeat('b',64),'i26-receipt-duplicate')
  ON CONFLICT(tenant_id,consumer,event_id) DO NOTHING;
  GET DIAGNOSTICS inserted=ROW_COUNT;
  IF inserted<>0 OR
     (SELECT count(*) FROM fm_v14.m00_inbox WHERE event_id=e AND consumer='i26-consumer')<>1
  THEN RAISE EXCEPTION 'I26 Inbox duplicate delivery was not idempotent'; END IF;

  PERFORM fm_v14.i26_assert_outbox_rejected('aggregate_version',0,'m00.i26.valid',1,1,
    '{"object_ref":"x","aggregate_version":1,"reason_code":"I26"}'::jsonb);
  PERFORM fm_v14.i26_assert_outbox_rejected('event_type',1,'X',1,1,
    '{"object_ref":"x","aggregate_version":1,"reason_code":"I26"}'::jsonb);
  PERFORM fm_v14.i26_assert_outbox_rejected('schema_version',1,'m00.i26.valid',0,1,
    '{"object_ref":"x","aggregate_version":1,"reason_code":"I26"}'::jsonb);
  PERFORM fm_v14.i26_assert_outbox_rejected('sequence_no',1,'m00.i26.valid',1,0,
    '{"object_ref":"x","aggregate_version":1,"reason_code":"I26"}'::jsonb);
  PERFORM fm_v14.i26_assert_outbox_rejected('delivery_state',1,'m00.i26.valid',1,1,
    '{"object_ref":"x","aggregate_version":1,"reason_code":"I26"}'::jsonb,false,'COMPLETED');
  PERFORM fm_v14.i26_assert_outbox_rejected('payload_not_object',1,'m00.i26.valid',1,1,'[]'::jsonb);
  PERFORM fm_v14.i26_assert_outbox_rejected('payload_extra_key',1,'m00.i26.valid',1,1,
    '{"object_ref":"x","aggregate_version":1,"reason_code":"I26","extra":"x"}'::jsonb);
  PERFORM fm_v14.i26_assert_outbox_rejected('payload_nested_object',1,'m00.i26.valid',1,1,
    '{"object_ref":{"nested":"x"},"aggregate_version":1,"reason_code":"I26"}'::jsonb);
  PERFORM fm_v14.i26_assert_outbox_rejected('payload_nested_array',1,'m00.i26.valid',1,1,
    '{"object_ref":["x"],"aggregate_version":1,"reason_code":"I26"}'::jsonb);
  PERFORM fm_v14.i26_assert_outbox_rejected('payload_empty_nested_array',1,'m00.i26.valid',1,1,
    '{"object_ref":[],"aggregate_version":1,"reason_code":"I26"}'::jsonb);
  PERFORM fm_v14.i26_assert_outbox_rejected('event_identity_fk',1,'m00.i26.valid',1,1,
    '{"object_ref":"x","aggregate_version":1,"reason_code":"I26"}'::jsonb,true);

  INSERT INTO fm_v14.m00_event_identity(tenant_id,event_id,producer,payload_hash,occurred_at)
  VALUES('00000000-0000-4000-8000-000000000026',cross_event,'I26_TEST',repeat('c',64),cross_time);
  PERFORM set_config('fm_v14.tenant_id','00000000-0000-4000-8000-000000000027',true);
  IF EXISTS(SELECT 1 FROM fm_v14.m00_outbox WHERE event_id=e) THEN
    RAISE EXCEPTION 'I26 cross-tenant Outbox read leaked';
  END IF;
  BEGIN
    INSERT INTO fm_v14.m00_outbox(
      tenant_id,event_id,occurred_at,aggregate_ref,aggregate_version,event_type,
      schema_version,producer,aggregate_type,aggregate_id,sequence_no,trace_id,payload
    ) VALUES(
      '00000000-0000-4000-8000-000000000026',cross_event,cross_time,
      '00000000-0000-4000-8000-000000000099',1,'m00.i26.cross-tenant',1,
      'I26_TEST','i26','cross-tenant',1,'i26-trace',
      jsonb_build_object('object_ref','cross-tenant','aggregate_version',1,'reason_code','I26')
    );
    RAISE EXCEPTION 'I26 cross-tenant Outbox write unexpectedly succeeded';
  EXCEPTION WHEN insufficient_privilege THEN NULL;
  END;
  PERFORM set_config('fm_v14.tenant_id','00000000-0000-4000-8000-000000000026',true);
  IF EXISTS(SELECT 1 FROM fm_v14.m00_outbox WHERE event_id=cross_event) THEN
    RAISE EXCEPTION 'I26 cross-tenant Outbox write persisted';
  END IF;
END $i26_m00_assertions$;
RESET ROLE;

SELECT set_config('fm_v14.i26_before_identity',(SELECT count(*)::text FROM fm_v14.m00_event_identity),true),
       set_config('fm_v14.i26_before_outbox',(SELECT count(*)::text FROM fm_v14.m00_outbox),true),
       set_config('fm_v14.i26_before_audit',(SELECT count(*)::text FROM fm_v14.m00_audit_log),true);
SET LOCAL ROLE fm_v14_m02;
DO $i26_rollback$
DECLARE
  failed boolean := false;
BEGIN
  BEGIN
    PERFORM fm_v14.emit_local_event(
      fm_v14.ctx_tenant(),'00000000-0000-4000-8000-000000000098',1,
      'I26_TEST','issue26','m00.issue26.rollback','ISSUE26_ROLLBACK'
    );
  EXCEPTION WHEN raise_exception THEN failed := true;
  END;
  IF NOT failed THEN RAISE EXCEPTION 'I26 rollback injection did not fail'; END IF;
END $i26_rollback$;
RESET ROLE;

DO $i26_rollback_assert$
BEGIN
  IF (SELECT count(*) FROM fm_v14.m00_event_identity)<>current_setting('fm_v14.i26_before_identity')::bigint
     OR (SELECT count(*) FROM fm_v14.m00_outbox)<>current_setting('fm_v14.i26_before_outbox')::bigint
     OR (SELECT count(*) FROM fm_v14.m00_audit_log)<>current_setting('fm_v14.i26_before_audit')::bigint
  THEN RAISE EXCEPTION 'I26 event/Outbox/Audit partial transaction persisted'; END IF;
END $i26_rollback_assert$;

ROLLBACK;
SELECT 'I26_PG16_PASS: DDL structure, M02 constraint preservation, least privilege, FORCE RLS, positive/negative, EventIdentity/Outbox/Inbox idempotency and atomic rollback' AS result;
