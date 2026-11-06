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
  IF n <> 8 THEN RAISE EXCEPTION 'I26: expected 8 Outbox CHECK constraints (5 column-level + 3 payload-level), got %',n; END IF;

  IF EXISTS (
    SELECT 1 FROM pg_constraint
    WHERE conrelid='fm_v14.m02_health_facts'::regclass AND contype='c'
    GROUP BY conrelid HAVING count(*) < 12
  ) THEN RAISE EXCEPTION 'I26: M02 health-fact CHECK constraints missing'; END IF;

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

  IF NOT EXISTS (
    SELECT 1 FROM pg_class
    WHERE oid='fm_v14.m00_outbox'::regclass AND relrowsecurity AND relforcerowsecurity
  ) OR NOT EXISTS (
    SELECT 1 FROM pg_class
    WHERE oid='fm_v14.m00_outbox_default'::regclass AND relrowsecurity AND relforcerowsecurity
  ) THEN RAISE EXCEPTION 'I26: Outbox parent/default partition FORCE RLS missing'; END IF;

  IF EXISTS (
    SELECT 1 FROM pg_roles WHERE rolname IN ('fm_v14_m00','fm_v14_m02')
      AND (rolsuper OR rolbypassrls OR rolcanlogin)
  ) THEN RAISE EXCEPTION 'I26: unsafe M00/M02 role attributes'; END IF;

  IF NOT has_table_privilege('fm_v14_m00','fm_v14.m00_outbox','INSERT')
     OR NOT has_table_privilege('fm_v14_m00','fm_v14.m00_outbox','SELECT')
     OR NOT has_table_privilege('fm_v14_m02','fm_v14.m00_outbox','INSERT')
     OR has_table_privilege('fm_v14_m02','fm_v14.m00_outbox','UPDATE')
     OR has_table_privilege('fm_v14_m00','fm_v14.m02_health_facts','SELECT')
     OR NOT has_table_privilege('fm_v14_m02','fm_v14.m02_health_facts','INSERT')
  THEN RAISE EXCEPTION 'I26: M00/M02 least-privilege matrix mismatch'; END IF;
END $$;

CREATE FUNCTION fm_v14.i26_assert_outbox_rejected(
  p_label text, p_aggregate_version bigint, p_event_type text,
  p_schema_version integer, p_sequence_no bigint, p_payload jsonb,
  p_missing_identity boolean DEFAULT false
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
      payload
    ) VALUES(
      fm_v14.ctx_tenant(),e,tm,'00000000-0000-4000-8000-000000000099',
      p_aggregate_version,p_event_type,p_schema_version,'I26_TEST','i26',
      'i26-object',p_sequence_no,'i26-trace',p_payload
    );
  EXCEPTION WHEN check_violation OR foreign_key_violation THEN
    rejected := true;
  END;
  IF NOT rejected THEN RAISE EXCEPTION 'I26 expected Outbox rejection: %',p_label; END IF;
END $$;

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

DO $i26_assertions$
DECLARE
  e uuid := current_setting('fm_v14.i26_event_id')::uuid;
  before_identity bigint;
  before_outbox bigint;
  before_audit bigint;
  failed boolean := false;
BEGIN
  IF (SELECT count(*) FROM fm_v14.m00_event_identity WHERE event_id=e)<>1
     OR (SELECT count(*) FROM fm_v14.m00_outbox WHERE event_id=e)<>1
     OR (SELECT count(*) FROM fm_v14.m00_audit_log WHERE object_ref='00000000-0000-4000-8000-000000000099')<1
  THEN RAISE EXCEPTION 'I26 positive M02 event/Outbox/Audit atomic append failed'; END IF;

  INSERT INTO fm_v14.m00_inbox(tenant_id,consumer,event_id,payload_hash,receipt_ref)
  VALUES(fm_v14.ctx_tenant(),'i26-consumer',e,repeat('b',64),'i26-receipt-1')
  ON CONFLICT(tenant_id,consumer,event_id) DO NOTHING;
  INSERT INTO fm_v14.m00_inbox(tenant_id,consumer,event_id,payload_hash,receipt_ref)
  VALUES(fm_v14.ctx_tenant(),'i26-consumer',e,repeat('b',64),'i26-receipt-duplicate')
  ON CONFLICT(tenant_id,consumer,event_id) DO NOTHING;
  IF (SELECT count(*) FROM fm_v14.m00_inbox WHERE event_id=e AND consumer='i26-consumer')<>1
  THEN RAISE EXCEPTION 'I26 inbox duplicate delivery was not idempotent'; END IF;

  PERFORM fm_v14.i26_assert_outbox_rejected('aggregate_version',0,'m00.i26.valid',1,1,
    '{"object_ref":"x","aggregate_version":1,"reason_code":"I26"}'::jsonb);
  PERFORM fm_v14.i26_assert_outbox_rejected('event_type',1,'X',1,1,
    '{"object_ref":"x","aggregate_version":1,"reason_code":"I26"}'::jsonb);
  PERFORM fm_v14.i26_assert_outbox_rejected('schema_version',1,'m00.i26.valid',0,1,
    '{"object_ref":"x","aggregate_version":1,"reason_code":"I26"}'::jsonb);
  PERFORM fm_v14.i26_assert_outbox_rejected('sequence_no',1,'m00.i26.valid',1,0,
    '{"object_ref":"x","aggregate_version":1,"reason_code":"I26"}'::jsonb);
  PERFORM fm_v14.i26_assert_outbox_rejected('payload_not_object',1,'m00.i26.valid',1,1,'[]'::jsonb);
  PERFORM fm_v14.i26_assert_outbox_rejected('payload_extra_key',1,'m00.i26.valid',1,1,
    '{"object_ref":"x","aggregate_version":1,"reason_code":"I26","extra":"x"}'::jsonb);
  PERFORM fm_v14.i26_assert_outbox_rejected('payload_nested_object',1,'m00.i26.valid',1,1,
    '{"object_ref":{"nested":"x"},"aggregate_version":1,"reason_code":"I26"}'::jsonb);
  PERFORM fm_v14.i26_assert_outbox_rejected('payload_nested_array',1,'m00.i26.valid',1,1,
    '{"object_ref":["x"],"aggregate_version":1,"reason_code":"I26"}'::jsonb);
  PERFORM fm_v14.i26_assert_outbox_rejected('event_identity_fk',1,'m00.i26.valid',1,1,
    '{"object_ref":"x","aggregate_version":1,"reason_code":"I26"}'::jsonb,true);

  SELECT count(*) INTO before_identity FROM fm_v14.m00_event_identity;
  SELECT count(*) INTO before_outbox FROM fm_v14.m00_outbox;
  SELECT count(*) INTO before_audit FROM fm_v14.m00_audit_log;
  BEGIN
    PERFORM fm_v14.emit_local_event(
      fm_v14.ctx_tenant(),'00000000-0000-4000-8000-000000000098',1,
      'I26_TEST','issue26','m00.issue26.rollback','ISSUE26_ROLLBACK'
    );
  EXCEPTION WHEN raise_exception THEN failed := true;
  END;
  IF NOT failed THEN RAISE EXCEPTION 'I26 rollback injection did not fail'; END IF;
  IF (SELECT count(*) FROM fm_v14.m00_event_identity)<>before_identity
     OR (SELECT count(*) FROM fm_v14.m00_outbox)<>before_outbox
     OR (SELECT count(*) FROM fm_v14.m00_audit_log)<>before_audit
  THEN RAISE EXCEPTION 'I26 event/Outbox/Audit partial transaction persisted'; END IF;
END $i26_assertions$;

RESET ROLE;
ROLLBACK;
SELECT 'Issue #26 Outbox positive/negative/role/RLS/idempotency/rollback assertions completed' AS result;
