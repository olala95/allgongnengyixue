"""Isolated candidate DDL extension; no connection or existing production migration."""
from pathlib import Path
import json,sys,re
B=Path(__file__).resolve().parent;SS=B.parents[1]/'00_权威合同_SingleSource';sys.path.insert(0,str(SS))
from m07_m09_m11_m17_reference import PLAN_EDGES,REVIEW_EDGES
sql=r'''
-- BEGIN M07 M09 M11 M17 CANDIDATE 1.0
-- New fm_v14_synthetic_* DB guard inherited. User-authorized Owner table additions.
DO $$ DECLARE r text; BEGIN
 FOREACH r IN ARRAY ARRAY['fm_v14_m07','fm_v14_m07_publisher','fm_v14_m09','fm_v14_m11','fm_v14_m17'] LOOP
  IF NOT EXISTS(SELECT 1 FROM pg_roles WHERE rolname=r) THEN
   EXECUTE format('CREATE ROLE %I NOLOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT NOBYPASSRLS',r);
  ELSIF EXISTS(SELECT 1 FROM pg_roles WHERE rolname=r AND (rolsuper OR rolbypassrls OR rolcanlogin OR rolcreatedb OR rolcreaterole)) THEN
   RAISE EXCEPTION 'Unsafe candidate role: %',r; END IF;
 END LOOP;
END $$;
GRANT USAGE ON SCHEMA fm_v14 TO fm_v14_m07,fm_v14_m07_publisher,fm_v14_m09,fm_v14_m11,fm_v14_m17;
GRANT EXECUTE ON FUNCTION fm_v14.ctx_tenant(),fm_v14.ctx_subject(),fm_v14.ctx_actor(),fm_v14.ctx_purpose(),fm_v14.has_scope(uuid,uuid,text)
 TO fm_v14_m07,fm_v14_m07_publisher,fm_v14_m09,fm_v14_m11,fm_v14_m17;
GRANT SELECT ON fm_v14.m01_consents,fm_v14.m01_authorization_barriers TO fm_v14_m07,fm_v14_m09,fm_v14_m11,fm_v14_m17;

CREATE TABLE fm_v14.m07_catalog_releases (
 tenant_id uuid NOT NULL, catalog_release_ref text NOT NULL, source_provider_ref text NOT NULL, source_version_ref text NOT NULL,
 manifest_sha256 text NOT NULL CHECK(manifest_sha256~'^[0-9a-f]{64}$'),
 environment_scope text NOT NULL CHECK(environment_scope IN ('PRODUCTION','SYNTHETIC_DEV_SANDBOX_ONLY')),
 approval_status text NOT NULL CHECK(approval_status IN ('PROPOSED','APPROVED','SYNTHETIC_TEST_FIXTURE')),
 enabled boolean NOT NULL DEFAULT false, approval_refs text[] NOT NULL DEFAULT '{}',
 valid_from timestamptz NOT NULL, valid_until timestamptz NOT NULL,
 PRIMARY KEY(tenant_id,catalog_release_ref),CHECK(valid_until>valid_from),
 CHECK(environment_scope<>'SYNTHETIC_DEV_SANDBOX_ONLY' OR (approval_status='SYNTHETIC_TEST_FIXTURE' AND NOT enabled)),
 CHECK(NOT enabled OR (environment_scope='PRODUCTION' AND approval_status='APPROVED' AND cardinality(approval_refs)>0))
);
CREATE TABLE fm_v14.m07_food_nutrition_catalog (
 tenant_id uuid NOT NULL, catalog_release_ref text NOT NULL, food_code text NOT NULL, food_version bigint NOT NULL CHECK(food_version>0),
 food_name text NOT NULL, food_state text NOT NULL CHECK(food_state IN ('RAW','COOKED')),
 composition_basis text NOT NULL DEFAULT 'PER_100G_EDIBLE' CHECK(composition_basis='PER_100G_EDIBLE'),
 edible_fraction numeric(20,12) NOT NULL CHECK(edible_fraction>0 AND edible_fraction<=1),
 purine_mg_per100g numeric(38,12) CHECK(purine_mg_per100g>=0), oxalate_mg_per100g numeric(38,12) CHECK(oxalate_mg_per100g>=0),
 fodmap_level text NOT NULL CHECK(fodmap_level IN ('LOW','MEDIUM','HIGH','DOSE_DEPENDENT','UNKNOWN')), fodmap_serving_g numeric(38,12) CHECK(fodmap_serving_g>0),
 gi_glucose100 numeric(38,12) CHECK(gi_glucose100>=0), available_carbohydrate_g_per100g numeric(38,12) CHECK(available_carbohydrate_g_per100g>=0),
 gl_per100g numeric(38,12) CHECK(gl_per100g>=0), phytochemical_tags text[] NOT NULL DEFAULT '{}', allergen_codes text[] NOT NULL DEFAULT '{}',food_group_tags text[] NOT NULL DEFAULT '{}',
 source_ref text NOT NULL, source_version_ref text NOT NULL,
 PRIMARY KEY(tenant_id,catalog_release_ref,food_code,food_version), FOREIGN KEY(tenant_id,catalog_release_ref) REFERENCES fm_v14.m07_catalog_releases,
 CHECK(fodmap_level NOT IN ('LOW','MEDIUM','HIGH') OR fodmap_serving_g IS NOT NULL),
 CHECK(gl_per100g IS NULL OR (gi_glucose100 IS NOT NULL AND available_carbohydrate_g_per100g IS NOT NULL))
);
CREATE TABLE fm_v14.m07_food_nutrients (
 tenant_id uuid NOT NULL,catalog_release_ref text NOT NULL,food_code text NOT NULL,food_version bigint NOT NULL,
 nutrient_code text NOT NULL,unit text NOT NULL,amount_per100g numeric(38,12) CHECK(amount_per100g>=0),
 lower_estimate numeric(38,12),upper_estimate numeric(38,12),data_state text NOT NULL CHECK(data_state IN ('MEASURED','ESTIMATED','MISSING')),
 missing_reason text,source_ref text NOT NULL,
 PRIMARY KEY(tenant_id,catalog_release_ref,food_code,food_version,nutrient_code),
 FOREIGN KEY(tenant_id,catalog_release_ref,food_code,food_version) REFERENCES fm_v14.m07_food_nutrition_catalog,
 CHECK((data_state='MISSING')=(amount_per100g IS NULL)),CHECK((amount_per100g IS NULL)=(missing_reason IS NOT NULL)),CHECK(amount_per100g IS NOT NULL OR (lower_estimate IS NULL AND upper_estimate IS NULL)),
 CHECK(lower_estimate IS NULL OR (lower_estimate>=0 AND lower_estimate<=amount_per100g)),CHECK(upper_estimate IS NULL OR upper_estimate>=amount_per100g)
);
CREATE TABLE fm_v14.m07_cooking_profiles (
 tenant_id uuid NOT NULL,cooking_profile_ref text NOT NULL,catalog_release_ref text NOT NULL,food_code text NOT NULL,food_version bigint NOT NULL,
 method_code text NOT NULL,yield_cooked_over_raw_edible numeric(38,12) NOT NULL CHECK(yield_cooked_over_raw_edible>0),
 retention_basis text NOT NULL DEFAULT 'TRUE_TOTAL_AMOUNT_LOSS_ONLY' CHECK(retention_basis='TRUE_TOTAL_AMOUNT_LOSS_ONLY'),source_ref text NOT NULL,
 PRIMARY KEY(tenant_id,cooking_profile_ref),FOREIGN KEY(tenant_id,catalog_release_ref,food_code,food_version) REFERENCES fm_v14.m07_food_nutrition_catalog
);
CREATE TABLE fm_v14.m07_cook_retention_factors (
 tenant_id uuid NOT NULL,cooking_profile_ref text NOT NULL,nutrient_code text NOT NULL,rho_cook numeric(20,12) NOT NULL CHECK(rho_cook>=0 AND rho_cook<=1),source_ref text NOT NULL,
 PRIMARY KEY(tenant_id,cooking_profile_ref,nutrient_code),FOREIGN KEY(tenant_id,cooking_profile_ref) REFERENCES fm_v14.m07_cooking_profiles
);
CREATE TABLE fm_v14.m07_calculation_receipts (
 tenant_id uuid NOT NULL,subject_person_id uuid NOT NULL,receipt_ref uuid NOT NULL,operator_code text NOT NULL,operator_release_ref text NOT NULL,
 idempotency_key text NOT NULL,input_sha256 text NOT NULL CHECK(input_sha256~'^[0-9a-f]{64}$'),output_sha256 text NOT NULL CHECK(output_sha256~'^[0-9a-f]{64}$'),
 unit_dictionary_release_ref text NOT NULL,rounding_policy_ref text NOT NULL,purpose text NOT NULL,
 status text NOT NULL CHECK(status IN ('PASS','WAIT_INPUT','WAIT_RULE','NOT_APPLICABLE','FAIL')),
 result_value numeric(38,12),result_unit text NOT NULL,reason_code text,output_schema_ref text NOT NULL,output_payload jsonb NOT NULL CHECK(jsonb_typeof(output_payload)='object'),
 created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 PRIMARY KEY(tenant_id,receipt_ref),UNIQUE(tenant_id,receipt_ref,subject_person_id),UNIQUE(tenant_id,subject_person_id,idempotency_key),
 FOREIGN KEY(tenant_id,subject_person_id) REFERENCES fm_v14.m01_subjects,
 CHECK(status='PASS' OR result_value IS NULL)
);
CREATE TABLE fm_v14.m07_calculation_fact_inputs (
 tenant_id uuid NOT NULL,subject_person_id uuid NOT NULL,receipt_ref uuid NOT NULL,fact_version_id uuid NOT NULL,
 PRIMARY KEY(tenant_id,receipt_ref,fact_version_id),
 FOREIGN KEY(tenant_id,receipt_ref,subject_person_id) REFERENCES fm_v14.m07_calculation_receipts(tenant_id,receipt_ref,subject_person_id),
 FOREIGN KEY(tenant_id,fact_version_id,subject_person_id) REFERENCES fm_v14.m02_health_facts(tenant_id,fact_version_id,subject_person_id)
);
CREATE TABLE fm_v14.m09_solver_requests (
 tenant_id uuid NOT NULL,subject_person_id uuid NOT NULL,request_ref uuid NOT NULL,task_plan_version_ref text NOT NULL,candidate_plan_ref text NOT NULL,
 m07_target_receipt_ref uuid NOT NULL,m08_rule_eval_receipt_ref text NOT NULL,safety_constraint_sha256 text NOT NULL CHECK(safety_constraint_sha256~'^[0-9a-f]{64}$'),
 request_sha256 text NOT NULL CHECK(request_sha256~'^[0-9a-f]{64}$'),catalog_release_ref text NOT NULL,solver_profile_ref text NOT NULL,
 backend text NOT NULL CHECK(backend IN ('MILP','CP_SAT','EXHAUSTIVE_SYNTHETIC_ONLY')),require_iis boolean NOT NULL,
 max_wall_time_ms integer NOT NULL CHECK(max_wall_time_ms BETWEEN 1 AND 60000),deterministic_seed bigint NOT NULL CHECK(deterministic_seed>=0),
 budget_minor bigint NOT NULL CHECK(budget_minor>=0),currency text NOT NULL,request_schema_ref text NOT NULL,request_payload jsonb NOT NULL CHECK(jsonb_typeof(request_payload)='object'),
 authorization_epoch bigint NOT NULL CHECK(authorization_epoch>0),as_of timestamptz NOT NULL,dependency_valid_until timestamptz NOT NULL,
 PRIMARY KEY(tenant_id,request_ref),UNIQUE(tenant_id,request_ref,subject_person_id),
 FOREIGN KEY(tenant_id,subject_person_id) REFERENCES fm_v14.m01_subjects,
 FOREIGN KEY(tenant_id,m07_target_receipt_ref,subject_person_id) REFERENCES fm_v14.m07_calculation_receipts(tenant_id,receipt_ref,subject_person_id),
 FOREIGN KEY(tenant_id,m08_rule_eval_receipt_ref,subject_person_id) REFERENCES fm_v14.m08_eval_receipts(tenant_id,rule_eval_receipt_ref,subject_person_id),
 FOREIGN KEY(tenant_id,catalog_release_ref) REFERENCES fm_v14.m07_catalog_releases,
 CHECK(NOT require_iis OR backend='MILP'),CHECK(dependency_valid_until>as_of)
);
CREATE TABLE fm_v14.m09_solver_constraints (
 tenant_id uuid NOT NULL,subject_person_id uuid NOT NULL,request_ref uuid NOT NULL,constraint_id text NOT NULL,constraint_kind text NOT NULL,
 owner_module text NOT NULL,hard boolean NOT NULL,source_receipt_ref text NOT NULL,body_schema_ref text NOT NULL,body jsonb NOT NULL CHECK(jsonb_typeof(body)='object'),
 PRIMARY KEY(tenant_id,request_ref,constraint_id),FOREIGN KEY(tenant_id,request_ref,subject_person_id) REFERENCES fm_v14.m09_solver_requests(tenant_id,request_ref,subject_person_id),
 CHECK(owner_module<>'M08' OR hard)
);
CREATE TABLE fm_v14.m09_solver_solutions (
 tenant_id uuid NOT NULL,subject_person_id uuid NOT NULL,solution_ref uuid NOT NULL,request_ref uuid NOT NULL,
 model_sha256 text NOT NULL CHECK(model_sha256~'^[0-9a-f]{64}$'),solution_sha256 text NOT NULL CHECK(solution_sha256~'^[0-9a-f]{64}$'),
 backend_status text NOT NULL,status text NOT NULL CHECK(status IN ('OPTIMAL_CANDIDATE','FEASIBLE_CANDIDATE','INFEASIBLE','UNKNOWN','WAIT_EXTENSION','WAIT_INPUT')),
 cost_minor numeric(38,12),objective_policy_ref text NOT NULL,soft_deviations jsonb NOT NULL DEFAULT '{}' CHECK(jsonb_typeof(soft_deviations)='object'),
 hard_constraints_relaxed boolean NOT NULL DEFAULT false CHECK(NOT hard_constraints_relaxed),reason_code text,created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 PRIMARY KEY(tenant_id,solution_ref),UNIQUE(tenant_id,solution_ref,subject_person_id),UNIQUE(tenant_id,solution_ref,solution_sha256,subject_person_id),
 FOREIGN KEY(tenant_id,request_ref,subject_person_id) REFERENCES fm_v14.m09_solver_requests(tenant_id,request_ref,subject_person_id)
);
CREATE TABLE fm_v14.m09_solution_lines (
 tenant_id uuid NOT NULL,subject_person_id uuid NOT NULL,solution_ref uuid NOT NULL,line_ref text NOT NULL,slot_ref text NOT NULL,meal_ref text NOT NULL,day_index integer NOT NULL CHECK(day_index BETWEEN 1 AND 14),
 catalog_release_ref text NOT NULL,food_code text NOT NULL,food_version bigint NOT NULL,batch_ref text NOT NULL,cooking_profile_ref text NOT NULL,
 raw_edible_g numeric(38,12) NOT NULL CHECK(raw_edible_g>0),cooked_edible_g numeric(38,12) NOT NULL CHECK(cooked_edible_g>=0),gross_purchase_g numeric(38,12) NOT NULL CHECK(gross_purchase_g>=raw_edible_g),
 gram_step integer NOT NULL CHECK(gram_step IN (5,10)),
 PRIMARY KEY(tenant_id,solution_ref,line_ref),FOREIGN KEY(tenant_id,solution_ref,subject_person_id) REFERENCES fm_v14.m09_solver_solutions(tenant_id,solution_ref,subject_person_id),
 FOREIGN KEY(tenant_id,catalog_release_ref,food_code,food_version) REFERENCES fm_v14.m07_food_nutrition_catalog,
 FOREIGN KEY(tenant_id,cooking_profile_ref) REFERENCES fm_v14.m07_cooking_profiles,CHECK(mod(raw_edible_g,gram_step)=0)
);
CREATE TABLE fm_v14.m09_solution_nutrient_totals (
 tenant_id uuid NOT NULL,subject_person_id uuid NOT NULL,solution_ref uuid NOT NULL,day_index integer NOT NULL,nutrient_code text NOT NULL,unit text NOT NULL,amount numeric(38,12) NOT NULL CHECK(amount>=0),
 PRIMARY KEY(tenant_id,solution_ref,day_index,nutrient_code),FOREIGN KEY(tenant_id,solution_ref,subject_person_id) REFERENCES fm_v14.m09_solver_solutions(tenant_id,solution_ref,subject_person_id)
);
CREATE TABLE fm_v14.m09_infeasibility_certificates (
 tenant_id uuid NOT NULL,subject_person_id uuid NOT NULL,solution_ref uuid NOT NULL,certificate_type text NOT NULL CHECK(certificate_type IN ('MILP_IIS','CP_SAT_UNSAT_CORE','EXHAUSTIVE_SYNTHETIC_CERTIFICATE')),
 model_sha256 text NOT NULL,conflicting_constraint_ids text[] NOT NULL CHECK(cardinality(conflicting_constraint_ids)>0),irreducible_verified boolean NOT NULL,
 independent_verification_ref text,artifact_ref text NOT NULL,
 PRIMARY KEY(tenant_id,solution_ref),FOREIGN KEY(tenant_id,solution_ref,subject_person_id) REFERENCES fm_v14.m09_solver_solutions(tenant_id,solution_ref,subject_person_id),
 CHECK(certificate_type<>'MILP_IIS' OR (irreducible_verified AND independent_verification_ref IS NOT NULL)),
 CHECK(certificate_type<>'CP_SAT_UNSAT_CORE' OR NOT irreducible_verified)
);
CREATE TABLE fm_v14.m07_recipe_recalculations (
 tenant_id uuid NOT NULL,subject_person_id uuid NOT NULL,receipt_ref uuid NOT NULL,solution_ref uuid NOT NULL,solution_sha256 text NOT NULL,
 catalog_snapshot_sha256 text NOT NULL,implementation_release_ref text NOT NULL,independence_evidence_ref text NOT NULL,
 status text NOT NULL CHECK(status IN ('PASS','FAIL')),recomputed_totals jsonb NOT NULL CHECK(jsonb_typeof(recomputed_totals)='array'),
 assertion_results jsonb NOT NULL CHECK(jsonb_typeof(assertion_results)='array'),created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 PRIMARY KEY(tenant_id,receipt_ref),UNIQUE(tenant_id,receipt_ref,subject_person_id),
 FOREIGN KEY(tenant_id,solution_ref,solution_sha256,subject_person_id) REFERENCES fm_v14.m09_solver_solutions(tenant_id,solution_ref,solution_sha256,subject_person_id)
 -- Never updates the immutable solver result into a self-verified result.
);
CREATE TABLE fm_v14.m11_goal_versions (
 tenant_id uuid NOT NULL,subject_person_id uuid NOT NULL,goal_id uuid NOT NULL,goal_version_ref uuid NOT NULL,version_no bigint NOT NULL CHECK(version_no>0),
 source_goal_intent_ref text NOT NULL,content_sha256 text NOT NULL CHECK(content_sha256~'^[0-9a-f]{64}$'),goal_content_snapshot_ref text NOT NULL,goal_schema_ref text NOT NULL,objective_codes text[] NOT NULL CHECK(cardinality(objective_codes)>0),
 professional_scope_policy_ref text NOT NULL,created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 PRIMARY KEY(tenant_id,goal_version_ref),UNIQUE(tenant_id,goal_id,version_no),UNIQUE(tenant_id,goal_version_ref,subject_person_id),
 FOREIGN KEY(tenant_id,subject_person_id) REFERENCES fm_v14.m01_subjects
);
CREATE TABLE fm_v14.m11_plan_versions (
 tenant_id uuid NOT NULL,subject_person_id uuid NOT NULL,plan_id uuid NOT NULL,plan_version_ref uuid NOT NULL,version_no bigint NOT NULL CHECK(version_no>0),parent_plan_version_ref uuid,
 goal_version_ref uuid NOT NULL,source_task_plan_version_ref text NOT NULL,content_sha256 text NOT NULL CHECK(content_sha256~'^[0-9a-f]{64}$'),dependency_sha256 text NOT NULL CHECK(dependency_sha256~'^[0-9a-f]{64}$'),
 plan_schema_ref text NOT NULL,plan_content_snapshot_ref text NOT NULL,dependency_snapshot_ref text NOT NULL,solver_solution_ref uuid,created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 PRIMARY KEY(tenant_id,plan_version_ref),UNIQUE(tenant_id,plan_id,version_no),UNIQUE(tenant_id,plan_version_ref,subject_person_id),UNIQUE(tenant_id,plan_version_ref,plan_id,subject_person_id),
 FOREIGN KEY(tenant_id,subject_person_id) REFERENCES fm_v14.m01_subjects,
 FOREIGN KEY(tenant_id,goal_version_ref,subject_person_id) REFERENCES fm_v14.m11_goal_versions(tenant_id,goal_version_ref,subject_person_id),
 FOREIGN KEY(tenant_id,parent_plan_version_ref,plan_id,subject_person_id) REFERENCES fm_v14.m11_plan_versions(tenant_id,plan_version_ref,plan_id,subject_person_id),
 FOREIGN KEY(tenant_id,solver_solution_ref,subject_person_id) REFERENCES fm_v14.m09_solver_solutions(tenant_id,solution_ref,subject_person_id)
);
CREATE TABLE fm_v14.m11_plan_domain_sections (
 tenant_id uuid NOT NULL,subject_person_id uuid NOT NULL,plan_version_ref uuid NOT NULL,domain_code text NOT NULL CHECK(domain_code IN ('NUTRITION','GASTROINTESTINAL','SLEEP','EXERCISE','STRESS','REHABILITATION','MEDICAL_COLLABORATION','LIFE_STAGE')),
 applicability text NOT NULL CHECK(applicability IN ('IN_SCOPE','NOT_APPLICABLE')),capability_contract_ref text NOT NULL,action_refs text[] NOT NULL,required_roles text[] NOT NULL,reason_code text,
 PRIMARY KEY(tenant_id,plan_version_ref,domain_code),FOREIGN KEY(tenant_id,plan_version_ref,subject_person_id) REFERENCES fm_v14.m11_plan_versions(tenant_id,plan_version_ref,subject_person_id),
 CHECK((applicability='IN_SCOPE' AND cardinality(action_refs)>0) OR (applicability='NOT_APPLICABLE' AND cardinality(action_refs)=0 AND reason_code IS NOT NULL))
);
CREATE TABLE fm_v14.m11_plan_fact_dependencies (
 tenant_id uuid NOT NULL,subject_person_id uuid NOT NULL,plan_version_ref uuid NOT NULL,fact_version_id uuid NOT NULL,
 PRIMARY KEY(tenant_id,plan_version_ref,fact_version_id),
 FOREIGN KEY(tenant_id,plan_version_ref,subject_person_id) REFERENCES fm_v14.m11_plan_versions(tenant_id,plan_version_ref,subject_person_id),
 FOREIGN KEY(tenant_id,fact_version_id,subject_person_id) REFERENCES fm_v14.m02_health_facts(tenant_id,fact_version_id,subject_person_id)
);
CREATE TABLE fm_v14.m11_plan_states (
 tenant_id uuid NOT NULL,subject_person_id uuid NOT NULL,plan_id uuid NOT NULL,plan_version_ref uuid NOT NULL,state text NOT NULL DEFAULT 'DRAFT',state_version bigint NOT NULL CHECK(state_version>0),activation_receipt_ref uuid,
 PRIMARY KEY(tenant_id,plan_version_ref),
 FOREIGN KEY(tenant_id,plan_version_ref,plan_id,subject_person_id) REFERENCES fm_v14.m11_plan_versions(tenant_id,plan_version_ref,plan_id,subject_person_id),
 CHECK(state IN ('DRAFT','TECH_VERIFYING','TECH_FAILED','WAIT_PROFESSIONAL','WAIT_USER_CONFIRMATION','ACTIVE','REVISION_REQUIRED','RETURNED','REJECTED','CLINICAL_REFERRAL','SAFETY_HOLD','SUPERSEDED','COMPLETED','CANCELLED'))
);
CREATE UNIQUE INDEX m11_one_active_version ON fm_v14.m11_plan_states(tenant_id,plan_id) WHERE state='ACTIVE';
CREATE TABLE fm_v14.m11_plan_state_events (
 tenant_id uuid NOT NULL,subject_person_id uuid NOT NULL,plan_version_ref uuid NOT NULL,state_version bigint NOT NULL,old_state text,new_state text NOT NULL,reason_code text NOT NULL,actor_ref text NOT NULL,occurred_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 PRIMARY KEY(tenant_id,plan_version_ref,state_version),FOREIGN KEY(tenant_id,plan_version_ref,subject_person_id) REFERENCES fm_v14.m11_plan_versions(tenant_id,plan_version_ref,subject_person_id)
);
CREATE TABLE fm_v14.m17_credential_attestations (
 tenant_id uuid NOT NULL,credential_ref text NOT NULL,actor_ref text NOT NULL,organization_ref text NOT NULL,jurisdiction text NOT NULL,
 qualified_roles text[] NOT NULL CHECK(cardinality(qualified_roles)>0),domain_scope text[] NOT NULL CHECK(cardinality(domain_scope)>0),action_scope_codes text[] NOT NULL,
 issuer_verification_ref text NOT NULL,valid_from timestamptz NOT NULL,valid_until timestamptz NOT NULL,
 PRIMARY KEY(tenant_id,credential_ref),CHECK(valid_until>valid_from)
);
CREATE TABLE fm_v14.m17_credential_revocations (
 tenant_id uuid NOT NULL,credential_ref text NOT NULL,revocation_receipt_ref text NOT NULL,revoked_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 PRIMARY KEY(tenant_id,credential_ref),FOREIGN KEY(tenant_id,credential_ref) REFERENCES fm_v14.m17_credential_attestations
);
CREATE TABLE fm_v14.m17_tech_verification_receipts (
 tenant_id uuid NOT NULL,subject_person_id uuid NOT NULL,receipt_ref uuid NOT NULL,plan_version_ref uuid NOT NULL,plan_content_sha256 text NOT NULL,dependency_sha256 text NOT NULL,authorization_epoch bigint NOT NULL CHECK(authorization_epoch>0),
 verifier_actor_ref text NOT NULL,planner_actor_ref text NOT NULL,implementation_release_ref text NOT NULL,independent_validation_evidence_ref text NOT NULL,
 domain_coverage text[] NOT NULL,m07_recalculation_receipt_ref uuid,m08_rule_eval_receipt_ref text NOT NULL,assertions jsonb NOT NULL CHECK(jsonb_typeof(assertions)='array'),
 status text NOT NULL CHECK(status IN ('PASS','FAIL')),verified_at timestamptz NOT NULL,valid_until timestamptz NOT NULL,
 PRIMARY KEY(tenant_id,receipt_ref),UNIQUE(tenant_id,receipt_ref,plan_version_ref,subject_person_id,status),
 FOREIGN KEY(tenant_id,plan_version_ref,subject_person_id) REFERENCES fm_v14.m11_plan_versions(tenant_id,plan_version_ref,subject_person_id),
 FOREIGN KEY(tenant_id,m07_recalculation_receipt_ref,subject_person_id) REFERENCES fm_v14.m07_recipe_recalculations(tenant_id,receipt_ref,subject_person_id),
 FOREIGN KEY(tenant_id,m08_rule_eval_receipt_ref,subject_person_id) REFERENCES fm_v14.m08_eval_receipts(tenant_id,rule_eval_receipt_ref,subject_person_id),
 CHECK(verifier_actor_ref<>planner_actor_ref),CHECK(valid_until>verified_at)
);
CREATE TABLE fm_v14.m17_review_work_items (
 tenant_id uuid NOT NULL,subject_person_id uuid NOT NULL,work_item_ref uuid NOT NULL,plan_version_ref uuid NOT NULL,tech_verification_receipt_ref uuid NOT NULL,tech_status text NOT NULL DEFAULT 'PASS' CHECK(tech_status='PASS'),
 state text NOT NULL DEFAULT 'QUEUED' CHECK(state IN ('QUEUED','ASSIGNED','IN_REVIEW','WAITING_FOR_INFO','PAUSED','CLOSED','CANCELLED')),work_item_version bigint NOT NULL CHECK(work_item_version>0),
 required_roles text[] NOT NULL CHECK(cardinality(required_roles)>0),domain_scope text[] NOT NULL CHECK(cardinality(domain_scope)>0),requesting_organization_ref text NOT NULL,assigned_actor_ref text,credential_verification_ref text,
 PRIMARY KEY(tenant_id,work_item_ref),UNIQUE(tenant_id,work_item_ref,plan_version_ref,subject_person_id),
 FOREIGN KEY(tenant_id,tech_verification_receipt_ref,plan_version_ref,subject_person_id,tech_status) REFERENCES fm_v14.m17_tech_verification_receipts(tenant_id,receipt_ref,plan_version_ref,subject_person_id,status),
 FOREIGN KEY(tenant_id,credential_verification_ref) REFERENCES fm_v14.m17_credential_attestations(tenant_id,credential_ref)
);
CREATE TABLE fm_v14.m17_professional_review_decisions (
 tenant_id uuid NOT NULL,subject_person_id uuid NOT NULL,decision_ref uuid NOT NULL,work_item_ref uuid NOT NULL,decision_version bigint NOT NULL CHECK(decision_version>0),supersedes_decision_ref uuid,
 plan_version_ref uuid NOT NULL,plan_content_sha256 text NOT NULL,dependency_sha256 text NOT NULL,authorization_epoch bigint NOT NULL CHECK(authorization_epoch>0),
 tech_verification_receipt_ref uuid NOT NULL,tech_status text NOT NULL DEFAULT 'PASS' CHECK(tech_status='PASS'),reviewer_actor_ref text NOT NULL,qualified_roles text[] NOT NULL,domain_scope text[] NOT NULL,action_scope_codes text[] NOT NULL,
 credential_verification_ref text NOT NULL,jurisdiction text NOT NULL,coi_clear boolean NOT NULL,
 decision text NOT NULL CHECK(decision IN ('APPROVED','MODIFIED_AND_APPROVED','RETURNED','REJECTED','CLINICAL_REFERRAL')),amendment_proposal_ref text,
 decided_at timestamptz NOT NULL,valid_until timestamptz NOT NULL,
 PRIMARY KEY(tenant_id,decision_ref),UNIQUE(tenant_id,work_item_ref,decision_version),UNIQUE(tenant_id,decision_ref,subject_person_id),
 FOREIGN KEY(tenant_id,work_item_ref,plan_version_ref,subject_person_id) REFERENCES fm_v14.m17_review_work_items(tenant_id,work_item_ref,plan_version_ref,subject_person_id),
 FOREIGN KEY(tenant_id,tech_verification_receipt_ref,plan_version_ref,subject_person_id,tech_status) REFERENCES fm_v14.m17_tech_verification_receipts(tenant_id,receipt_ref,plan_version_ref,subject_person_id,status),
 FOREIGN KEY(tenant_id,supersedes_decision_ref,subject_person_id) REFERENCES fm_v14.m17_professional_review_decisions(tenant_id,decision_ref,subject_person_id),
 FOREIGN KEY(tenant_id,credential_verification_ref) REFERENCES fm_v14.m17_credential_attestations(tenant_id,credential_ref),
 CHECK(valid_until>decided_at),CHECK(decision<>'MODIFIED_AND_APPROVED' OR amendment_proposal_ref IS NOT NULL),
 CHECK(decision<>'APPROVED' OR (amendment_proposal_ref IS NULL AND coi_clear))
);
CREATE TABLE fm_v14.m17_decision_revocations (
 tenant_id uuid NOT NULL,subject_person_id uuid NOT NULL,decision_ref uuid NOT NULL,reason_code text NOT NULL,revocation_ref text NOT NULL,revoked_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 PRIMARY KEY(tenant_id,decision_ref),FOREIGN KEY(tenant_id,decision_ref,subject_person_id) REFERENCES fm_v14.m17_professional_review_decisions(tenant_id,decision_ref,subject_person_id)
);
CREATE TABLE fm_v14.m11_plan_revision_links (
 tenant_id uuid NOT NULL,subject_person_id uuid NOT NULL,old_plan_version_ref uuid NOT NULL,new_plan_version_ref uuid NOT NULL,source_decision_ref uuid NOT NULL,
 PRIMARY KEY(tenant_id,new_plan_version_ref),UNIQUE(tenant_id,source_decision_ref),
 FOREIGN KEY(tenant_id,old_plan_version_ref,subject_person_id) REFERENCES fm_v14.m11_plan_versions(tenant_id,plan_version_ref,subject_person_id),
 FOREIGN KEY(tenant_id,new_plan_version_ref,subject_person_id) REFERENCES fm_v14.m11_plan_versions(tenant_id,plan_version_ref,subject_person_id),
 FOREIGN KEY(tenant_id,source_decision_ref,subject_person_id) REFERENCES fm_v14.m17_professional_review_decisions(tenant_id,decision_ref,subject_person_id),CHECK(old_plan_version_ref<>new_plan_version_ref)
);
CREATE TABLE fm_v14.m11_user_confirmations (
 tenant_id uuid NOT NULL,subject_person_id uuid NOT NULL,confirmation_ref uuid NOT NULL,plan_version_ref uuid NOT NULL,plan_content_sha256 text NOT NULL,dependency_sha256 text NOT NULL,
 professional_approval_set_sha256 text NOT NULL,approved_decision_refs uuid[] NOT NULL CHECK(cardinality(approved_decision_refs)>0),
 actor_ref text NOT NULL,signer_kind text NOT NULL CHECK(signer_kind IN ('SUBJECT','LEGAL_REPRESENTATIVE')),representative_eligibility_ref text,
 current_identity_guard_receipt_ref text NOT NULL,authorization_epoch bigint NOT NULL CHECK(authorization_epoch>0),confirmed_at timestamptz NOT NULL,valid_until timestamptz NOT NULL,
 PRIMARY KEY(tenant_id,confirmation_ref),UNIQUE(tenant_id,confirmation_ref,subject_person_id),
 FOREIGN KEY(tenant_id,plan_version_ref,subject_person_id) REFERENCES fm_v14.m11_plan_versions(tenant_id,plan_version_ref,subject_person_id),
 CHECK(signer_kind<>'LEGAL_REPRESENTATIVE' OR representative_eligibility_ref IS NOT NULL),CHECK(valid_until>confirmed_at)
);
CREATE TABLE fm_v14.m11_confirmation_revocations (
 tenant_id uuid NOT NULL,subject_person_id uuid NOT NULL,confirmation_ref uuid NOT NULL,revocation_ref text NOT NULL,revoked_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 PRIMARY KEY(tenant_id,confirmation_ref),FOREIGN KEY(tenant_id,confirmation_ref,subject_person_id) REFERENCES fm_v14.m11_user_confirmations(tenant_id,confirmation_ref,subject_person_id)
);
CREATE TABLE fm_v14.m11_plan_hold_events (
 tenant_id uuid NOT NULL,subject_person_id uuid NOT NULL,plan_version_ref uuid NOT NULL,hold_ref uuid NOT NULL,event_version bigint NOT NULL CHECK(event_version>0),
 event_kind text NOT NULL CHECK(event_kind IN ('PLACED','CLEARED')),authority_module text NOT NULL CHECK(authority_module IN ('M08','M17','M11')),authority_receipt_ref text NOT NULL,reason_code text NOT NULL,
 occurred_at timestamptz NOT NULL DEFAULT clock_timestamp(),PRIMARY KEY(tenant_id,hold_ref,event_version),
 FOREIGN KEY(tenant_id,plan_version_ref,subject_person_id) REFERENCES fm_v14.m11_plan_versions(tenant_id,plan_version_ref,subject_person_id)
);
CREATE TABLE fm_v14.m11_activation_receipts (
 tenant_id uuid NOT NULL,subject_person_id uuid NOT NULL,activation_receipt_ref uuid NOT NULL,plan_version_ref uuid NOT NULL,
 plan_content_sha256 text NOT NULL,dependency_sha256 text NOT NULL,authorization_epoch bigint NOT NULL CHECK(authorization_epoch>0),
 tech_verification_receipt_ref uuid NOT NULL,professional_decision_refs uuid[] NOT NULL,confirmation_ref uuid NOT NULL,
 current_guard_receipt_ref text NOT NULL,source_revalidation_receipt_ref text NOT NULL,identity_and_guardian_revalidation_ref text NOT NULL,
 expected_state_version bigint NOT NULL,transaction_id xid8 NOT NULL DEFAULT pg_current_xact_id(),activated_at timestamptz NOT NULL DEFAULT clock_timestamp(),idempotency_key text NOT NULL,
 PRIMARY KEY(tenant_id,activation_receipt_ref),UNIQUE(tenant_id,subject_person_id,idempotency_key),
 UNIQUE(tenant_id,activation_receipt_ref,plan_version_ref,subject_person_id),
 FOREIGN KEY(tenant_id,plan_version_ref,subject_person_id) REFERENCES fm_v14.m11_plan_versions(tenant_id,plan_version_ref,subject_person_id),
 FOREIGN KEY(tenant_id,confirmation_ref,subject_person_id) REFERENCES fm_v14.m11_user_confirmations(tenant_id,confirmation_ref,subject_person_id)
);
ALTER TABLE fm_v14.m11_plan_states ADD FOREIGN KEY(tenant_id,activation_receipt_ref,plan_version_ref,subject_person_id)
 REFERENCES fm_v14.m11_activation_receipts(tenant_id,activation_receipt_ref,plan_version_ref,subject_person_id);
'''

catalog=['m07_catalog_releases','m07_food_nutrition_catalog','m07_food_nutrients','m07_cooking_profiles','m07_cook_retention_factors']
for table,body in re.findall(r'CREATE TABLE fm_v14\.(\w+) \((.*?)\n\);',sql,re.S):
    for col in re.findall(r'(?:^|[,\n])\s*(\w+) numeric\(',body):
        sql+=f"\nALTER TABLE fm_v14.{table} ADD CONSTRAINT {col}_finite CHECK({col}::text NOT IN ('NaN','Infinity','-Infinity'));\n"
metadata=['m17_credential_attestations','m17_credential_revocations']
patient={
 'M07':['m07_calculation_receipts','m07_calculation_fact_inputs','m07_recipe_recalculations'],
 'M09':['m09_solver_requests','m09_solver_constraints','m09_solver_solutions','m09_solution_lines','m09_solution_nutrient_totals','m09_infeasibility_certificates'],
 'M11':['m11_goal_versions','m11_plan_versions','m11_plan_domain_sections','m11_plan_fact_dependencies','m11_plan_states','m11_plan_state_events','m11_plan_revision_links','m11_user_confirmations','m11_confirmation_revocations','m11_plan_hold_events','m11_activation_receipts'],
 'M17':['m17_tech_verification_receipts','m17_review_work_items','m17_professional_review_decisions','m17_decision_revocations']}
mutable={'m11_plan_states','m17_review_work_items'}
for table in catalog+metadata+[t for v in patient.values() for t in v]:
    sql+=f'\nALTER TABLE fm_v14.{table} ENABLE ROW LEVEL SECURITY;\nALTER TABLE fm_v14.{table} FORCE ROW LEVEL SECURITY;\nREVOKE ALL ON fm_v14.{table} FROM PUBLIC;\n'
    if table not in mutable:sql+=f'CREATE TRIGGER {table}_immutable BEFORE UPDATE OR DELETE ON fm_v14.{table} FOR EACH ROW EXECUTE FUNCTION fm_v14.append_only();\n'
    if table in catalog+metadata:
        sql+=f'CREATE POLICY scoped_tenant ON fm_v14.{table} USING(tenant_id=fm_v14.ctx_tenant());\n'
        writer='fm_v14_m07_publisher' if table in catalog else 'fm_v14_m17'
        sql+=f'GRANT SELECT,INSERT ON fm_v14.{table} TO {writer};\nGRANT SELECT ON fm_v14.{table} TO fm_v14_m07,fm_v14_m09,fm_v14_m11,fm_v14_m17;\n'
    else:
        owner=next(k for k,v in patient.items() if table in v).lower();scope={'m07':'CALCULATE','m09':'SOLVE_MEAL','m11':'PLAN_WRITE','m17':'REVIEW_WRITE'}[owner]
        sql+=f"CREATE POLICY source_read ON fm_v14.{table} FOR SELECT USING(fm_v14.has_scope(tenant_id,subject_person_id,'HEALTH_READ'));\nCREATE POLICY owner_insert ON fm_v14.{table} FOR INSERT TO fm_v14_{owner} WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'{scope}'));\nGRANT SELECT,INSERT ON fm_v14.{table} TO fm_v14_{owner};\n"
        readers='fm_v14_m04,fm_v14_m11,fm_v14_m17'
        if owner in ('m07','m09'):readers+=',fm_v14_m07,fm_v14_m09'
        sql+=f'GRANT SELECT ON fm_v14.{table} TO {readers};\n'
        if table in mutable:
            sql+=f"CREATE POLICY owner_update ON fm_v14.{table} FOR UPDATE TO fm_v14_{owner} USING(fm_v14.has_scope(tenant_id,subject_person_id,'{scope}')) WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'{scope}'));\nGRANT UPDATE ON fm_v14.{table} TO fm_v14_{owner};\n"
sql+=r'''
CREATE FUNCTION fm_v14.m11_eight_domains_required() RETURNS trigger LANGUAGE plpgsql SET search_path=pg_catalog,fm_v14 AS $$
BEGIN
 IF (SELECT count(*) FROM fm_v14.m11_plan_domain_sections WHERE tenant_id=NEW.tenant_id AND plan_version_ref=NEW.plan_version_ref)<>8
 OR NOT EXISTS(SELECT 1 FROM fm_v14.m11_plan_domain_sections WHERE tenant_id=NEW.tenant_id AND plan_version_ref=NEW.plan_version_ref AND applicability='IN_SCOPE') THEN
  RAISE EXCEPTION 'M11_EIGHT_DOMAIN_MANIFEST_REQUIRED'; END IF;
 IF NOT EXISTS(SELECT 1 FROM fm_v14.m11_plan_states WHERE tenant_id=NEW.tenant_id AND plan_version_ref=NEW.plan_version_ref) THEN RAISE EXCEPTION 'M11_DRAFT_STATE_REQUIRED'; END IF;
 RETURN NEW;
END $$;
CREATE CONSTRAINT TRIGGER m11_domains_complete AFTER INSERT ON fm_v14.m11_plan_versions
 DEFERRABLE INITIALLY DEFERRED FOR EACH ROW EXECUTE FUNCTION fm_v14.m11_eight_domains_required();
CREATE FUNCTION fm_v14.m11_plan_state_guard() RETURNS trigger LANGUAGE plpgsql SET search_path=pg_catalog,fm_v14 AS $$
DECLARE edges jsonb:='__PLAN_EDGES__'::jsonb;
BEGIN
 IF TG_OP='INSERT' THEN IF NEW.state<>'DRAFT' OR NEW.state_version<>1 THEN RAISE EXCEPTION 'M11_INITIAL_DRAFT_ONLY'; END IF; RETURN NEW; END IF;
 IF (NEW.tenant_id,NEW.subject_person_id,NEW.plan_id,NEW.plan_version_ref) IS DISTINCT FROM (OLD.tenant_id,OLD.subject_person_id,OLD.plan_id,OLD.plan_version_ref)
 OR NEW.state_version<>OLD.state_version+1 THEN RAISE EXCEPTION 'M11_IDENTITY_OR_STALE_STATE'; END IF;
 IF NEW.state=OLD.state OR NOT coalesce((edges->OLD.state)?NEW.state,false) THEN RAISE EXCEPTION 'M11_ILLEGAL_STATE_EDGE'; END IF;
 IF NEW.state='ACTIVE' AND NOT EXISTS(SELECT 1 FROM fm_v14.m11_activation_receipts a WHERE a.tenant_id=NEW.tenant_id AND a.activation_receipt_ref=NEW.activation_receipt_ref
  AND a.plan_version_ref=NEW.plan_version_ref AND a.subject_person_id=NEW.subject_person_id AND a.expected_state_version=OLD.state_version AND a.transaction_id=pg_current_xact_id()) THEN
  RAISE EXCEPTION 'M11_ACTIVATION_RECEIPT_REQUIRED'; END IF;
 RETURN NEW;
END $$;
CREATE TRIGGER m11_state_guard BEFORE INSERT OR UPDATE ON fm_v14.m11_plan_states FOR EACH ROW EXECUTE FUNCTION fm_v14.m11_plan_state_guard();
CREATE FUNCTION fm_v14.m17_work_item_guard() RETURNS trigger LANGUAGE plpgsql SET search_path=pg_catalog,fm_v14 AS $$
DECLARE edges jsonb:='__REVIEW_EDGES__'::jsonb;
BEGIN
 IF TG_OP='INSERT' THEN IF NEW.state<>'QUEUED' OR NEW.work_item_version<>1 THEN RAISE EXCEPTION 'M17_INITIAL_QUEUE_ONLY'; END IF; RETURN NEW; END IF;
 IF (NEW.tenant_id,NEW.subject_person_id,NEW.work_item_ref,NEW.plan_version_ref,NEW.tech_verification_receipt_ref) IS DISTINCT FROM
 (OLD.tenant_id,OLD.subject_person_id,OLD.work_item_ref,OLD.plan_version_ref,OLD.tech_verification_receipt_ref) OR NEW.work_item_version<>OLD.work_item_version+1 THEN RAISE EXCEPTION 'M17_STALE_OR_WRONG_WORK_ITEM'; END IF;
 IF NEW.state<>OLD.state AND NOT coalesce((edges->OLD.state)?NEW.state,false) THEN RAISE EXCEPTION 'M17_ILLEGAL_QUEUE_EDGE'; END IF;
 RETURN NEW;
END $$;
CREATE TRIGGER m17_queue_guard BEFORE INSERT OR UPDATE ON fm_v14.m17_review_work_items FOR EACH ROW EXECUTE FUNCTION fm_v14.m17_work_item_guard();
CREATE FUNCTION fm_v14.m17_decision_guard() RETURNS trigger LANGUAGE plpgsql SET search_path=pg_catalog,fm_v14 AS $$
DECLARE w fm_v14.m17_review_work_items%ROWTYPE;t fm_v14.m17_tech_verification_receipts%ROWTYPE;n bigint;
BEGIN
 SELECT * INTO w FROM fm_v14.m17_review_work_items WHERE tenant_id=NEW.tenant_id AND work_item_ref=NEW.work_item_ref FOR UPDATE;
 IF w.work_item_ref IS NULL OR w.state<>'IN_REVIEW' OR NEW.tech_verification_receipt_ref IS DISTINCT FROM w.tech_verification_receipt_ref OR w.assigned_actor_ref IS DISTINCT FROM NEW.reviewer_actor_ref OR w.credential_verification_ref IS DISTINCT FROM NEW.credential_verification_ref THEN RAISE EXCEPTION 'M17_ASSIGNMENT_NOT_CURRENT'; END IF;
 SELECT coalesce(max(decision_version),0)+1 INTO n FROM fm_v14.m17_professional_review_decisions WHERE tenant_id=NEW.tenant_id AND work_item_ref=NEW.work_item_ref;
 IF NEW.decision_version<>n OR (n=1 AND NEW.supersedes_decision_ref IS NOT NULL) OR (n>1 AND NOT EXISTS(SELECT 1 FROM fm_v14.m17_professional_review_decisions
 WHERE tenant_id=NEW.tenant_id AND work_item_ref=NEW.work_item_ref AND decision_ref=NEW.supersedes_decision_ref AND decision_version=n-1)) THEN RAISE EXCEPTION 'M17_DECISION_VERSION_CAS'; END IF;
 SELECT * INTO t FROM fm_v14.m17_tech_verification_receipts WHERE tenant_id=NEW.tenant_id AND receipt_ref=NEW.tech_verification_receipt_ref;
 IF NEW.reviewer_actor_ref IN (t.verifier_actor_ref,t.planner_actor_ref) THEN RAISE EXCEPTION 'M17_PROFESSIONAL_INDEPENDENCE'; END IF;
 IF NEW.plan_content_sha256<>t.plan_content_sha256 OR NEW.dependency_sha256<>t.dependency_sha256 THEN RAISE EXCEPTION 'M17_VERSION_HASH_MISMATCH'; END IF;
 RETURN NEW;
END $$;
CREATE TRIGGER m17_professional_guard BEFORE INSERT ON fm_v14.m17_professional_review_decisions FOR EACH ROW EXECUTE FUNCTION fm_v14.m17_decision_guard();
CREATE FUNCTION fm_v14.m11_activation_guard() RETURNS trigger LANGUAGE plpgsql SET search_path=pg_catalog,fm_v14 AS $$
DECLARE p fm_v14.m11_plan_versions%ROWTYPE;t fm_v14.m17_tech_verification_receipts%ROWTYPE;u fm_v14.m11_user_confirmations%ROWTYPE;
 s fm_v14.m11_plan_states%ROWTYPE;ep bigint;valid_decisions integer;roles text[];domains text[];required text[];needed text[];a1 uuid[];a2 uuid[];
BEGIN
 -- Same subject advisory lock as M01 revoke_consent; next statements get a new READ COMMITTED snapshot.
 IF current_setting('transaction_isolation')<>'read committed' THEN RAISE EXCEPTION 'M11_REQUIRES_READ_COMMITTED'; END IF;
 PERFORM pg_advisory_xact_lock(hashtextextended(NEW.tenant_id::text||':'||NEW.subject_person_id::text,0));
 IF NOT fm_v14.has_scope(NEW.tenant_id,NEW.subject_person_id,'PLAN_ACTIVATE') THEN RAISE EXCEPTION 'M11_CURRENT_AUTHORIZATION_REQUIRED'; END IF;
 SELECT authorization_epoch INTO ep FROM fm_v14.m01_authorization_barriers WHERE tenant_id=NEW.tenant_id AND subject_person_id=NEW.subject_person_id;
 IF ep IS DISTINCT FROM NEW.authorization_epoch THEN RAISE EXCEPTION 'M11_AUTHORIZATION_EPOCH_CHANGED'; END IF;
 SELECT * INTO p FROM fm_v14.m11_plan_versions WHERE tenant_id=NEW.tenant_id AND plan_version_ref=NEW.plan_version_ref;
 SELECT * INTO s FROM fm_v14.m11_plan_states WHERE tenant_id=NEW.tenant_id AND plan_version_ref=NEW.plan_version_ref FOR UPDATE;
 IF s.plan_version_ref IS NULL OR s.state<>'WAIT_USER_CONFIRMATION' OR s.state_version<>NEW.expected_state_version OR NEW.plan_content_sha256<>p.content_sha256 OR NEW.dependency_sha256<>p.dependency_sha256 THEN RAISE EXCEPTION 'M11_PLAN_VERSION_OR_STATE_CHANGED'; END IF;
 IF EXISTS(SELECT 1 FROM fm_v14.m11_plan_fact_dependencies d WHERE d.tenant_id=NEW.tenant_id AND d.plan_version_ref=NEW.plan_version_ref AND NOT EXISTS(
 SELECT 1 FROM fm_v14.m02_decision_eligible_facts f WHERE f.tenant_id=d.tenant_id AND f.subject_person_id=d.subject_person_id AND f.fact_version_id=d.fact_version_id)) THEN RAISE EXCEPTION 'M11_FACT_DEPENDENCY_NOT_CURRENT'; END IF;
 IF EXISTS(SELECT 1 FROM (SELECT DISTINCT ON(hold_ref) event_kind FROM fm_v14.m11_plan_hold_events WHERE tenant_id=NEW.tenant_id AND plan_version_ref=NEW.plan_version_ref ORDER BY hold_ref,event_version DESC) h WHERE h.event_kind='PLACED') THEN RAISE EXCEPTION 'M11_SAFETY_HOLD'; END IF;
 SELECT * INTO t FROM fm_v14.m17_tech_verification_receipts WHERE tenant_id=NEW.tenant_id AND receipt_ref=NEW.tech_verification_receipt_ref;
 IF t.receipt_ref IS NULL OR t.plan_version_ref<>NEW.plan_version_ref OR t.plan_content_sha256<>p.content_sha256 OR t.dependency_sha256<>p.dependency_sha256 OR t.status<>'PASS' OR t.authorization_epoch<>ep OR t.valid_until<=statement_timestamp() THEN RAISE EXCEPTION 'M11_TECH_REVALIDATION_REQUIRED'; END IF;
 IF NOT EXISTS(SELECT 1 FROM fm_v14.m08_eval_receipts e JOIN fm_v14.m08_rule_releases r ON r.tenant_id=e.tenant_id AND r.release_ref=e.resolved_release_ref
  WHERE e.tenant_id=NEW.tenant_id AND e.rule_eval_receipt_ref=t.m08_rule_eval_receipt_ref AND e.subject_person_id=NEW.subject_person_id AND e.plan_version_ref=NEW.plan_version_ref AND e.status='PASS'
  AND e.production_usable AND e.authorization_epoch=ep AND r.environment_scope='PRODUCTION' AND r.approval_status='APPROVED' AND r.enabled AND e.requested_manifest_sha256=r.manifest_sha256 AND r.valid_from<=statement_timestamp() AND statement_timestamp()<r.valid_until
  AND EXISTS(SELECT 1 FROM fm_v14.m08_release_seals z WHERE z.tenant_id=r.tenant_id AND z.release_ref=r.release_ref)
  AND NOT EXISTS(SELECT 1 FROM fm_v14.m08_release_revocations v WHERE v.tenant_id=r.tenant_id AND v.release_ref=r.release_ref)) THEN RAISE EXCEPTION 'M11_M08_CURRENT_RELEASE_REQUIRED'; END IF;
 IF EXISTS(SELECT 1 FROM jsonb_array_elements(t.assertions) a WHERE a->>'status'='FAIL') THEN RAISE EXCEPTION 'M11_FAILED_TECH_ASSERTION'; END IF;
 IF EXISTS(SELECT 1 FROM unnest(ARRAY['VERIFIER_IDENTITY','OWNER_BOUNDARIES','AUTHORIZATION','DEPENDENCIES','M08_SAFETY','DOMAIN_COVERAGE','DOMAIN_ACTION_SCOPE']) code
  WHERE NOT EXISTS(SELECT 1 FROM jsonb_array_elements(t.assertions) a WHERE a->>'assertion_code'=code AND a->>'status'='PASS')) THEN RAISE EXCEPTION 'M11_MANDATORY_TECH_ASSERTIONS_MISSING'; END IF;
 IF p.solver_solution_ref IS NOT NULL AND (NOT EXISTS(SELECT 1 FROM fm_v14.m07_recipe_recalculations v WHERE v.tenant_id=NEW.tenant_id AND v.receipt_ref=t.m07_recalculation_receipt_ref
  AND v.solution_ref=p.solver_solution_ref AND v.subject_person_id=NEW.subject_person_id AND v.status='PASS') OR
  EXISTS(SELECT 1 FROM unnest(ARRAY['M07_RECALC','POST_RENDER_MANIFEST']) code WHERE NOT EXISTS(SELECT 1 FROM jsonb_array_elements(t.assertions) a WHERE a->>'assertion_code'=code AND a->>'status'='PASS'))) THEN RAISE EXCEPTION 'M11_MEAL_RECALC_AND_RENDER_REQUIRED'; END IF;
 SELECT count(*) INTO valid_decisions FROM fm_v14.m17_professional_review_decisions d
 JOIN fm_v14.m17_credential_attestations q ON q.tenant_id=d.tenant_id AND q.credential_ref=d.credential_verification_ref
 WHERE d.tenant_id=NEW.tenant_id AND d.decision_ref=ANY(NEW.professional_decision_refs) AND d.subject_person_id=NEW.subject_person_id
 AND d.plan_version_ref=NEW.plan_version_ref AND d.plan_content_sha256=p.content_sha256 AND d.dependency_sha256=p.dependency_sha256
 AND d.tech_verification_receipt_ref=t.receipt_ref AND d.authorization_epoch=ep AND d.decision='APPROVED' AND d.coi_clear AND d.valid_until>statement_timestamp()
 AND q.actor_ref=d.reviewer_actor_ref AND q.valid_from<=statement_timestamp() AND q.valid_until>statement_timestamp() AND q.jurisdiction=d.jurisdiction
 AND d.qualified_roles<@q.qualified_roles AND d.domain_scope<@q.domain_scope AND d.action_scope_codes<@q.action_scope_codes
 AND d.reviewer_actor_ref<>t.verifier_actor_ref AND d.reviewer_actor_ref<>t.planner_actor_ref
 AND NOT EXISTS(SELECT 1 FROM fm_v14.m17_credential_revocations v WHERE v.tenant_id=q.tenant_id AND v.credential_ref=q.credential_ref)
 AND NOT EXISTS(SELECT 1 FROM fm_v14.m17_decision_revocations v WHERE v.tenant_id=d.tenant_id AND v.decision_ref=d.decision_ref)
 AND NOT EXISTS(SELECT 1 FROM fm_v14.m17_professional_review_decisions newer WHERE newer.tenant_id=d.tenant_id AND newer.work_item_ref=d.work_item_ref AND newer.decision_version>d.decision_version);
 IF valid_decisions=0 OR valid_decisions<>cardinality(NEW.professional_decision_refs) THEN RAISE EXCEPTION 'M11_PROFESSIONAL_APPROVAL_NOT_CURRENT'; END IF;
 SELECT array_agg(DISTINCT x) INTO roles FROM fm_v14.m17_professional_review_decisions d CROSS JOIN LATERAL unnest(d.qualified_roles) x WHERE d.tenant_id=NEW.tenant_id AND d.decision_ref=ANY(NEW.professional_decision_refs);
 SELECT array_agg(DISTINCT x) INTO domains FROM fm_v14.m17_professional_review_decisions d CROSS JOIN LATERAL unnest(d.domain_scope) x WHERE d.tenant_id=NEW.tenant_id AND d.decision_ref=ANY(NEW.professional_decision_refs);
 SELECT array_agg(domain_code) INTO needed FROM fm_v14.m11_plan_domain_sections WHERE tenant_id=NEW.tenant_id AND plan_version_ref=NEW.plan_version_ref AND applicability='IN_SCOPE';
 SELECT array_agg(DISTINCT x) INTO required FROM (
 SELECT unnest(required_roles) x FROM fm_v14.m11_plan_domain_sections WHERE tenant_id=NEW.tenant_id AND plan_version_ref=NEW.plan_version_ref
 UNION SELECT unnest(required_roles) x FROM fm_v14.m08_eval_receipts WHERE tenant_id=NEW.tenant_id AND rule_eval_receipt_ref=t.m08_rule_eval_receipt_ref) z;
 IF NOT coalesce(needed<@domains,false) OR NOT coalesce(needed<@t.domain_coverage,false) OR NOT coalesce(coalesce(required,'{}')<@roles,false) THEN RAISE EXCEPTION 'M11_DOMAIN_OR_ROLE_SCOPE_GAP'; END IF;
 IF EXISTS(SELECT 1 FROM fm_v14.m11_plan_domain_sections s CROSS JOIN LATERAL unnest(s.action_refs) action
  WHERE s.tenant_id=NEW.tenant_id AND s.plan_version_ref=NEW.plan_version_ref AND NOT EXISTS(SELECT 1 FROM fm_v14.m17_professional_review_decisions d
  WHERE d.tenant_id=NEW.tenant_id AND d.decision_ref=ANY(NEW.professional_decision_refs) AND s.domain_code=ANY(d.domain_scope) AND action=ANY(d.action_scope_codes))) THEN RAISE EXCEPTION 'M11_UNAPPROVED_ACTION_SCOPE'; END IF;
 SELECT * INTO u FROM fm_v14.m11_user_confirmations WHERE tenant_id=NEW.tenant_id AND confirmation_ref=NEW.confirmation_ref;
 SELECT array_agg(x ORDER BY x) INTO a1 FROM unnest(NEW.professional_decision_refs) x;
 SELECT array_agg(x ORDER BY x) INTO a2 FROM unnest(u.approved_decision_refs) x;
 IF u.plan_version_ref IS DISTINCT FROM NEW.plan_version_ref OR u.plan_content_sha256<>p.content_sha256 OR u.dependency_sha256<>p.dependency_sha256 OR u.authorization_epoch<>ep OR u.valid_until<=statement_timestamp() OR a1 IS DISTINCT FROM a2
 OR EXISTS(SELECT 1 FROM fm_v14.m11_confirmation_revocations v WHERE v.tenant_id=u.tenant_id AND v.confirmation_ref=u.confirmation_ref) THEN RAISE EXCEPTION 'M11_USER_CONFIRMATION_NOT_CURRENT'; END IF;
 -- Identity/guardian, complete dependency vector, and issuer authenticity are
 -- authenticated Owner-Port checks, not proven by opaque refs or custom GUCs.
 RETURN NEW;
END $$;
CREATE TRIGGER m11_activation_receipt_guard BEFORE INSERT ON fm_v14.m11_activation_receipts FOR EACH ROW EXECUTE FUNCTION fm_v14.m11_activation_guard();
GRANT SELECT ON fm_v14.m02_health_facts,fm_v14.m02_fact_heads,fm_v14.m02_fact_lifecycle_events,fm_v14.m02_freshness_policies,
 fm_v14.m02_fact_conflict_tickets,fm_v14.m02_fact_conflict_members,fm_v14.m02_fact_conflict_decisions,fm_v14.m02_fact_current_state,fm_v14.m02_decision_eligible_facts
 TO fm_v14_m07,fm_v14_m09,fm_v14_m11,fm_v14_m17;
GRANT SELECT ON fm_v14.m08_eval_receipts,fm_v14.m08_rule_releases,fm_v14.m08_release_seals,fm_v14.m08_release_revocations TO fm_v14_m07,fm_v14_m09,fm_v14_m11,fm_v14_m17;
REVOKE ALL ON FUNCTION fm_v14.m11_eight_domains_required(),fm_v14.m11_plan_state_guard(),fm_v14.m17_work_item_guard(),fm_v14.m17_decision_guard(),fm_v14.m11_activation_guard() FROM PUBLIC;
-- No payment, entitlement or K1 capacity field controls plan ACTIVE. K1 owns its
-- independent production guard and side effects; this slice stores no second inventory.
-- END M07 M09 M11 M17 CANDIDATE 1.0
'''.replace('__PLAN_EDGES__',json.dumps({k:sorted(v) for k,v in PLAN_EDGES.items()},separators=(',',':'))).replace('__REVIEW_EDGES__',json.dumps({k:sorted(v) for k,v in REVIEW_EDGES.items()},separators=(',',':')))
p=SS/'core_contracts.sql';text=p.read_text(encoding='utf-8')
if '-- BEGIN M07 M09 M11 M17 CANDIDATE' in text:
    a=text.index('-- BEGIN M07 M09 M11 M17 CANDIDATE');z=text.index('-- END M07 M09 M11 M17 CANDIDATE 1.0',a)+len('-- END M07 M09 M11 M17 CANDIDATE 1.0');text=text[:a]+text[z:]
p.write_text(text.replace('\nCOMMIT;',sql+'\nCOMMIT;'),encoding='utf-8')
print('Appended four-module candidate DDL; clinical activation/fulfillment still require authenticated Ports')
