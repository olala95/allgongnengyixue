-- Issue #26 minimum-patch regression. Synthetic PostgreSQL 16 only.
\set ON_ERROR_STOP on
\encoding UTF8

DO $$
DECLARE
  outbox_cols text[];
  outbox_defs text[];
  m02_defs text[];
  d text;
BEGIN
  IF current_database() !~ '^fm_v14_synthetic_[a-z0-9_]+$' THEN
    RAISE EXCEPTION 'ISSUE26_SYNTHETIC_DATABASE_REQUIRED';
  END IF;
  IF current_setting('server_version_num')::integer NOT BETWEEN 160000 AND 169999 THEN
    RAISE EXCEPTION 'ISSUE26_POSTGRESQL_16_REQUIRED';
  END IF;

  SELECT array_agg(column_name::text ORDER BY ordinal_position)
    INTO outbox_cols
  FROM information_schema.columns
  WHERE table_schema='fm_v14' AND table_name='m00_outbox';
  IF outbox_cols IS DISTINCT FROM ARRAY[
    'tenant_id','event_id','occurred_at','aggregate_ref','aggregate_version',
    'event_type','schema_version','producer','aggregate_type','aggregate_id',
    'sequence_no','trace_id','correlation_id','causation_id','payload','delivery_state'
  ]::text[] THEN
    RAISE EXCEPTION 'ISSUE26_OUTBOX_COLUMN_CONTRACT_CHANGED: %',outbox_cols;
  END IF;

  SELECT array_agg(pg_get_constraintdef(oid)) INTO outbox_defs
  FROM pg_constraint
  WHERE conrelid='fm_v14.m00_outbox'::regclass AND contype='c';
  IF coalesce(cardinality(outbox_defs),0)<>8 THEN
    RAISE EXCEPTION 'ISSUE26_OUTBOX_EXPECTS_8_NATIVE_CHECKS: %',coalesce(cardinality(outbox_defs),0);
  END IF;
  FOREACH d IN ARRAY outbox_defs LOOP
    IF position('metric_code' in lower(d))>0
       OR position('ingestion_method' in lower(d))>0
       OR position('observation_granularity' in lower(d))>0
       OR position('fact_type' in lower(d))>0
       OR position('aggregation_receipt_ref' in lower(d))>0
       OR position('lab_ref_low' in lower(d))>0
       OR position('lab_ref_high' in lower(d))>0
       OR position('functional_opt_low' in lower(d))>0
       OR position('functional_opt_high' in lower(d))>0
       OR position('normalized_unit' in lower(d))>0
       OR position('assay_method_code' in lower(d))>0
       OR position('structured_payload_json' in lower(d))>0
       OR position('source_tier' in lower(d))>0
       OR position('tier2b_confirmation' in lower(d))>0
       OR position('source_check_state' in lower(d))>0
       OR position('effective_time_precision' in lower(d))>0 THEN
      RAISE EXCEPTION 'ISSUE26_M02_ONLY_CHECK_FOUND_ON_OUTBOX: %',d;
    END IF;
  END LOOP;

  SELECT array_agg(pg_get_constraintdef(oid)) INTO m02_defs
  FROM pg_constraint
  WHERE conrelid='fm_v14.m02_health_facts'::regclass AND contype='c';
  IF NOT EXISTS(SELECT 1 FROM unnest(m02_defs) x(definition)
                WHERE definition ILIKE '%CGM_GLUCOSE_RAW%' AND definition ILIKE '%HIGH_FREQUENCY_RAW%')
     OR NOT EXISTS(SELECT 1 FROM unnest(m02_defs) x(definition)
                WHERE definition ILIKE '%aggregation_receipt_ref%' AND definition ILIKE '%DERIVED_VALUE%')
     OR NOT EXISTS(SELECT 1 FROM unnest(m02_defs) x(definition)
                WHERE definition ILIKE '%CGM_TIR_24H%' AND definition ILIKE '%observation_granularity%')
     OR NOT EXISTS(SELECT 1 FROM unnest(m02_defs) x(definition)
                WHERE definition ILIKE '%lab_ref_low%' AND definition ILIKE '%NaN%')
     OR NOT EXISTS(SELECT 1 FROM unnest(m02_defs) x(definition)
                WHERE definition ILIKE '%lab_ref_high%' AND definition ILIKE '%NaN%')
     OR NOT EXISTS(SELECT 1 FROM unnest(m02_defs) x(definition)
                WHERE definition ILIKE '%functional_opt_low%' AND definition ILIKE '%NaN%')
     OR NOT EXISTS(SELECT 1 FROM unnest(m02_defs) x(definition)
                WHERE definition ILIKE '%functional_opt_high%' AND definition ILIKE '%NaN%')
     OR NOT EXISTS(SELECT 1 FROM unnest(m02_defs) x(definition)
                WHERE definition ILIKE '%lab_ref_low%' AND definition ILIKE '%lab_ref_high%' AND position('<=' in definition)>0)
     OR NOT EXISTS(SELECT 1 FROM unnest(m02_defs) x(definition)
                WHERE definition ILIKE '%functional_opt_low%' AND definition ILIKE '%functional_opt_high%' AND position('<=' in definition)>0)
     OR NOT EXISTS(SELECT 1 FROM unnest(m02_defs) x(definition)
                WHERE definition ILIKE '%normalized_unit%' AND definition ILIKE '%assay_method_code%')
     OR NOT EXISTS(SELECT 1 FROM unnest(m02_defs) x(definition)
                WHERE definition ILIKE '%structured_payload_json%' AND definition ILIKE '%ai_inference%' AND definition ILIKE '%reasoning_trace%')
     OR NOT EXISTS(SELECT 1 FROM unnest(m02_defs) x(definition)
                WHERE definition ILIKE '%tier2b_confirmation%' AND definition ILIKE '%source_check_state%' AND definition ILIKE '%effective_time_precision%') THEN
    RAISE EXCEPTION 'ISSUE26_M02_ORIGINAL_SAFETY_CHECKS_NOT_PRESERVED';
  END IF;

  IF NOT EXISTS(SELECT 1 FROM pg_class WHERE oid='fm_v14.m00_outbox'::regclass AND relrowsecurity AND relforcerowsecurity)
     OR NOT EXISTS(SELECT 1 FROM pg_class WHERE oid='fm_v14.m00_outbox_default'::regclass AND relrowsecurity AND relforcerowsecurity)
     OR NOT EXISTS(SELECT 1 FROM pg_inherits WHERE inhparent='fm_v14.m00_outbox'::regclass AND inhrelid='fm_v14.m00_outbox_default'::regclass)
     OR NOT EXISTS(SELECT 1 FROM pg_constraint WHERE conrelid='fm_v14.m00_outbox'::regclass AND contype='f' AND confrelid='fm_v14.m00_event_identity'::regclass) THEN
    RAISE EXCEPTION 'ISSUE26_OUTBOX_RLS_PARTITION_OR_FK_MISSING';
  END IF;

  IF NOT has_table_privilege('fm_v14_m00','fm_v14.m00_outbox','SELECT')
     OR NOT has_table_privilege('fm_v14_m00','fm_v14.m00_outbox','INSERT')
     OR NOT has_table_privilege('fm_v14_m00','fm_v14.m00_outbox','UPDATE')
     OR has_table_privilege('fm_v14_m00','fm_v14.m00_outbox','DELETE')
     OR NOT has_table_privilege('fm_v14_m02','fm_v14.m00_outbox','INSERT')
     OR has_table_privilege('fm_v14_m02','fm_v14.m00_outbox','SELECT')
     OR has_table_privilege('fm_v14_m02','fm_v14.m00_outbox','UPDATE')
     OR has_table_privilege('fm_v14_m01','fm_v14.m00_outbox','UPDATE')
     OR NOT has_table_privilege('fm_v14_m01','fm_v14.m00_outbox','INSERT')
     OR has_table_privilege('fm_v14_m04','fm_v14.m00_outbox','UPDATE')
     OR NOT has_table_privilege('fm_v14_m04','fm_v14.m00_outbox','INSERT')
     OR has_table_privilege('fm_v14_reader','fm_v14.m00_outbox','SELECT') THEN
    RAISE EXCEPTION 'ISSUE26_OUTBOX_ROLE_GRANTS_CHANGED';
  END IF;
END $$;

-- Positive Outbox/Inbox write, duplicate no-op, and committed visibility.
BEGIN;
SET LOCAL ROLE fm_v14_m00;
SELECT set_config('fm_v14.tenant_id','00000000-0000-4000-8000-000000000001',true);
INSERT INTO fm_v14.m00_event_identity(tenant_id,event_id,producer,payload_hash,occurred_at)
VALUES('00000000-0000-4000-8000-000000000001','00000000-0000-4000-8000-000000000101',
       'SYNTHETIC',repeat('a',64),TIMESTAMPTZ '2026-11-06 00:00:00+00');
INSERT INTO fm_v14.m00_outbox(
 tenant_id,event_id,occurred_at,aggregate_ref,aggregate_version,event_type,schema_version,
 producer,aggregate_type,aggregate_id,sequence_no,trace_id,payload
) VALUES(
 '00000000-0000-4000-8000-000000000001','00000000-0000-4000-8000-000000000101',
 TIMESTAMPTZ '2026-11-06 00:00:00+00','00000000-0000-4000-8000-000000000111',
 1,'synthetic.event.created',1,'SYNTHETIC','SYNTHETIC',
 '00000000-0000-4000-8000-000000000111',1,'issue26-synthetic-trace',
 jsonb_build_object('object_ref','00000000-0000-4000-8000-000000000111',
                    'aggregate_version',1,'reason_code','SYNTHETIC_TEST')
);
INSERT INTO fm_v14.m00_inbox(tenant_id,consumer,event_id,payload_hash,receipt_ref)
VALUES('00000000-0000-4000-8000-000000000001','issue26-regression-consumer',
       '00000000-0000-4000-8000-000000000101',repeat('a',64),'SYNTHETIC_RECEIPT');
DO $$
DECLARE affected integer;
BEGIN
  INSERT INTO fm_v14.m00_event_identity(tenant_id,event_id,producer,payload_hash,occurred_at)
  VALUES('00000000-0000-4000-8000-000000000001','00000000-0000-4000-8000-000000000101',
         'SYNTHETIC',repeat('a',64),TIMESTAMPTZ '2026-11-06 00:00:00+00') ON CONFLICT DO NOTHING;
  GET DIAGNOSTICS affected=ROW_COUNT;
  IF affected<>0 THEN RAISE EXCEPTION 'ISSUE26_EVENT_IDENTITY_DUPLICATE_NOT_IDEMPOTENT'; END IF;

  INSERT INTO fm_v14.m00_outbox(
    tenant_id,event_id,occurred_at,aggregate_ref,aggregate_version,event_type,schema_version,
    producer,aggregate_type,aggregate_id,sequence_no,trace_id,payload
  ) VALUES(
    '00000000-0000-4000-8000-000000000001','00000000-0000-4000-8000-000000000101',
    TIMESTAMPTZ '2026-11-06 00:00:00+00','00000000-0000-4000-8000-000000000111',
    1,'synthetic.event.created',1,'SYNTHETIC','SYNTHETIC',
    '00000000-0000-4000-8000-000000000111',1,'issue26-synthetic-trace',
    jsonb_build_object('object_ref','00000000-0000-4000-8000-000000000111',
                       'aggregate_version',1,'reason_code','SYNTHETIC_TEST')
  ) ON CONFLICT DO NOTHING;
  GET DIAGNOSTICS affected=ROW_COUNT;
  IF affected<>0 THEN RAISE EXCEPTION 'ISSUE26_OUTBOX_DUPLICATE_NOT_IDEMPOTENT'; END IF;

  INSERT INTO fm_v14.m00_inbox(tenant_id,consumer,event_id,payload_hash,receipt_ref)
  VALUES('00000000-0000-4000-8000-000000000001','issue26-regression-consumer',
         '00000000-0000-4000-8000-000000000101',repeat('a',64),'SYNTHETIC_RECEIPT')
  ON CONFLICT DO NOTHING;
  GET DIAGNOSTICS affected=ROW_COUNT;
  IF affected<>0 THEN RAISE EXCEPTION 'ISSUE26_INBOX_DUPLICATE_NOT_IDEMPOTENT'; END IF;
END $$;
COMMIT;

DO $$
BEGIN
  IF (SELECT count(*) FROM fm_v14.m00_event_identity WHERE tenant_id='00000000-0000-4000-8000-000000000001' AND event_id='00000000-0000-4000-8000-000000000101')<>1
     OR (SELECT count(*) FROM fm_v14.m00_outbox WHERE tenant_id='00000000-0000-4000-8000-000000000001' AND event_id='00000000-0000-4000-8000-000000000101')<>1
     OR (SELECT count(*) FROM fm_v14.m00_inbox WHERE tenant_id='00000000-0000-4000-8000-000000000001' AND consumer='issue26-regression-consumer' AND event_id='00000000-0000-4000-8000-000000000101')<>1 THEN
    RAISE EXCEPTION 'ISSUE26_COMMITTED_EVENT_NOT_VISIBLE';
  END IF;
END $$;

-- RLS read isolation and write isolation.
BEGIN;
SET LOCAL ROLE fm_v14_m00;
SELECT set_config('fm_v14.tenant_id','00000000-0000-4000-8000-000000000002',true);
DO $$
BEGIN
  IF EXISTS(SELECT 1 FROM fm_v14.m00_outbox WHERE event_id='00000000-0000-4000-8000-000000000101') THEN
    RAISE EXCEPTION 'ISSUE26_OUTBOX_CROSS_TENANT_READ';
  END IF;
  BEGIN
    INSERT INTO fm_v14.m00_event_identity(tenant_id,event_id,producer,payload_hash,occurred_at)
    VALUES('00000000-0000-4000-8000-000000000001',gen_random_uuid(),'SYNTHETIC',repeat('b',64),clock_timestamp());
    RAISE EXCEPTION 'ISSUE26_OUTBOX_CROSS_TENANT_INSERT_NOT_BLOCKED';
  EXCEPTION WHEN insufficient_privilege THEN NULL;
  END;
END $$;
ROLLBACK;

-- Negative CHECK/FK cases. Each failed Outbox insert rolls back its identity row.
BEGIN;
SET LOCAL ROLE fm_v14_m00;
SELECT set_config('fm_v14.tenant_id','00000000-0000-4000-8000-000000000001',true);
DO $$
DECLARE
  bad_case text; e uuid; tm timestamptz; agg uuid; p jsonb;
  v_event_type text; v_aggregate_version bigint; v_schema_version integer;
  v_sequence_no bigint; v_delivery_state text;
BEGIN
  FOREACH bad_case IN ARRAY ARRAY[
    'aggregate_version','event_type','schema_version','sequence_no','delivery_state',
    'payload_non_object','payload_extra_key','payload_nested_object','payload_nested_array'
  ] LOOP
    e:=gen_random_uuid(); tm:=clock_timestamp(); agg:=gen_random_uuid();
    p:=jsonb_build_object('object_ref',agg::text,'aggregate_version',1,'reason_code','SYNTHETIC_TEST');
    v_event_type:='synthetic.event.created'; v_aggregate_version:=1;
    v_schema_version:=1; v_sequence_no:=1; v_delivery_state:='PENDING';
    IF bad_case='aggregate_version' THEN v_aggregate_version:=0; END IF;
    IF bad_case='event_type' THEN v_event_type:='Invalid Event'; END IF;
    IF bad_case='schema_version' THEN v_schema_version:=0; END IF;
    IF bad_case='sequence_no' THEN v_sequence_no:=0; END IF;
    IF bad_case='delivery_state' THEN v_delivery_state:='INVALID'; END IF;
    IF bad_case='payload_non_object' THEN p:='[]'::jsonb; END IF;
    IF bad_case='payload_extra_key' THEN p:=p||jsonb_build_object('unexpected',true); END IF;
    IF bad_case='payload_nested_object' THEN p:=jsonb_build_object('object_ref',jsonb_build_object('nested',true),'aggregate_version',1,'reason_code','SYNTHETIC_TEST'); END IF;
    IF bad_case='payload_nested_array' THEN p:=jsonb_build_object('object_ref',agg::text,'aggregate_version',1,'reason_code',jsonb_build_array('SYNTHETIC_TEST')); END IF;

    BEGIN
      INSERT INTO fm_v14.m00_event_identity(tenant_id,event_id,producer,payload_hash,occurred_at)
      VALUES('00000000-0000-4000-8000-000000000001',e,'SYNTHETIC',repeat('b',64),tm);
      INSERT INTO fm_v14.m00_outbox(
        tenant_id,event_id,occurred_at,aggregate_ref,aggregate_version,event_type,schema_version,
        producer,aggregate_type,aggregate_id,sequence_no,trace_id,payload,delivery_state
      ) VALUES(
        '00000000-0000-4000-8000-000000000001',e,tm,agg,v_aggregate_version,v_event_type,
        v_schema_version,'SYNTHETIC','SYNTHETIC',agg::text,v_sequence_no,'issue26-negative-trace',p,v_delivery_state
      );
      RAISE EXCEPTION 'ISSUE26_EXPECTED_CHECK_VIOLATION_NOT_RAISED: %',bad_case;
    EXCEPTION WHEN check_violation THEN NULL;
    END;
    IF EXISTS(SELECT 1 FROM fm_v14.m00_event_identity WHERE tenant_id='00000000-0000-4000-8000-000000000001' AND event_id=e) THEN
      RAISE EXCEPTION 'ISSUE26_NEGATIVE_CASE_LEFT_EVENT_IDENTITY: %',bad_case;
    END IF;
  END LOOP;

  BEGIN
    INSERT INTO fm_v14.m00_outbox(
      tenant_id,event_id,occurred_at,aggregate_ref,aggregate_version,event_type,schema_version,
      producer,aggregate_type,aggregate_id,sequence_no,trace_id,payload
    ) VALUES(
      '00000000-0000-4000-8000-000000000001',gen_random_uuid(),clock_timestamp(),gen_random_uuid(),
      1,'synthetic.event.created',1,'SYNTHETIC','SYNTHETIC','synthetic-aggregate',1,
      'issue26-fk-negative-trace',
      jsonb_build_object('object_ref','synthetic-aggregate','aggregate_version',1,'reason_code','SYNTHETIC_TEST')
    );
    RAISE EXCEPTION 'ISSUE26_EXPECTED_EVENT_IDENTITY_FK_NOT_RAISED';
  EXCEPTION WHEN foreign_key_violation THEN NULL;
  END;
END $$;
ROLLBACK;

-- Event identity, Outbox and audit append commit atomically through M02's local unit of work.
BEGIN;
SET LOCAL ROLE fm_v14_m02;
SELECT set_config('fm_v14.tenant_id','00000000-0000-4000-8000-000000000001',true);
SELECT set_config('fm_v14.actor_ref','synthetic-actor-m02',true);
SELECT set_config('fm_v14.trace_id','issue26-commit-trace',true);
SELECT fm_v14.emit_local_event(
 '00000000-0000-4000-8000-000000000001','00000000-0000-4000-8000-000000000121',
 1,'M02','synthetic','synthetic.event.created','SYNTHETIC_TEST'
) AS committed_event_id \gset
COMMIT;
SELECT set_config('fm_v14.test.committed_event_id', :'committed_event_id', false);
DO $$
DECLARE e uuid:=current_setting('fm_v14.test.committed_event_id')::uuid;
BEGIN
  IF (SELECT count(*) FROM fm_v14.m00_event_identity WHERE tenant_id='00000000-0000-4000-8000-000000000001' AND event_id=e)<>1
     OR (SELECT count(*) FROM fm_v14.m00_outbox WHERE tenant_id='00000000-0000-4000-8000-000000000001' AND event_id=e)<>1
     OR (SELECT count(*) FROM fm_v14.m00_audit_log WHERE trace_ref='issue26-commit-trace')<>1 THEN
    RAISE EXCEPTION 'ISSUE26_EVENT_OUTBOX_AUDIT_ATOMIC_COMMIT_FAILED';
  END IF;
END $$;

-- Explicit caller rollback must remove all three records.
BEGIN;
SET LOCAL ROLE fm_v14_m02;
SELECT set_config('fm_v14.tenant_id','00000000-0000-4000-8000-000000000001',true);
SELECT set_config('fm_v14.actor_ref','synthetic-actor-m02',true);
SELECT set_config('fm_v14.trace_id','issue26-rollback-trace',true);
SELECT fm_v14.emit_local_event(
 '00000000-0000-4000-8000-000000000001','00000000-0000-4000-8000-000000000122',
 1,'M02','synthetic','synthetic.event.created','SYNTHETIC_TEST'
) AS rollback_event_id \gset
ROLLBACK;
SELECT set_config('fm_v14.test.rollback_event_id', :'rollback_event_id', false);
DO $$
DECLARE e uuid:=current_setting('fm_v14.test.rollback_event_id')::uuid;
BEGIN
  IF EXISTS(SELECT 1 FROM fm_v14.m00_event_identity WHERE event_id=e)
     OR EXISTS(SELECT 1 FROM fm_v14.m00_outbox WHERE event_id=e)
     OR EXISTS(SELECT 1 FROM fm_v14.m00_audit_log WHERE trace_ref='issue26-rollback-trace') THEN
    RAISE EXCEPTION 'ISSUE26_EVENT_OUTBOX_AUDIT_ROLLBACK_FAILED';
  END IF;
END $$;

SELECT 'ISSUE26_PG16_OUTBOX_REGRESSION_PASS' AS result;
