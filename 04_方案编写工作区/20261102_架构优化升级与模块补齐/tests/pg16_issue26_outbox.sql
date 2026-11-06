-- Issue #26 targeted synthetic PostgreSQL 16 regression.
-- Requires the complete canonical core_contracts.sql to have been applied first.
-- All fixtures are synthetic. The enclosing transaction is rolled back.
\set ON_ERROR_STOP on
\encoding UTF8
BEGIN;

DO $$
DECLARE
  v_columns integer;
  v_outbox_checks text;
  v_fact_checks text;
  v_field text;
  v_relation text;
  v_required_fact_fields text[] := ARRAY[
    'metric_code','ingestion_method','observation_granularity','fact_type',
    'aggregation_receipt_ref','lab_ref_low','lab_ref_high',
    'functional_opt_low','functional_opt_high','normalized_unit',
    'assay_method_code','structured_payload_json','source_tier',
    'tier2b_confirmation','source_check_state','effective_time_precision'
  ];
BEGIN
  IF current_database() !~ '^fm_v14_synthetic_[a-z0-9_]+$' THEN
    RAISE EXCEPTION 'PG-V16-I26-001 synthetic database name required';
  END IF;
  IF current_setting('server_version_num')::integer NOT BETWEEN 160000 AND 169999 THEN
    RAISE EXCEPTION 'PG-V16-I26-002 PostgreSQL 16 required';
  END IF;

  SELECT count(*) INTO v_columns
  FROM pg_attribute
  WHERE attrelid='fm_v14.m00_outbox'::regclass
    AND attnum>0 AND NOT attisdropped;
  IF v_columns<>16 THEN
    RAISE EXCEPTION 'PG-V16-I26-003 expected 16 Outbox columns, found %',v_columns;
  END IF;

  SELECT coalesce(string_agg(pg_get_constraintdef(oid),' '),'')
  INTO v_outbox_checks
  FROM pg_constraint
  WHERE conrelid='fm_v14.m00_outbox'::regclass AND contype='c';
  IF v_outbox_checks ~* '(metric_code|ingestion_method|observation_granularity|fact_type|aggregation_receipt_ref|lab_ref_low|lab_ref_high|functional_opt_low|functional_opt_high|normalized_unit|assay_method_code|structured_payload_json|source_tier|tier2b_confirmation|source_check_state|effective_time_precision)' THEN
    RAISE EXCEPTION 'PG-V16-I26-004 M02-only CHECK reference remains on M00 Outbox';
  END IF;

  SELECT coalesce(string_agg(pg_get_constraintdef(oid),' '),'')
  INTO v_fact_checks
  FROM pg_constraint
  WHERE conrelid='fm_v14.m02_health_facts'::regclass AND contype='c';
  FOREACH v_field IN ARRAY v_required_fact_fields LOOP
    IF position(lower(v_field) IN lower(v_fact_checks))=0 THEN
      RAISE EXCEPTION 'PG-V16-I26-005 M02 health-fact CHECK coverage missing field %',v_field;
    END IF;
  END LOOP;
  IF (SELECT count(*) FROM pg_constraint
      WHERE conrelid='fm_v14.m02_health_facts'::regclass AND contype='c')<12 THEN
    RAISE EXCEPTION 'PG-V16-I26-006 M02 health-fact CHECK constraints unexpectedly reduced';
  END IF;

  IF NOT has_table_privilege('fm_v14_m00','fm_v14.m00_outbox','SELECT')
     OR NOT has_table_privilege('fm_v14_m00','fm_v14.m00_outbox','INSERT')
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
     OR has_table_privilege('fm_v14_reader','fm_v14.m00_outbox','SELECT') THEN
    RAISE EXCEPTION 'PG-V16-I26-007/008 Outbox role privilege matrix changed';
  END IF;

  FOREACH v_relation IN ARRAY ARRAY[
    'm00_event_identity','m00_outbox','m00_outbox_default',
    'm00_inbox','m00_audit_log','m00_audit_log_default'
  ] LOOP
    IF NOT EXISTS(
      SELECT 1 FROM pg_class c
      WHERE c.oid=to_regclass('fm_v14.'||v_relation)
        AND c.relrowsecurity AND c.relforcerowsecurity
    ) THEN
      RAISE EXCEPTION 'PG-V16-I26-009 FORCE RLS missing on %',v_relation;
    END IF;
  END LOOP;
END $$;

-- Positive M02 preservation probe: the original health-fact CHECKs must still reject invalid values.
DO $$
DECLARE
  v_tenant uuid := '00000000-0000-4000-8000-000000000081';
  v_subject uuid := '00000000-0000-4000-8000-000000000082';
  v_fact uuid := '00000000-0000-4000-8000-000000000083';
  v_fact_version uuid := '00000000-0000-4000-8000-000000000084';
  v_decision uuid := '00000000-0000-4000-8000-000000000085';
  v_constraint text;
  v_rejected boolean := false;
BEGIN
  INSERT INTO fm_v14.m01_subjects(tenant_id,subject_person_id,subject_ref,subject_version)
  VALUES(v_tenant,v_subject,'issue26-m02-check-probe',1);

  INSERT INTO fm_v14.m02_fact_heads(tenant_id,subject_person_id,fact_id,current_version_no)
  VALUES(v_tenant,v_subject,v_fact,0);

  INSERT INTO fm_v14.m02_hfg_decisions(
    tenant_id,decision_id,subject_person_id,proposal_ref,idempotency_key,
    request_hash,outcome,submitted_by_actor_ref
  ) VALUES(
    v_tenant,v_decision,v_subject,
    '00000000-0000-4000-8000-000000000086',
    'issue26-m02-check-probe',repeat('a',64),'ACCEPTED','synthetic-qa'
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
      'UNKNOWN','NaN'::numeric,'mg/dL','synthetic-units-v1',
      v_decision,'synthetic.fact.v1',jsonb_build_object('record_kind','FACT')
    );
    RAISE EXCEPTION 'PG-V16-I26-025 M02 accepted a non-finite normalized_value';
  EXCEPTION WHEN check_violation THEN
    GET STACKED DIAGNOSTICS v_constraint = CONSTRAINT_NAME;
    IF v_constraint NOT LIKE 'm02_health_facts_check%' THEN
      RAISE EXCEPTION 'PG-V16-I26-026 expected M02 health-fact CHECK, got %',v_constraint;
    END IF;
    v_rejected := true;
  END;

  IF NOT v_rejected THEN
    RAISE EXCEPTION 'PG-V16-I26-027 M02 CHECK rejection was not observed';
  END IF;
END $$;

-- Positive insert: valid identity + Outbox event with scalar-only allowlisted payload.
SET LOCAL ROLE fm_v14_m00;
SELECT set_config('fm_v14.tenant_id','00000000-0000-4000-8000-000000000091',true);
DO $$
DECLARE
  v_tenant uuid := '00000000-0000-4000-8000-000000000091';
  v_event uuid := '00000000-0000-4000-8000-000000000092';
  v_aggregate uuid := '00000000-0000-4000-8000-000000000093';
  v_time timestamptz := clock_timestamp();
BEGIN
  INSERT INTO fm_v14.m00_event_identity(tenant_id,event_id,producer,payload_hash,occurred_at)
  VALUES(v_tenant,v_event,'SYNTHETIC_TEST',repeat('a',64),v_time);

  INSERT INTO fm_v14.m00_outbox(
    tenant_id,event_id,occurred_at,aggregate_ref,aggregate_version,
    event_type,schema_version,producer,aggregate_type,aggregate_id,
    sequence_no,trace_id,correlation_id,causation_id,payload
  ) VALUES(
    v_tenant,v_event,v_time,v_aggregate,1,
    'test.valid',1,'SYNTHETIC_TEST','test','synthetic-aggregate',
    1,'synthetic-trace',NULL,NULL,
    jsonb_build_object('object_ref','synthetic-aggregate','aggregate_version',1,'reason_code','TEST')
  );

  IF NOT EXISTS(
    SELECT 1 FROM fm_v14.m00_outbox
    WHERE tenant_id=v_tenant AND event_id=v_event
      AND jsonb_typeof(payload)='object'
      AND (payload-ARRAY['object_ref','aggregate_version','cancellation_epoch','reason_code'])='{}'::jsonb
      AND NOT jsonb_path_exists(payload,'$.* ? (@.type() == "object" || @.type() == "array")')
  ) THEN
    RAISE EXCEPTION 'PG-V16-I26-010 valid Outbox event not persisted';
  END IF;
END $$;

RESET ROLE;

-- Negative tests: every invalid case must be rejected by a CHECK or FK constraint.
DO $$
DECLARE
  v_tenant uuid := '00000000-0000-4000-8000-000000000091';
  v_aggregate uuid := '00000000-0000-4000-8000-000000000093';
  v_case record;
  v_event uuid;
  v_identity_time timestamptz;
  v_outbox_time timestamptz;
  v_valid_payload jsonb := jsonb_build_object(
    'object_ref','synthetic-aggregate','aggregate_version',1,'reason_code','TEST'
  );
BEGIN
  FOR v_case IN
    SELECT * FROM (VALUES
      ('event_type','INVALID_EVENT',1,1,1,'PENDING',v_valid_payload,true,false),
      ('aggregate_version','test.valid',1,1,0,'PENDING',v_valid_payload,true,false),
      ('schema_version','test.valid',0,1,1,'PENDING',v_valid_payload,true,false),
      ('sequence_no','test.valid',1,0,1,'PENDING',v_valid_payload,true,false),
      ('delivery_state','test.valid',1,1,1,'COMPLETED',v_valid_payload,true,false),
      ('payload_not_object','test.valid',1,1,1,'PENDING','[]'::jsonb,true,false),
      ('payload_extra_key','test.valid',1,1,1,'PENDING','{"unexpected":"x"}'::jsonb,true,false),
      ('payload_nested_object','test.valid',1,1,1,'PENDING','{"object_ref":{"id":"x"}}'::jsonb,true,false),
      ('payload_nested_array','test.valid',1,1,1,'PENDING','{"reason_code":["x"]}'::jsonb,true,false),
      ('foreign_key_missing_identity','test.valid',1,1,1,'PENDING',v_valid_payload,false,false),
      ('foreign_key_timestamp_mismatch','test.valid',1,1,1,'PENDING',v_valid_payload,true,true)
    ) AS cases(
      case_name,event_type,schema_version,sequence_no,aggregate_version,
      delivery_state,payload,create_identity,bad_timestamp
    )
  LOOP
    v_event:=gen_random_uuid();
    v_identity_time:=clock_timestamp();
    v_outbox_time:=CASE WHEN v_case.bad_timestamp
      THEN v_identity_time+interval '1 second' ELSE v_identity_time END;

    IF v_case.create_identity THEN
      INSERT INTO fm_v14.m00_event_identity(tenant_id,event_id,producer,payload_hash,occurred_at)
      VALUES(v_tenant,v_event,'SYNTHETIC_TEST',repeat('b',64),v_identity_time);
    END IF;

    BEGIN
      INSERT INTO fm_v14.m00_outbox(
        tenant_id,event_id,occurred_at,aggregate_ref,aggregate_version,
        event_type,schema_version,producer,aggregate_type,aggregate_id,
        sequence_no,trace_id,correlation_id,causation_id,payload,delivery_state
      ) VALUES(
        v_tenant,v_event,v_outbox_time,v_aggregate,v_case.aggregate_version,
        v_case.event_type,v_case.schema_version,'SYNTHETIC_TEST','test','synthetic-negative',
        v_case.sequence_no,'synthetic-trace',NULL,NULL,v_case.payload,v_case.delivery_state
      );
      RAISE EXCEPTION 'PG-V16-I26-011 invalid Outbox case unexpectedly accepted: %',v_case.case_name;
    EXCEPTION
      WHEN check_violation OR foreign_key_violation THEN
        NULL;
    END;
  END LOOP;
END $$;

-- Idempotency: duplicate event identity, Outbox primary key and Inbox consumer key must fail.
SET LOCAL ROLE fm_v14_m00;
SELECT set_config('fm_v14.tenant_id','00000000-0000-4000-8000-000000000091',true);
DO $$
DECLARE
  v_tenant uuid := '00000000-0000-4000-8000-000000000091';
  v_event uuid := '00000000-0000-4000-8000-000000000092';
  v_aggregate uuid := '00000000-0000-4000-8000-000000000093';
  v_time timestamptz;
  v_hash text;
  v_affected integer;
BEGIN
  SELECT occurred_at,payload_hash INTO v_time,v_hash
  FROM fm_v14.m00_event_identity
  WHERE tenant_id=v_tenant AND event_id=v_event;
  IF NOT FOUND THEN RAISE EXCEPTION 'PG-V16-I26-012 positive event fixture missing'; END IF;

  BEGIN
    INSERT INTO fm_v14.m00_event_identity(tenant_id,event_id,producer,payload_hash,occurred_at)
    VALUES(v_tenant,v_event,'SYNTHETIC_TEST',v_hash,v_time);
    RAISE EXCEPTION 'PG-V16-I26-013 duplicate event identity unexpectedly accepted';
  EXCEPTION WHEN unique_violation THEN NULL;
  END;

  BEGIN
    INSERT INTO fm_v14.m00_outbox(
      tenant_id,event_id,occurred_at,aggregate_ref,aggregate_version,
      event_type,schema_version,producer,aggregate_type,aggregate_id,
      sequence_no,trace_id,payload
    ) VALUES(
      v_tenant,v_event,v_time,v_aggregate,1,'test.valid',1,
      'SYNTHETIC_TEST','test','synthetic-aggregate',1,'synthetic-trace',
      jsonb_build_object('object_ref','synthetic-aggregate','aggregate_version',1,'reason_code','TEST')
    );
    RAISE EXCEPTION 'PG-V16-I26-014 duplicate Outbox primary key unexpectedly accepted';
  EXCEPTION WHEN unique_violation THEN NULL;
  END;

  INSERT INTO fm_v14.m00_inbox(tenant_id,consumer,event_id,payload_hash,receipt_ref)
  VALUES(v_tenant,'issue26-regression',v_event,v_hash,'synthetic-receipt-1');
  BEGIN
    INSERT INTO fm_v14.m00_inbox(tenant_id,consumer,event_id,payload_hash,receipt_ref)
    VALUES(v_tenant,'issue26-regression',v_event,v_hash,'synthetic-receipt-2');
    RAISE EXCEPTION 'PG-V16-I26-015 duplicate Inbox consumer key unexpectedly accepted';
  EXCEPTION WHEN unique_violation THEN NULL;
  END;

  -- ON CONFLICT DO NOTHING is the idempotent retry path for all three keys.
  INSERT INTO fm_v14.m00_event_identity(tenant_id,event_id,producer,payload_hash,occurred_at)
  VALUES(v_tenant,v_event,'SYNTHETIC_TEST',v_hash,v_time) ON CONFLICT DO NOTHING;
  GET DIAGNOSTICS v_affected=ROW_COUNT;
  IF v_affected<>0 THEN RAISE EXCEPTION 'PG-V16-I26-020 event identity retry inserted duplicate'; END IF;

  INSERT INTO fm_v14.m00_outbox(
    tenant_id,event_id,occurred_at,aggregate_ref,aggregate_version,
    event_type,schema_version,producer,aggregate_type,aggregate_id,sequence_no,trace_id,payload
  ) VALUES(
    v_tenant,v_event,v_time,v_aggregate,1,'test.valid',1,
    'SYNTHETIC_TEST','test','synthetic-aggregate',1,'synthetic-trace',
    jsonb_build_object('object_ref','synthetic-aggregate','aggregate_version',1,'reason_code','TEST')
  ) ON CONFLICT DO NOTHING;
  GET DIAGNOSTICS v_affected=ROW_COUNT;
  IF v_affected<>0 THEN RAISE EXCEPTION 'PG-V16-I26-021 Outbox retry inserted duplicate'; END IF;

  INSERT INTO fm_v14.m00_inbox(tenant_id,consumer,event_id,payload_hash,receipt_ref)
  VALUES(v_tenant,'issue26-regression',v_event,v_hash,'synthetic-receipt-retry') ON CONFLICT DO NOTHING;
  GET DIAGNOSTICS v_affected=ROW_COUNT;
  IF v_affected<>0 THEN RAISE EXCEPTION 'PG-V16-I26-022 Inbox retry inserted duplicate'; END IF;

END $$;

RESET ROLE;

-- Transaction atomicity: a rejected event must not leave an identity, Outbox or audit row.
DO $$
DECLARE
  v_tenant uuid := '00000000-0000-4000-8000-000000000091';
  v_before_identity bigint;
  v_before_outbox bigint;
  v_before_audit bigint;
  v_after_identity bigint;
  v_after_outbox bigint;
  v_after_audit bigint;
BEGIN
  PERFORM set_config('fm_v14.tenant_id',v_tenant::text,true);
  PERFORM set_config('fm_v14.actor_ref','synthetic-actor',true);
  PERFORM set_config('fm_v14.trace_id','synthetic-trace',true);

  SELECT count(*) INTO v_before_identity FROM fm_v14.m00_event_identity WHERE tenant_id=v_tenant;
  SELECT count(*) INTO v_before_outbox FROM fm_v14.m00_outbox WHERE tenant_id=v_tenant;
  SELECT count(*) INTO v_before_audit FROM fm_v14.m00_audit_log WHERE tenant_id=v_tenant;

  BEGIN
    PERFORM fm_v14.emit_local_event(
      v_tenant,'00000000-0000-4000-8000-000000000094',1,
      'SYNTHETIC_TEST','test','INVALID_EVENT','TEST'
    );
    RAISE EXCEPTION 'PG-V16-I26-016 invalid event unexpectedly emitted';
  EXCEPTION WHEN check_violation THEN NULL;
  END;

  SELECT count(*) INTO v_after_identity FROM fm_v14.m00_event_identity WHERE tenant_id=v_tenant;
  SELECT count(*) INTO v_after_outbox FROM fm_v14.m00_outbox WHERE tenant_id=v_tenant;
  SELECT count(*) INTO v_after_audit FROM fm_v14.m00_audit_log WHERE tenant_id=v_tenant;
  IF v_after_identity<>v_before_identity OR v_after_outbox<>v_before_outbox OR v_after_audit<>v_before_audit THEN
    RAISE EXCEPTION 'PG-V16-I26-017 rejected event left partial identity/Outbox/audit rows';
  END IF;
END $$;

-- A successful M02 event rolled back by its caller must leave no partial rows.
SELECT set_config('fm_v14.tenant_id','00000000-0000-4000-8000-000000000091',true);
SELECT set_config('fm_v14.actor_ref','synthetic-actor',true);
SELECT set_config('fm_v14.trace_id','issue26-successful-rollback',true);
SAVEPOINT issue26_successful_emit_rollback;
SET LOCAL ROLE fm_v14_m02;
SELECT fm_v14.emit_local_event(
  '00000000-0000-4000-8000-000000000091',
  '00000000-0000-4000-8000-000000000095',
  1,'SYNTHETIC_TEST','test','test.valid','TEST'
) AS rollback_event_id \gset
ROLLBACK TO SAVEPOINT issue26_successful_emit_rollback;
RELEASE SAVEPOINT issue26_successful_emit_rollback;
RESET ROLE;
SELECT set_config('fm_v14.test.rollback_event_id', :'rollback_event_id', true);
DO $$
DECLARE e uuid:=current_setting('fm_v14.test.rollback_event_id')::uuid;
BEGIN
  IF EXISTS(SELECT 1 FROM fm_v14.m00_event_identity
            WHERE tenant_id='00000000-0000-4000-8000-000000000091' AND event_id=e)
     OR EXISTS(SELECT 1 FROM fm_v14.m00_outbox
            WHERE tenant_id='00000000-0000-4000-8000-000000000091' AND event_id=e)
     OR EXISTS(SELECT 1 FROM fm_v14.m00_audit_log
            WHERE tenant_id='00000000-0000-4000-8000-000000000091'
              AND trace_ref='issue26-successful-rollback') THEN
    RAISE EXCEPTION 'PG-V16-I26-023 successful event rollback left partial identity/Outbox/audit rows';
  END IF;
END $$;

-- M00 runtime role can read its tenant only; cross-tenant rows remain invisible.
SET LOCAL ROLE fm_v14_m00;
SELECT set_config('fm_v14.tenant_id','00000000-0000-4000-8000-000000000091',true);
DO $$
BEGIN
  IF NOT EXISTS(
    SELECT 1 FROM fm_v14.m00_outbox
    WHERE tenant_id='00000000-0000-4000-8000-000000000091'
      AND event_id='00000000-0000-4000-8000-000000000092'
  ) THEN RAISE EXCEPTION 'PG-V16-I26-018 M00 cannot read own tenant Outbox row'; END IF;
END $$;
SELECT set_config('fm_v14.tenant_id','00000000-0000-4000-8000-000000000095',true);
DO $$
BEGIN
  IF EXISTS(
    SELECT 1 FROM fm_v14.m00_outbox
    WHERE tenant_id='00000000-0000-4000-8000-000000000091'
      AND event_id='00000000-0000-4000-8000-000000000092'
  ) THEN RAISE EXCEPTION 'PG-V16-I26-019 M00 cross-tenant Outbox leak'; END IF;
END $$;
SELECT set_config('fm_v14.tenant_id','00000000-0000-4000-8000-000000000095',true);
DO $$
BEGIN
  BEGIN
    INSERT INTO fm_v14.m00_event_identity(tenant_id,event_id,producer,payload_hash,occurred_at)
    VALUES('00000000-0000-4000-8000-000000000091',gen_random_uuid(),
           'SYNTHETIC_TEST',repeat('f',64),clock_timestamp());
    RAISE EXCEPTION 'PG-V16-I26-024 cross-tenant event identity insert unexpectedly accepted';
  EXCEPTION WHEN insufficient_privilege THEN NULL;
  END;
END $$;
RESET ROLE;

ROLLBACK;
SELECT 'PG16_ISSUE_26_OUTBOX_REGRESSION_PASS: structural, role/RLS, positive, negative, idempotency and transaction assertions completed' AS result;
