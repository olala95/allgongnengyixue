-- NOT_RUN until executed with psql against a NEW disposable PG16 database.
-- Run after core_contracts.sql. Administrator connection, all rows synthetic.
\set ON_ERROR_STOP on
\encoding UTF8
BEGIN;
DO $$ BEGIN
 IF current_database() !~ '^fm_v14_synthetic_[a-z0-9_]+$'
 OR current_setting('server_version_num')::integer NOT BETWEEN 160000 AND 169999 THEN
  RAISE EXCEPTION 'PG16 disposable synthetic database required'; END IF;
END $$;
SELECT set_config('fm_v14.tenant_id','10000000-0000-4000-8000-000000000001',true);
INSERT INTO fm_v14.m08_rule_releases(tenant_id,release_ref,release_version,baseline_release_ref,manifest_sha256,
 environment_scope,approval_status,valid_from,valid_until,created_by_actor_ref)
VALUES('10000000-0000-4000-8000-000000000001','SYNTHETIC-PG-M08',1,'ARCH-20261102-V1.4-CANDIDATE',repeat('a',64),
 'SYNTHETIC_DEV_SANDBOX_ONLY','SYNTHETIC_TEST_FIXTURE','2026-11-02T00:00:00Z','2027-11-02T00:00:00Z','SYNTHETIC-PUBLISHER');
DO $$ BEGIN
 BEGIN
  INSERT INTO fm_v14.m08_rule_releases SELECT tenant_id,'BAD-ENABLED',release_version,baseline_release_ref,manifest_sha256,
  engine_contract_version,environment_scope,approval_status,true,professional_approval_refs,signature_ref,valid_from,valid_until,created_at,created_by_actor_ref
  FROM fm_v14.m08_rule_releases WHERE release_ref='SYNTHETIC-PG-M08';
  RAISE EXCEPTION 'M08-PG-001 synthetic enabled unexpectedly accepted';
 EXCEPTION WHEN check_violation THEN NULL; END;
 BEGIN
  UPDATE fm_v14.m08_rule_releases SET manifest_sha256=repeat('b',64) WHERE release_ref='SYNTHETIC-PG-M08';
  RAISE EXCEPTION 'M08-PG-002 immutable release unexpectedly updated';
 EXCEPTION WHEN raise_exception THEN
  IF SQLERRM LIKE 'M08-PG-%' THEN RAISE; END IF;
 END;
END $$;
INSERT INTO fm_v14.m08_rule_registry VALUES
 ('10000000-0000-4000-8000-000000000001','SYNTHETIC-PG-M08','SYNTHETIC-RULE',1,'DSSI',ARRAY['SYNTHETIC-SOURCE'],'SYNTHETIC-SCHEMA',repeat('a',64));
DO $$ BEGIN
 BEGIN
  INSERT INTO fm_v14.m08_red_flag_rules(tenant_id,release_ref,rule_id,rule_version,signal_code,predicate)
  VALUES('10000000-0000-4000-8000-000000000001','SYNTHETIC-PG-M08','SYNTHETIC-RULE',1,'SYNTHETIC-SIGNAL','{}');
  RAISE EXCEPTION 'M08-PG-003 wrong rule subtype unexpectedly accepted';
 EXCEPTION WHEN foreign_key_violation THEN NULL; END;
 BEGIN
  INSERT INTO fm_v14.m08_dssi_rules(tenant_id,release_ref,rule_id,rule_version,drug_atc,drug_name,ingredient_code,route,formulation_scope,severity,required_roles)
  VALUES('10000000-0000-4000-8000-000000000001','SYNTHETIC-PG-M08','SYNTHETIC-RULE',1,'H03AA01','SYNTHETIC-DRUG','SYNTHETIC-INGREDIENT','ORAL','SYNTHETIC','MODERATE_WINDOW',ARRAY['CLINICAL_PHARMACIST']);
  RAISE EXCEPTION 'M08-PG-004 missing windows unexpectedly accepted';
 EXCEPTION WHEN check_violation THEN NULL; END;
END $$;
INSERT INTO fm_v14.m08_dssi_rules(tenant_id,release_ref,rule_id,rule_version,drug_atc,drug_name,ingredient_code,route,formulation_scope,severity,before_seconds,after_seconds,required_roles)
VALUES('10000000-0000-4000-8000-000000000001','SYNTHETIC-PG-M08','SYNTHETIC-RULE',1,'H03AA01','SYNTHETIC-DRUG','SYNTHETIC-INGREDIENT','ORAL','SYNTHETIC','MODERATE_WINDOW',14400,14400,ARRAY['CLINICAL_PHARMACIST']);
INSERT INTO fm_v14.m08_release_seals(tenant_id,release_ref,manifest_verification_receipt_ref)
VALUES('10000000-0000-4000-8000-000000000001','SYNTHETIC-PG-M08','SYNTHETIC-NOT-REAL-VERIFICATION');
DO $$ BEGIN
 BEGIN
  INSERT INTO fm_v14.m08_rule_registry VALUES
   ('10000000-0000-4000-8000-000000000001','SYNTHETIC-PG-M08','SYNTHETIC-NEW',1,'DSSI',ARRAY['SYNTHETIC'],'SYNTHETIC',repeat('a',64));
  RAISE EXCEPTION 'M08-PG-005 sealed release unexpectedly extended';
 EXCEPTION WHEN raise_exception THEN
  IF SQLERRM<>'M08_RELEASE_SEALED' THEN RAISE; END IF;
 END;
 IF EXISTS(SELECT 1 FROM pg_class c JOIN pg_namespace n ON n.oid=c.relnamespace
  WHERE n.nspname='fm_v14' AND c.relname LIKE 'm08_%' AND c.relkind='r' AND NOT(c.relrowsecurity AND c.relforcerowsecurity)) THEN
  RAISE EXCEPTION 'M08-PG-006 missing FORCE RLS'; END IF;
 IF has_table_privilege('fm_v14_m04','fm_v14.m08_rule_registry','INSERT')
 OR has_table_privilege('fm_v14_m08','fm_v14.m08_rule_registry','INSERT')
 OR has_table_privilege('fm_v14_m04','fm_v14.m08_eval_receipts','INSERT') THEN
  RAISE EXCEPTION 'M08-PG-007 runtime publication/write privilege'; END IF;
END $$;
SET LOCAL ROLE fm_v14_m04;
SELECT set_config('fm_v14.tenant_id','20000000-0000-4000-8000-000000000002',true);
DO $$ BEGIN
 IF EXISTS(SELECT 1 FROM fm_v14.m08_rule_releases WHERE release_ref='SYNTHETIC-PG-M08') THEN
  RAISE EXCEPTION 'M08-PG-008 cross-tenant leak'; END IF;
 BEGIN
  INSERT INTO fm_v14.m08_rule_registry VALUES
   ('10000000-0000-4000-8000-000000000001','SYNTHETIC-PG-M08','SYNTHETIC-FORBIDDEN',1,'DSSI',ARRAY['SYNTHETIC'],'SYNTHETIC',repeat('a',64));
  RAISE EXCEPTION 'M08-PG-009 M04 insert unexpectedly permitted';
 EXCEPTION WHEN insufficient_privilege THEN NULL; END;
END $$;
RESET ROLE;
ROLLBACK;
\echo M08-PG-001 through M08-PG-009 completed; rollback removed fixtures.
-- Additional mandatory integration scenarios: authenticated receipt/fact links across
-- subjects; transactional outbox rollback; concurrent seal/insert, revocation/read,
-- identical/different-payload idempotency; M17 and M11 adapters. Not implemented here.
