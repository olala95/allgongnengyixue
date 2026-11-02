-- PREPARED / NOT_RUN. Disposable PG16 administrator only, after core_contracts.sql.
-- Does not claim activation/RLS/concurrency integration coverage.
\set ON_ERROR_STOP on
\encoding UTF8
BEGIN;
DO $$ BEGIN
 IF current_database() !~ '^fm_v14_synthetic_[a-z0-9_]+$' OR current_setting('server_version_num')::integer NOT BETWEEN 160000 AND 169999 THEN RAISE EXCEPTION 'Disposable PG16 required'; END IF;
END $$;
SELECT set_config('fm_v14.tenant_id','10000000-0000-4000-8000-000000000001',true);
INSERT INTO fm_v14.m07_catalog_releases(tenant_id,catalog_release_ref,source_provider_ref,source_version_ref,manifest_sha256,environment_scope,approval_status,valid_from,valid_until)
VALUES('10000000-0000-4000-8000-000000000001','SYN_PG_CAT','SYN_PROVIDER','SYN_V1',repeat('a',64),'SYNTHETIC_DEV_SANDBOX_ONLY','SYNTHETIC_TEST_FIXTURE','2026-11-02T00:00:00Z','2027-11-02T00:00:00Z');
INSERT INTO fm_v14.m07_food_nutrition_catalog(tenant_id,catalog_release_ref,food_code,food_version,food_name,food_state,edible_fraction,fodmap_level,source_ref,source_version_ref)
VALUES('10000000-0000-4000-8000-000000000001','SYN_PG_CAT','SYN_PG_FOOD',1,'Synthetic','RAW',0.8,'UNKNOWN','SYN_SOURCE','SYN_V1');
INSERT INTO fm_v14.m07_cooking_profiles(tenant_id,cooking_profile_ref,catalog_release_ref,food_code,food_version,method_code,yield_cooked_over_raw_edible,source_ref)
VALUES('10000000-0000-4000-8000-000000000001','SYN_PG_COOK','SYN_PG_CAT','SYN_PG_FOOD',1,'BOIL',2.5,'SYN_SOURCE');
DO $$ BEGIN
 BEGIN
  INSERT INTO fm_v14.m07_cook_retention_factors VALUES('10000000-0000-4000-8000-000000000001','SYN_PG_COOK','ENERGY',1.1,'SYN');
  RAISE EXCEPTION 'PG-001 rho > 1 accepted';
 EXCEPTION WHEN check_violation THEN NULL; END;
 BEGIN
  INSERT INTO fm_v14.m07_cook_retention_factors VALUES('10000000-0000-4000-8000-000000000001','SYN_PG_COOK','ENERGY','NaN'::numeric,'SYN');
  RAISE EXCEPTION 'PG-002 NaN accepted';
 EXCEPTION WHEN check_violation THEN NULL; END;
 BEGIN
  INSERT INTO fm_v14.m07_food_nutrients(tenant_id,catalog_release_ref,food_code,food_version,nutrient_code,unit,amount_per100g,data_state,source_ref)
  VALUES('10000000-0000-4000-8000-000000000001','SYN_PG_CAT','SYN_PG_FOOD',1,'ENERGY','kcal',0,'MISSING','SYN');
  RAISE EXCEPTION 'PG-003 missing as zero accepted';
 EXCEPTION WHEN check_violation THEN NULL; END;
 IF has_table_privilege('fm_v14_m07','fm_v14.m02_health_facts','INSERT') OR has_table_privilege('fm_v14_m09','fm_v14.m11_plan_versions','INSERT') THEN RAISE EXCEPTION 'PG-004 Owner write boundary failed'; END IF;
 IF has_table_privilege('fm_v14_m11','fm_v14.m17_professional_review_decisions','INSERT') OR has_table_privilege('fm_v14_m17','fm_v14.m11_plan_states','UPDATE') THEN RAISE EXCEPTION 'PG-005 review/plan authority mixed'; END IF;
 IF EXISTS(SELECT 1 FROM pg_class c JOIN pg_namespace n ON n.oid=c.relnamespace WHERE n.nspname='fm_v14' AND c.relkind='r' AND c.relname ~ '^m(07|09|11|17)_' AND (NOT c.relrowsecurity OR NOT c.relforcerowsecurity)) THEN RAISE EXCEPTION 'PG-006 missing FORCE RLS'; END IF;
 IF NOT EXISTS(SELECT 1 FROM pg_trigger WHERE tgname='m11_activation_receipt_guard' AND NOT tgisinternal) OR NOT EXISTS(SELECT 1 FROM pg_trigger WHERE tgname='m17_professional_guard' AND NOT tgisinternal) THEN RAISE EXCEPTION 'PG-007 workflow guard missing'; END IF;
END $$;
ROLLBACK;
\echo Prepared 7 database assertions completed and rolled back.
-- Separately required with authenticated M01/M02 fixtures: cross-subject FK/RLS,
-- eight-domain deferred trigger, state CAS, same-transaction receipt reuse rejection,
-- revocation/activation race, current professional credentials and K1 production.
