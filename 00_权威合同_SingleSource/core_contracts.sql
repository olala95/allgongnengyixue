-- Candidate 1.4.0-candidate.4. NEW disposable synthetic database ONLY.
-- Precondition: DB name fm_v14_synthetic_<suffix>; SET fm_v14.synthetic_ddl='on'.
-- No production migration, existing table replacement, clinical rule approval,
-- extension availability, integration PASS or latency guarantee is implied.
BEGIN;
DO $$
BEGIN
  IF current_database() !~ '^fm_v14_synthetic_[a-z0-9_]+$'
     OR current_setting('fm_v14.synthetic_ddl', true) IS DISTINCT FROM 'on' THEN
    RAISE EXCEPTION 'Use an explicitly enabled NEW fm_v14_synthetic_* database';
  END IF;
  IF current_setting('server_version_num')::integer NOT BETWEEN 160000 AND 179999 THEN
    RAISE EXCEPTION 'Candidate dialect supports PG16; PG17 requires separate compatibility evidence';
  END IF;
END $$;
CREATE SCHEMA fm_v14;
REVOKE ALL ON SCHEMA fm_v14 FROM PUBLIC;
DO $$
DECLARE r text;
BEGIN
  FOREACH r IN ARRAY ARRAY['fm_v14_m01','fm_v14_m02','fm_v14_m04','fm_v14_m00','fm_v14_m16','fm_v14_reader'] LOOP
    IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname=r) THEN
      IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname=r AND
                 (rolsuper OR rolbypassrls OR rolcreaterole OR rolcreatedb OR rolcanlogin)) THEN
        RAISE EXCEPTION 'Unsafe existing candidate role: %', r;
      END IF;
    ELSE
      EXECUTE format('CREATE ROLE %I NOLOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT NOBYPASSRLS', r);
    END IF;
  END LOOP;
END $$;
GRANT USAGE ON SCHEMA fm_v14 TO fm_v14_m01,fm_v14_m02,fm_v14_m04,fm_v14_m00,fm_v14_m16,fm_v14_reader;
SET LOCAL search_path = fm_v14, pg_catalog;

CREATE FUNCTION fm_v14.ctx_tenant() RETURNS uuid LANGUAGE sql STABLE
SET search_path=pg_catalog AS $$ SELECT nullif(current_setting('fm_v14.tenant_id',true),'')::uuid $$;
CREATE FUNCTION fm_v14.ctx_subject() RETURNS uuid LANGUAGE sql STABLE
SET search_path=pg_catalog AS $$ SELECT nullif(current_setting('fm_v14.subject_person_id',true),'')::uuid $$;
CREATE FUNCTION fm_v14.ctx_actor() RETURNS text LANGUAGE sql STABLE
SET search_path=pg_catalog AS $$ SELECT nullif(current_setting('fm_v14.actor_ref',true),'') $$;
CREATE FUNCTION fm_v14.ctx_purpose() RETURNS text LANGUAGE sql STABLE
SET search_path=pg_catalog AS $$ SELECT nullif(current_setting('fm_v14.purpose',true),'') $$;
-- GUCs MUST be set transaction-locally by verified middleware after AUTH01/02/03.
-- They are not cryptographic credentials and are unsafe if arbitrary SQL is exposed.

CREATE TABLE m01_accounts (
 tenant_id uuid NOT NULL, account_id uuid NOT NULL, account_ref text NOT NULL,
 account_version bigint NOT NULL CHECK(account_version>0),
 status text NOT NULL CHECK(status IN ('ACTIVE','SUSPENDED','CLOSED')),
 PRIMARY KEY(tenant_id,account_id), UNIQUE(tenant_id,account_ref)
 -- No default Account-to-Subject ownership or automatic grant.
);
CREATE TABLE m01_subjects (
 tenant_id uuid NOT NULL, subject_person_id uuid NOT NULL,
 subject_ref text NOT NULL CHECK(length(subject_ref) BETWEEN 1 AND 128),
 subject_version bigint NOT NULL CHECK(subject_version>0),
 PRIMARY KEY(tenant_id,subject_person_id), UNIQUE(tenant_id,subject_ref)
);
CREATE TABLE m01_authorization_barriers (
 tenant_id uuid NOT NULL, subject_person_id uuid NOT NULL,
 authorization_epoch bigint NOT NULL DEFAULT 1 CHECK(authorization_epoch>0),
 changed_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 PRIMARY KEY(tenant_id,subject_person_id),
 FOREIGN KEY(tenant_id,subject_person_id) REFERENCES m01_subjects
);
CREATE TABLE m01_consents (
 tenant_id uuid NOT NULL, consent_id uuid NOT NULL, subject_person_id uuid NOT NULL,
 grantee_actor_ref text NOT NULL, purpose text NOT NULL, consent_scope text[] NOT NULL,
 consent_version bigint NOT NULL CHECK(consent_version>0),
 status text NOT NULL CHECK(status IN ('DRAFT','ACTIVE','REVOKED','EXPIRED','DISPUTED','SUPERSEDED')),
 policy_release_ref text NOT NULL, eligibility_ref text NOT NULL,
 eligibility_valid_until timestamptz NOT NULL,
 valid_from timestamptz NOT NULL, valid_until timestamptz NOT NULL,
 PRIMARY KEY(tenant_id,consent_id), CHECK(valid_until>valid_from),
 CHECK(cardinality(consent_scope)>0),
 FOREIGN KEY(tenant_id,subject_person_id) REFERENCES m01_subjects
);
CREATE INDEX consent_guard_idx ON m01_consents(tenant_id,subject_person_id,grantee_actor_ref,purpose,status);
CREATE TABLE m01_cancellation_signals (
 tenant_id uuid NOT NULL, subject_person_id uuid NOT NULL, authorization_epoch bigint NOT NULL,
 consent_id uuid NOT NULL, signal_id uuid NOT NULL,
 created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 PRIMARY KEY(tenant_id,signal_id), UNIQUE(tenant_id,subject_person_id,authorization_epoch),
 FOREIGN KEY(tenant_id,consent_id) REFERENCES m01_consents
);

CREATE FUNCTION fm_v14.has_scope(t uuid,s uuid,required_scope text) RETURNS boolean
LANGUAGE sql STABLE SET search_path=pg_catalog,fm_v14 AS $$
 SELECT t=fm_v14.ctx_tenant() AND s=fm_v14.ctx_subject() AND EXISTS (
   SELECT 1 FROM fm_v14.m01_consents c
   JOIN fm_v14.m01_authorization_barriers b USING(tenant_id,subject_person_id)
   WHERE c.tenant_id=t AND c.subject_person_id=s
     AND c.consent_id=nullif(current_setting('fm_v14.consent_id',true),'')::uuid
     AND c.grantee_actor_ref=fm_v14.ctx_actor() AND c.purpose=fm_v14.ctx_purpose()
     AND c.status='ACTIVE' AND required_scope=ANY(c.consent_scope)
     AND c.consent_version=nullif(current_setting('fm_v14.consent_version',true),'')::bigint
     AND b.authorization_epoch=nullif(current_setting('fm_v14.authorization_epoch',true),'')::bigint
     AND c.policy_release_ref=nullif(current_setting('fm_v14.policy_release_ref',true),'')
     AND c.eligibility_ref=nullif(current_setting('fm_v14.eligibility_ref',true),'')
     AND statement_timestamp()>=c.valid_from AND statement_timestamp()<c.valid_until
     AND statement_timestamp()<c.eligibility_valid_until
 )
$$;

CREATE TABLE m02_freshness_policies (
 tenant_id uuid NOT NULL, policy_id uuid NOT NULL, metric_code text NOT NULL,
 purpose text NOT NULL, source_tier text NOT NULL,
 policy_version bigint NOT NULL CHECK(policy_version>0),
 ttl_seconds bigint CHECK(ttl_seconds>0), half_life_seconds bigint CHECK(half_life_seconds>0),
 no_expiry boolean NOT NULL DEFAULT false,
 time_basis text NOT NULL DEFAULT 'PRECISE_SAMPLE' CHECK(time_basis IN ('PRECISE_SAMPLE','USER_CONFIRMATION')),
 CHECK(time_basis<>'USER_CONFIRMATION' OR (source_tier='TIER_2B_USER_CONFIRMED_REPORT' AND purpose='DELIVERY_GRADE_0_FOUNDATIONAL')),
 approval_status text NOT NULL CHECK(approval_status IN ('PROPOSED','APPROVED','REVOKED')),
 professional_approval_ref text, enabled boolean NOT NULL DEFAULT false,
 PRIMARY KEY(tenant_id,policy_id),
 CHECK((no_expiry AND ttl_seconds IS NULL) OR (NOT no_expiry AND ttl_seconds IS NOT NULL)),
 CHECK(NOT enabled OR (approval_status='APPROVED' AND professional_approval_ref IS NOT NULL)),
 CHECK(source_tier IN ('TIER_1_CLINICIAN_VERIFIED','TIER_2_LAB_REPORT_VERIFIED','TIER_2A_LAB_REPORT_VERIFIED','TIER_2B_USER_CONFIRMED_REPORT','TIER_3_WEARABLE_DEVICE','TIER_4_USER_SELF_REPORTED'))
);
-- No clinical TTL values are seeded. User examples remain disabled policy candidates.
CREATE TABLE m02_hfg_decisions (
 tenant_id uuid NOT NULL, decision_id uuid NOT NULL, subject_person_id uuid NOT NULL,
 proposal_ref uuid NOT NULL, idempotency_key text NOT NULL,
 request_hash text NOT NULL CHECK(request_hash~'^[0-9a-f]{64}$'),
 outcome text NOT NULL CHECK(outcome IN ('ACCEPTED','NEEDS_VERIFICATION','CONFLICT','REJECTED')),
 submitted_by_actor_ref text NOT NULL, recorded_time timestamptz NOT NULL DEFAULT clock_timestamp(),
 PRIMARY KEY(tenant_id,decision_id),
 UNIQUE(tenant_id,subject_person_id,idempotency_key),
 UNIQUE(tenant_id,decision_id,subject_person_id,outcome),
 FOREIGN KEY(tenant_id,subject_person_id) REFERENCES m01_subjects
);
CREATE TABLE m02_fact_heads (
 tenant_id uuid NOT NULL, subject_person_id uuid NOT NULL, fact_id uuid NOT NULL,
 current_version_no bigint NOT NULL DEFAULT 0 CHECK(current_version_no>=0),
 PRIMARY KEY(tenant_id,fact_id), UNIQUE(tenant_id,fact_id,subject_person_id),
 FOREIGN KEY(tenant_id,subject_person_id) REFERENCES m01_subjects
);
CREATE TABLE m02_health_facts (
 tenant_id uuid NOT NULL, subject_person_id uuid NOT NULL, fact_id uuid NOT NULL,
 fact_version_id uuid NOT NULL, version_no bigint NOT NULL CHECK(version_no>0),
 expected_version bigint NOT NULL CHECK(expected_version>=0),
 record_kind text NOT NULL DEFAULT 'FACT' CHECK(record_kind='FACT'),
 fact_type text NOT NULL CHECK(fact_type IN ('ANTHROPOMETRIC','VITAL_SIGN','LAB_RESULT','SYMPTOM_REPORT',
 'MEDICATION_STATEMENT','ALLERGY_STATEMENT','CONDITION_HISTORY','PREFERENCE','LIFESTYLE_OBSERVATION','DERIVED_VALUE')),
 metric_code text NOT NULL, source_ref text NOT NULL, source_context_ref text NOT NULL,
 source_tier text NOT NULL CHECK(source_tier IN ('TIER_1_CLINICIAN_VERIFIED','TIER_2_LAB_REPORT_VERIFIED','TIER_2A_LAB_REPORT_VERIFIED','TIER_2B_USER_CONFIRMED_REPORT',
 'TIER_3_WEARABLE_DEVICE','TIER_4_USER_SELF_REPORTED')),
 source_weight numeric(3,2) GENERATED ALWAYS AS (CASE source_tier
   WHEN 'TIER_1_CLINICIAN_VERIFIED' THEN 1.00 WHEN 'TIER_2_LAB_REPORT_VERIFIED' THEN 0.95
   WHEN 'TIER_2A_LAB_REPORT_VERIFIED' THEN 0.95 WHEN 'TIER_2B_USER_CONFIRMED_REPORT' THEN 0.80
   WHEN 'TIER_3_WEARABLE_DEVICE' THEN 0.85 ELSE 0.60 END) STORED,
 source_origin text NOT NULL, ingestion_method text NOT NULL, source_check_state text NOT NULL,
 asserted_by_actor_ref text NOT NULL, recorded_by_actor_ref text NOT NULL, submitted_by_actor_ref text NOT NULL,
 professional_review_ref text,
 effective_time timestamptz, effective_date date, effective_time_precision text NOT NULL, effective_period text,
 recorded_time timestamptz NOT NULL DEFAULT clock_timestamp(),
 valid_from timestamptz, valid_until timestamptz, ttl_policy_ref uuid,
 raw_value text, raw_unit text, normalized_value numeric, normalized_unit text,
 unit_dictionary_version text, missing_reason text,
 hfg_decision_ref uuid NOT NULL, decision_outcome text NOT NULL DEFAULT 'ACCEPTED' CHECK(decision_outcome='ACCEPTED'),
 panel_group_ref text, assay_method_code text,
 lab_ref_low numeric, lab_ref_high numeric, functional_opt_low numeric, functional_opt_high numeric,
 abnormal_flag text CHECK(abnormal_flag IN ('NORMAL','LOW','HIGH','CRITICAL_LOW','CRITICAL_HIGH','POSITIVE')),
 structured_payload_json jsonb NOT NULL DEFAULT '{}'::jsonb,
 physiological_context jsonb, tier2b_confirmation jsonb,
 observation_granularity text NOT NULL DEFAULT 'DISCRETE' CHECK(observation_granularity IN ('DISCRETE','WINDOW_AGGREGATE','CRITICAL_EVENT')),
 aggregation_receipt_ref text,
 payload_schema_ref text NOT NULL, payload jsonb NOT NULL DEFAULT '{"record_kind":"FACT"}'::jsonb,
 PRIMARY KEY(tenant_id,fact_version_id), UNIQUE(tenant_id,fact_id,version_no),
 UNIQUE(tenant_id,fact_version_id,subject_person_id),
 FOREIGN KEY(tenant_id,fact_id,subject_person_id) REFERENCES m02_fact_heads(tenant_id,fact_id,subject_person_id),
 FOREIGN KEY(tenant_id,hfg_decision_ref,subject_person_id,decision_outcome)
   REFERENCES m02_hfg_decisions(tenant_id,decision_id,subject_person_id,outcome),
 FOREIGN KEY(tenant_id,ttl_policy_ref) REFERENCES m02_freshness_policies,
 CHECK(valid_until IS NULL OR (valid_from IS NOT NULL AND valid_until>valid_from)),
 CHECK(ttl_policy_ref IS NOT NULL OR (valid_from IS NULL AND valid_until IS NULL)),
 CHECK((effective_time_precision='DATE' AND effective_date IS NOT NULL AND effective_time IS NULL)
    OR (effective_time_precision IN ('MINUTE','SECOND') AND effective_time IS NOT NULL)
    OR (effective_time_precision='YEAR' AND effective_period ~ '^[0-9]{4}$' AND left(effective_period,4)<>'0000' AND effective_time IS NULL AND effective_date IS NULL)
    OR (effective_time_precision='MONTH' AND effective_period ~ '^[0-9]{4}-(0[1-9]|1[0-2])$' AND left(effective_period,4)<>'0000' AND effective_time IS NULL AND effective_date IS NULL)
    OR (effective_time_precision='UNKNOWN' AND effective_time IS NULL AND effective_date IS NULL)),
 CHECK((effective_time_precision IN ('YEAR','MONTH') AND effective_period IS NOT NULL) OR (effective_time_precision NOT IN ('YEAR','MONTH') AND effective_period IS NULL)),
 CHECK(source_tier<>'TIER_1_CLINICIAN_VERIFIED' OR professional_review_ref IS NOT NULL),
 CHECK(source_tier NOT IN ('TIER_2_LAB_REPORT_VERIFIED','TIER_2A_LAB_REPORT_VERIFIED') OR source_check_state='SOURCE_AUTHENTICITY_CHECKED'),
 CHECK((normalized_value IS NULL AND missing_reason IS NOT NULL)
    OR (normalized_value IS NOT NULL AND missing_reason IS NULL AND normalized_unit IS NOT NULL AND unit_dictionary_version IS NOT NULL)),
 CHECK(normalized_value IS NULL OR normalized_value::text NOT IN ('NaN','Infinity','-Infinity')),
 CHECK(missing_reason IS NULL OR missing_reason IN ('UNKNOWN','DECLINED','NOT_ASKED','NOT_PROVIDED','NOT_APPLICABLE','UNSUPPORTED_UNIT','UNRESOLVED_VALUE')),
 CHECK(metric_code NOT IN ('CGM_GLUCOSE_RAW','HEART_RATE_RAW','HRV_RAW') AND ingestion_method<>'HIGH_FREQUENCY_RAW'),
 CHECK(observation_granularity='DISCRETE' OR (fact_type='DERIVED_VALUE' AND aggregation_receipt_ref IS NOT NULL)),
 CHECK(metric_code NOT IN ('CGM_TIR_24H','POSTPRANDIAL_AUC','HRV_NOCTURNAL_RMSSD','CRITICAL_TELEMETRY_EVENT') OR observation_granularity<>'DISCRETE'),
 CHECK(lab_ref_low IS NULL OR lab_ref_low::text NOT IN ('NaN','Infinity','-Infinity')),
 CHECK(lab_ref_high IS NULL OR lab_ref_high::text NOT IN ('NaN','Infinity','-Infinity')),
 CHECK(functional_opt_low IS NULL OR functional_opt_low::text NOT IN ('NaN','Infinity','-Infinity')),
 CHECK(functional_opt_high IS NULL OR functional_opt_high::text NOT IN ('NaN','Infinity','-Infinity')),
 CHECK(lab_ref_low IS NULL OR lab_ref_high IS NULL OR lab_ref_low<=lab_ref_high),
 CHECK(functional_opt_low IS NULL OR functional_opt_high IS NULL OR functional_opt_low<=functional_opt_high),
 CHECK(coalesce(lab_ref_low,lab_ref_high,functional_opt_low,functional_opt_high) IS NULL OR (normalized_unit IS NOT NULL AND assay_method_code IS NOT NULL)),
 CHECK(jsonb_typeof(structured_payload_json)='object' AND NOT(structured_payload_json ?| ARRAY['hypothesis','ai_inference','reasoning_trace'])),
 CHECK(source_tier<>'TIER_2B_USER_CONFIRMED_REPORT' OR coalesce((tier2b_confirmation IS NOT NULL AND
   jsonb_typeof(tier2b_confirmation)='object' AND
   coalesce(length(tier2b_confirmation->>'user_confirmation_receipt_ref'),0)>0 AND
   coalesce(tier2b_confirmation->>'confirmed_at','') ~ '[0-9]T.*(Z|[+-][0-9]{2}:[0-9]{2})$' AND
   coalesce(tier2b_confirmation->>'source_sha256','') ~ '^[0-9a-f]{64}$' AND
   ((source_check_state='USER_CONFIRMED_HISTORY_PERIOD' AND fact_type='CONDITION_HISTORY' AND effective_time_precision IN ('YEAR','MONTH') AND tier2b_confirmation->>'evidence_kind'='CHRONIC_HISTORY_PERIOD') OR
    (source_check_state='USER_CONFIRMED_REPORT_REGION' AND tier2b_confirmation->>'evidence_kind'='REPORT_REGION' AND
     coalesce(length(tier2b_confirmation->>'ocr_check_receipt_ref'),0)>0 AND coalesce(length(tier2b_confirmation->>'vlm_check_receipt_ref'),0)>0 AND coalesce(length(tier2b_confirmation->>'source_region_ref'),0)>0))),false)),
 CHECK(jsonb_typeof(payload)='object'  AND (payload->>'record_kind') IS NOT DISTINCT FROM 'FACT'),
 CHECK(NOT(payload ?| ARRAY['hypothesis','ai_inference','reasoning_trace']))
);
CREATE INDEX facts_subject_time_idx ON m02_health_facts(tenant_id,subject_person_id,metric_code,effective_time DESC);
CREATE INDEX facts_payload_gin ON m02_health_facts USING gin(payload);
CREATE TABLE m02_fact_lifecycle_events (
 tenant_id uuid NOT NULL, subject_person_id uuid NOT NULL, fact_version_id uuid NOT NULL,
 event_seq bigint GENERATED ALWAYS AS IDENTITY,
 state text NOT NULL CHECK(state IN ('ACCEPTED','SUPERSEDED','WITHDRAWN','CONFLICT_PENDING','CONFLICT_RESOLVED')),
 reason_ref text NOT NULL, recorded_time timestamptz NOT NULL DEFAULT clock_timestamp(),
 PRIMARY KEY(tenant_id,event_seq),
 FOREIGN KEY(tenant_id,fact_version_id,subject_person_id) REFERENCES m02_health_facts(tenant_id,fact_version_id,subject_person_id)
);
CREATE TABLE m02_fact_conflict_tickets (
 tenant_id uuid NOT NULL, subject_person_id uuid NOT NULL, conflict_ticket_id uuid NOT NULL,
 opened_at timestamptz NOT NULL DEFAULT clock_timestamp(), comparison_policy_ref text NOT NULL,
 PRIMARY KEY(tenant_id,conflict_ticket_id), UNIQUE(tenant_id,conflict_ticket_id,subject_person_id),
 FOREIGN KEY(tenant_id,subject_person_id) REFERENCES m01_subjects
);
CREATE TABLE m02_fact_conflict_members (
 tenant_id uuid NOT NULL, subject_person_id uuid NOT NULL, conflict_ticket_id uuid NOT NULL, fact_version_id uuid NOT NULL,
 PRIMARY KEY(tenant_id,conflict_ticket_id,fact_version_id),
 FOREIGN KEY(tenant_id,conflict_ticket_id,subject_person_id) REFERENCES m02_fact_conflict_tickets(tenant_id,conflict_ticket_id,subject_person_id),
 FOREIGN KEY(tenant_id,fact_version_id,subject_person_id) REFERENCES m02_health_facts(tenant_id,fact_version_id,subject_person_id)
);
CREATE TABLE m02_fact_conflict_decisions (
 tenant_id uuid NOT NULL, subject_person_id uuid NOT NULL, conflict_ticket_id uuid NOT NULL,
 decision_id uuid NOT NULL, outcome text NOT NULL CHECK(outcome IN ('OPEN','RESOLVED','REOPENED')),
 reviewer_ref text NOT NULL, evidence_ref text NOT NULL,
 recorded_time timestamptz NOT NULL DEFAULT clock_timestamp(),
 decision_seq bigint GENERATED ALWAYS AS IDENTITY,
 PRIMARY KEY(tenant_id,decision_id),
 FOREIGN KEY(tenant_id,conflict_ticket_id,subject_person_id) REFERENCES m02_fact_conflict_tickets(tenant_id,conflict_ticket_id,subject_person_id)
);
CREATE FUNCTION fm_v14.append_only() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN RAISE EXCEPTION 'Append-only candidate authority table: %',TG_TABLE_NAME; END $$;
CREATE FUNCTION fm_v14.fact_before_insert() RETURNS trigger LANGUAGE plpgsql
SET search_path=pg_catalog,fm_v14 AS $$
DECLARE v bigint; p fm_v14.m02_freshness_policies%ROWTYPE; basis_time timestamptz;
BEGIN
 IF NEW.metric_code IN ('CGM_GLUCOSE_RAW','HEART_RATE_RAW','HRV_RAW') OR NEW.ingestion_method='HIGH_FREQUENCY_RAW' THEN
   RAISE EXCEPTION 'RAW_STREAM_MUST_USE_TELEMETRY';
 END IF;
 SELECT current_version_no INTO v FROM fm_v14.m02_fact_heads
 WHERE tenant_id=NEW.tenant_id AND fact_id=NEW.fact_id FOR UPDATE;
 IF v IS NULL OR v<>NEW.expected_version OR NEW.version_no<>v+1 THEN
   RAISE EXCEPTION 'STALE_VERSION';
 END IF;
 NEW.recorded_time=clock_timestamp();
 IF NEW.ttl_policy_ref IS NOT NULL THEN
   SELECT * INTO p FROM fm_v14.m02_freshness_policies
   WHERE tenant_id=NEW.tenant_id AND policy_id=NEW.ttl_policy_ref;
   IF p.policy_id IS NULL OR NOT p.enabled OR p.approval_status<>'APPROVED'
      OR p.metric_code<>NEW.metric_code OR p.source_tier<>NEW.source_tier THEN
     RAISE EXCEPTION 'WAIT_RULE';
   END IF;
   IF p.time_basis='USER_CONFIRMATION' THEN
     -- This is confirmation freshness for foundational actions, not sample age.
     IF NEW.source_tier<>'TIER_2B_USER_CONFIRMED_REPORT' OR p.purpose<>'DELIVERY_GRADE_0_FOUNDATIONAL' THEN RAISE EXCEPTION 'CONFIRMATION_POLICY_SCOPE'; END IF;
     basis_time:=(NEW.tier2b_confirmation->>'confirmed_at')::timestamptz;
     IF basis_time IS NULL OR basis_time>clock_timestamp() THEN RAISE EXCEPTION 'VERIFIED_CONFIRMATION_TIME_REQUIRED'; END IF;
   ELSE
     -- DATE/UNKNOWN sampling times cannot silently acquire midnight TTL boundaries.
     IF NEW.effective_time IS NULL THEN RAISE EXCEPTION 'TTL_REQUIRES_PRECISE_TIME'; END IF;
     basis_time:=NEW.effective_time;
   END IF;
   NEW.valid_from=basis_time;
   NEW.valid_until=CASE WHEN p.no_expiry THEN NULL ELSE basis_time+make_interval(secs=>p.ttl_seconds::double precision) END;
 ELSE
   NEW.valid_from=NULL; NEW.valid_until=NULL;
 END IF;
 RETURN NEW;
END $$;
CREATE FUNCTION fm_v14.fact_after_insert() RETURNS trigger LANGUAGE plpgsql
SET search_path=pg_catalog,fm_v14 AS $$
BEGIN
 INSERT INTO fm_v14.m02_fact_lifecycle_events(tenant_id,subject_person_id,fact_version_id,state,reason_ref)
 SELECT NEW.tenant_id,NEW.subject_person_id,fact_version_id,'SUPERSEDED',NEW.fact_version_id::text
 FROM fm_v14.m02_health_facts WHERE tenant_id=NEW.tenant_id AND fact_id=NEW.fact_id AND version_no=NEW.version_no-1;
 INSERT INTO fm_v14.m02_fact_lifecycle_events(tenant_id,subject_person_id,fact_version_id,state,reason_ref)
 VALUES(NEW.tenant_id,NEW.subject_person_id,NEW.fact_version_id,'ACCEPTED',NEW.hfg_decision_ref::text);
 UPDATE fm_v14.m02_fact_heads SET current_version_no=NEW.version_no
 WHERE tenant_id=NEW.tenant_id AND fact_id=NEW.fact_id AND current_version_no=NEW.expected_version;
 IF NOT FOUND THEN RAISE EXCEPTION 'STALE_VERSION'; END IF;
 RETURN NEW;
END $$;
CREATE TRIGGER facts_before BEFORE INSERT ON m02_health_facts FOR EACH ROW EXECUTE FUNCTION fm_v14.fact_before_insert();
CREATE TRIGGER facts_after AFTER INSERT ON m02_health_facts FOR EACH ROW EXECUTE FUNCTION fm_v14.fact_after_insert();
DO $$ DECLARE t text;
BEGIN
 FOREACH t IN ARRAY ARRAY['m02_health_facts','m02_hfg_decisions','m02_fact_lifecycle_events',
 'm02_fact_conflict_tickets','m02_fact_conflict_members','m02_fact_conflict_decisions'] LOOP
 EXECUTE format('CREATE TRIGGER immutable_row BEFORE UPDATE OR DELETE ON fm_v14.%I FOR EACH ROW EXECUTE FUNCTION fm_v14.append_only()',t);
 END LOOP;
END $$;
CREATE VIEW m02_fact_system_history WITH (security_invoker=true) AS
 SELECT f.*,f.recorded_time AS system_valid_from,
 lead(f.recorded_time) OVER(PARTITION BY tenant_id,fact_id ORDER BY version_no) AS system_valid_until
 FROM m02_health_facts f;
CREATE VIEW m02_fact_current_state WITH (security_invoker=true) AS
 SELECT f.*, coalesce(e.state,'ACCEPTED') AS lifecycle_state,
 CASE WHEN f.ttl_policy_ref IS NULL THEN 'WAIT_RULE'
      WHEN NOT p.enabled OR p.approval_status<>'APPROVED' OR p.purpose<>fm_v14.ctx_purpose() THEN 'WAIT_RULE'
      WHEN f.effective_time>statement_timestamp() OR f.valid_from>statement_timestamp() THEN 'UNKNOWN'
      WHEN f.valid_until IS NOT NULL AND statement_timestamp()>=f.valid_until THEN 'EXPIRED'
      ELSE 'FRESH' END AS freshness_state
 FROM m02_health_facts f
 LEFT JOIN m02_freshness_policies p ON p.tenant_id=f.tenant_id AND p.policy_id=f.ttl_policy_ref
 LEFT JOIN LATERAL (SELECT state FROM m02_fact_lifecycle_events e
   WHERE e.tenant_id=f.tenant_id AND e.fact_version_id=f.fact_version_id ORDER BY event_seq DESC LIMIT 1) e ON true;
-- Eligibility is not inferred merely from FRESH. Open conflict tickets block reads
-- for action calculations, including if a lifecycle event was accidentally omitted.
CREATE VIEW m02_candidate_eligible_facts WITH (security_invoker=true) AS
 SELECT f.* FROM m02_fact_current_state f
 JOIN m02_fact_heads h ON h.tenant_id=f.tenant_id AND h.fact_id=f.fact_id AND h.current_version_no=f.version_no
 WHERE f.lifecycle_state IN ('ACCEPTED','CONFLICT_RESOLVED') AND f.freshness_state='FRESH'
 AND NOT EXISTS (
   SELECT 1 FROM m02_fact_conflict_members m
   LEFT JOIN LATERAL (SELECT outcome FROM m02_fact_conflict_decisions d
      WHERE d.tenant_id=m.tenant_id AND d.conflict_ticket_id=m.conflict_ticket_id
      ORDER BY decision_seq DESC LIMIT 1) d ON true
   WHERE m.tenant_id=f.tenant_id AND m.fact_version_id=f.fact_version_id AND coalesce(d.outcome,'OPEN')<>'RESOLVED'
 );

CREATE VIEW m02_decision_eligible_facts WITH (security_invoker=true) AS
 SELECT * FROM m02_candidate_eligible_facts WHERE source_tier<>'TIER_2B_USER_CONFIRMED_REPORT';
-- Candidate only: M08 grade-specific action and current authorization checks are mandatory.
CREATE VIEW m02_grade0_candidate_facts WITH (security_invoker=true) AS
 SELECT *, 'DELIVERY_GRADE_0_FOUNDATIONAL'::text AS delivery_grade FROM m02_candidate_eligible_facts;

CREATE TABLE m04_tasks (
 tenant_id uuid NOT NULL, subject_person_id uuid NOT NULL, task_id uuid NOT NULL,
 task_version bigint NOT NULL CHECK(task_version>0), turn_id uuid NOT NULL,
 complexity_level text NOT NULL CHECK(complexity_level IN ('L1','L2','L3')),
 runtime_state text NOT NULL CHECK(runtime_state IN ('RECEIVED','GUARDED','ROUTED','PLANNING','EXECUTING','VERIFYING',
 'REPAIRING','WAIT_USER','WAIT_RULE','WAIT_EXTERNAL','WAIT_PROFESSIONAL','WAIT_CONFIRMATION','HITL','SAFETY_HOLD','DENIED','CANCELLED','SUCCEEDED')),
 max_steps_per_turn integer NOT NULL DEFAULT 6 CHECK(max_steps_per_turn BETWEEN 1 AND 6),
 steps_used integer NOT NULL DEFAULT 0 CHECK(steps_used>=0 AND steps_used<=max_steps_per_turn),
 repair_count integer NOT NULL DEFAULT 0 CHECK(repair_count BETWEEN 0 AND 1),
 natural_language_question_rounds integer NOT NULL DEFAULT 0 CHECK(natural_language_question_rounds BETWEEN 0 AND 3),
 authorization_epoch bigint NOT NULL CHECK(authorization_epoch>0),
 checkpoint_ref text, checkpoint_hash text,
 PRIMARY KEY(tenant_id,task_id), UNIQUE(tenant_id,task_id,subject_person_id),
 FOREIGN KEY(tenant_id,subject_person_id) REFERENCES m01_subjects
);
CREATE TABLE m04_clinical_hypotheses (
 tenant_id uuid NOT NULL, subject_person_id uuid NOT NULL, hypothesis_id uuid NOT NULL,
 task_id uuid NOT NULL, hypothesis_version bigint NOT NULL CHECK(hypothesis_version>0),
 record_kind text NOT NULL DEFAULT 'HYPOTHESIS' CHECK(record_kind='HYPOTHESIS'),
 hypothesis_code text NOT NULL, status text NOT NULL CHECK(status IN ('PROPOSED','NEEDS_REVIEW','REJECTED','SUPERSEDED')),
 knowledge_release_refs text[] NOT NULL, rule_release_ref text NOT NULL,
 created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 PRIMARY KEY(tenant_id,hypothesis_id,hypothesis_version),
 UNIQUE(tenant_id,hypothesis_id,hypothesis_version,subject_person_id),
 FOREIGN KEY(tenant_id,task_id,subject_person_id) REFERENCES m04_tasks(tenant_id,task_id,subject_person_id),
 CHECK(cardinality(knowledge_release_refs)>0)
);
CREATE TABLE m04_hypothesis_evidence (
 tenant_id uuid NOT NULL, subject_person_id uuid NOT NULL,
 hypothesis_id uuid NOT NULL, hypothesis_version bigint NOT NULL, fact_version_id uuid NOT NULL,
 PRIMARY KEY(tenant_id,hypothesis_id,hypothesis_version,fact_version_id),
 FOREIGN KEY(tenant_id,hypothesis_id,hypothesis_version,subject_person_id)
 REFERENCES m04_clinical_hypotheses(tenant_id,hypothesis_id,hypothesis_version,subject_person_id),
 FOREIGN KEY(tenant_id,fact_version_id,subject_person_id) REFERENCES m02_health_facts(tenant_id,fact_version_id,subject_person_id)
);
CREATE TRIGGER hypothesis_immutable BEFORE UPDATE OR DELETE ON m04_clinical_hypotheses FOR EACH ROW EXECUTE FUNCTION fm_v14.append_only();
CREATE TABLE m04_tool_invocations (
 tenant_id uuid NOT NULL, subject_person_id uuid NOT NULL, invocation_id uuid NOT NULL,
 task_id uuid NOT NULL, turn_id uuid NOT NULL, node_ref text NOT NULL,
 tool_name text NOT NULL, tool_version text NOT NULL,
 canonical_args_hash text NOT NULL CHECK(canonical_args_hash~'^[0-9a-f]{64}$'),
 node_call_number integer NOT NULL CHECK(node_call_number BETWEEN 1 AND 3),
 idempotency_key text NOT NULL, receipt_ref text,
 external_state text NOT NULL CHECK(external_state IN ('NOT_EXECUTED','IN_FLIGHT','SUCCEEDED','FAILED','UNKNOWN')),
 PRIMARY KEY(tenant_id,invocation_id),
 UNIQUE(tenant_id,task_id,turn_id,tool_name,tool_version,canonical_args_hash),
 UNIQUE(tenant_id,task_id,turn_id,node_ref,node_call_number),
 FOREIGN KEY(tenant_id,task_id,subject_person_id) REFERENCES m04_tasks(tenant_id,task_id,subject_person_id)
);

CREATE TABLE m16_knowledge_chunks (
 search_id bigint GENERATED ALWAYS AS IDENTITY UNIQUE,
 tenant_id uuid NOT NULL, chunk_id uuid NOT NULL, content text NOT NULL,
 knowledge_release_ref text NOT NULL, source_ref text NOT NULL,
 release_state text NOT NULL CHECK(release_state IN ('DRAFT','APPROVED','REVOKED')),
 metadata jsonb NOT NULL DEFAULT '{}'::jsonb,
 PRIMARY KEY(tenant_id,chunk_id), CHECK(jsonb_typeof(metadata)='object')
);
CREATE INDEX knowledge_metadata_gin ON m16_knowledge_chunks USING gin(metadata);
-- This corpus is approved non-personal evidence only, never private reports.
CREATE TABLE kg_nodes (
 tenant_id uuid NOT NULL, node_id uuid NOT NULL, node_type text NOT NULL,
 canonical_code text NOT NULL, graph_release_ref text NOT NULL, evidence_refs text[] NOT NULL,
 PRIMARY KEY(tenant_id,node_id), CHECK(cardinality(evidence_refs)>0)
);
CREATE TABLE kg_edges (
 tenant_id uuid NOT NULL, edge_id uuid NOT NULL, from_node_id uuid NOT NULL, to_node_id uuid NOT NULL,
 relation_type text NOT NULL, graph_release_ref text NOT NULL, evidence_refs text[] NOT NULL,
 PRIMARY KEY(tenant_id,edge_id), CHECK(cardinality(evidence_refs)>0),
 FOREIGN KEY(tenant_id,from_node_id) REFERENCES kg_nodes,
 FOREIGN KEY(tenant_id,to_node_id) REFERENCES kg_nodes
);
CREATE INDEX kg_edge_from_idx ON kg_edges(tenant_id,from_node_id,graph_release_ref);

CREATE TABLE m00_event_identity (
 tenant_id uuid NOT NULL, event_id uuid NOT NULL, producer text NOT NULL,
 payload_hash text NOT NULL CHECK(payload_hash~'^[0-9a-f]{64}$'),
 occurred_at timestamptz NOT NULL, PRIMARY KEY(tenant_id,event_id),
 UNIQUE(tenant_id,event_id,occurred_at)
);
CREATE TABLE m00_outbox (
 tenant_id uuid NOT NULL, event_id uuid NOT NULL, occurred_at timestamptz NOT NULL,
 aggregate_ref uuid NOT NULL, aggregate_version bigint NOT NULL CHECK(aggregate_version>0),
 event_type text NOT NULL CHECK(event_type~'^[a-z][a-z0-9_.-]+$'),
 schema_version integer NOT NULL CHECK(schema_version>0),
 producer text NOT NULL, aggregate_type text NOT NULL, aggregate_id text NOT NULL,
 sequence_no bigint NOT NULL CHECK(sequence_no>0), trace_id text NOT NULL,
 correlation_id text, causation_id text,
 payload jsonb NOT NULL,
 delivery_state text NOT NULL DEFAULT 'PENDING' CHECK(delivery_state IN ('PENDING','IN_FLIGHT','DELIVERED','RETRY_WAIT','DEAD_LETTER')),
 PRIMARY KEY(tenant_id,occurred_at,event_id),
 FOREIGN KEY(tenant_id,event_id,occurred_at) REFERENCES m00_event_identity(tenant_id,event_id,occurred_at),
 CHECK(metric_code NOT IN ('CGM_GLUCOSE_RAW','HEART_RATE_RAW','HRV_RAW') AND ingestion_method<>'HIGH_FREQUENCY_RAW'),
 CHECK(observation_granularity='DISCRETE' OR (fact_type='DERIVED_VALUE' AND aggregation_receipt_ref IS NOT NULL)),
 CHECK(metric_code NOT IN ('CGM_TIR_24H','POSTPRANDIAL_AUC','HRV_NOCTURNAL_RMSSD','CRITICAL_TELEMETRY_EVENT') OR observation_granularity<>'DISCRETE'),
 CHECK(lab_ref_low IS NULL OR lab_ref_low::text NOT IN ('NaN','Infinity','-Infinity')),
 CHECK(lab_ref_high IS NULL OR lab_ref_high::text NOT IN ('NaN','Infinity','-Infinity')),
 CHECK(functional_opt_low IS NULL OR functional_opt_low::text NOT IN ('NaN','Infinity','-Infinity')),
 CHECK(functional_opt_high IS NULL OR functional_opt_high::text NOT IN ('NaN','Infinity','-Infinity')),
 CHECK(lab_ref_low IS NULL OR lab_ref_high IS NULL OR lab_ref_low<=lab_ref_high),
 CHECK(functional_opt_low IS NULL OR functional_opt_high IS NULL OR functional_opt_low<=functional_opt_high),
 CHECK(coalesce(lab_ref_low,lab_ref_high,functional_opt_low,functional_opt_high) IS NULL OR (normalized_unit IS NOT NULL AND assay_method_code IS NOT NULL)),
 CHECK(jsonb_typeof(structured_payload_json)='object' AND NOT(structured_payload_json ?| ARRAY['hypothesis','ai_inference','reasoning_trace'])),
 CHECK(source_tier<>'TIER_2B_USER_CONFIRMED_REPORT' OR coalesce((tier2b_confirmation IS NOT NULL AND
   jsonb_typeof(tier2b_confirmation)='object' AND
   coalesce(length(tier2b_confirmation->>'user_confirmation_receipt_ref'),0)>0 AND
   coalesce(tier2b_confirmation->>'confirmed_at','') ~ '[0-9]T.*(Z|[+-][0-9]{2}:[0-9]{2})$' AND
   coalesce(tier2b_confirmation->>'source_sha256','') ~ '^[0-9a-f]{64}$' AND
   ((source_check_state='USER_CONFIRMED_HISTORY_PERIOD' AND fact_type='CONDITION_HISTORY' AND effective_time_precision IN ('YEAR','MONTH') AND tier2b_confirmation->>'evidence_kind'='CHRONIC_HISTORY_PERIOD') OR
    (source_check_state='USER_CONFIRMED_REPORT_REGION' AND tier2b_confirmation->>'evidence_kind'='REPORT_REGION' AND
     coalesce(length(tier2b_confirmation->>'ocr_check_receipt_ref'),0)>0 AND coalesce(length(tier2b_confirmation->>'vlm_check_receipt_ref'),0)>0 AND coalesce(length(tier2b_confirmation->>'source_region_ref'),0)>0))),false)),
 CHECK(jsonb_typeof(payload)='object' ),
 CHECK((payload - ARRAY['object_ref','aggregate_version','cancellation_epoch','reason_code'])='{}'::jsonb),
 CHECK(NOT jsonb_path_exists(payload,'$.* ? (@.type() == "object" || @.type() == "array")'))
) PARTITION BY RANGE(occurred_at);
CREATE TABLE m00_outbox_default PARTITION OF m00_outbox DEFAULT;
CREATE INDEX outbox_pending_idx ON m00_outbox(tenant_id,delivery_state,occurred_at);
CREATE TABLE m00_inbox (
 tenant_id uuid NOT NULL, consumer text NOT NULL, event_id uuid NOT NULL,
 payload_hash text NOT NULL CHECK(payload_hash~'^[0-9a-f]{64}$'),
 processed_at timestamptz NOT NULL DEFAULT clock_timestamp(), receipt_ref text NOT NULL,
 PRIMARY KEY(tenant_id,consumer,event_id),
 FOREIGN KEY(tenant_id,event_id) REFERENCES m00_event_identity
);
CREATE TABLE m00_audit_log (
 tenant_id uuid NOT NULL, audit_id uuid NOT NULL, occurred_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 actor_ref text NOT NULL, action_code text NOT NULL, object_ref uuid NOT NULL,
 reason_code text NOT NULL, trace_ref text NOT NULL,
 PRIMARY KEY(tenant_id,occurred_at,audit_id)
) PARTITION BY RANGE(occurred_at);
CREATE TABLE m00_audit_log_default PARTITION OF m00_audit_log DEFAULT;

CREATE FUNCTION fm_v14.emit_local_event(t uuid,obj uuid,v bigint,producer_code text,
 aggregate_code text,event_code text,reason text) RETURNS uuid LANGUAGE plpgsql
SET search_path=pg_catalog,fm_v14 AS $$
DECLARE e uuid:=gen_random_uuid(); tm timestamptz:=clock_timestamp(); p jsonb;
 tr text:=nullif(current_setting('fm_v14.trace_id',true),'');
BEGIN
 IF t IS DISTINCT FROM fm_v14.ctx_tenant() OR fm_v14.ctx_actor() IS NULL OR tr IS NULL THEN
   RAISE EXCEPTION 'Missing verified request context';
 END IF;
 IF reason !~ '^[A-Z0-9_.-]+$' THEN RAISE EXCEPTION 'Use a reason code, not sensitive text'; END IF;
 p=jsonb_build_object('object_ref',obj::text,'aggregate_version',v,'reason_code',reason);
 INSERT INTO fm_v14.m00_event_identity VALUES(t,e,producer_code,
   encode(sha256(convert_to(p::text,'UTF8')),'hex'),tm);
 INSERT INTO fm_v14.m00_outbox(tenant_id,event_id,occurred_at,aggregate_ref,aggregate_version,
 event_type,schema_version,producer,aggregate_type,aggregate_id,sequence_no,trace_id,payload)
 VALUES(t,e,tm,obj,v,event_code,1,producer_code,aggregate_code,obj::text,v,tr,p);
 INSERT INTO fm_v14.m00_audit_log(tenant_id,audit_id,actor_ref,action_code,object_ref,reason_code,trace_ref)
 VALUES(t,gen_random_uuid(),fm_v14.ctx_actor(),event_code,obj,reason,tr);
 RETURN e;
END $$;
CREATE FUNCTION fm_v14.fact_emit_event() RETURNS trigger LANGUAGE plpgsql
SET search_path=pg_catalog,fm_v14 AS $$
BEGIN
 PERFORM fm_v14.emit_local_event(NEW.tenant_id,NEW.fact_id,NEW.version_no,
   'M02','health_fact','m02.health_fact.accepted','HFG_ACCEPTED');
 RETURN NEW;
END $$;
CREATE TRIGGER facts_outbox AFTER INSERT ON m02_health_facts FOR EACH ROW EXECUTE FUNCTION fm_v14.fact_emit_event();
CREATE FUNCTION fm_v14.revoke_consent(t uuid,cid uuid,expected bigint) RETURNS bigint
LANGUAGE plpgsql SET search_path=pg_catalog,fm_v14 AS $$
DECLARE c fm_v14.m01_consents%ROWTYPE; epoch bigint;
BEGIN
 IF t IS DISTINCT FROM fm_v14.ctx_tenant() THEN RAISE EXCEPTION 'Tenant mismatch'; END IF;
 SELECT * INTO c FROM fm_v14.m01_consents WHERE tenant_id=t AND consent_id=cid;
 IF c.consent_id IS NULL THEN RAISE EXCEPTION 'Not available'; END IF;
 PERFORM pg_advisory_xact_lock(hashtextextended(t::text||':'||c.subject_person_id::text,0));
 SELECT * INTO c FROM fm_v14.m01_consents WHERE tenant_id=t AND consent_id=cid FOR UPDATE;
 IF c.status='REVOKED' THEN
   SELECT authorization_epoch INTO epoch FROM fm_v14.m01_authorization_barriers
   WHERE tenant_id=t AND subject_person_id=c.subject_person_id;
   RETURN epoch;
 END IF;
 IF c.consent_version<>expected THEN RAISE EXCEPTION 'STALE_VERSION'; END IF;
 UPDATE fm_v14.m01_consents SET status='REVOKED',consent_version=consent_version+1
 WHERE tenant_id=t AND consent_id=cid;
 UPDATE fm_v14.m01_authorization_barriers SET authorization_epoch=authorization_epoch+1,changed_at=clock_timestamp()
 WHERE tenant_id=t AND subject_person_id=c.subject_person_id RETURNING authorization_epoch INTO epoch;
 IF epoch IS NULL THEN RAISE EXCEPTION 'Missing authorization barrier'; END IF;
 INSERT INTO fm_v14.m01_cancellation_signals(tenant_id,subject_person_id,authorization_epoch,consent_id,signal_id)
 VALUES(t,c.subject_person_id,epoch,cid,gen_random_uuid());
 PERFORM fm_v14.emit_local_event(t,cid,c.consent_version+1,'M01','consent','m01.consent.revoked','CONSENT_REVOKED');
 RETURN epoch;
END $$;

CREATE FUNCTION fm_v14.require_hypothesis_evidence() RETURNS trigger LANGUAGE plpgsql
SET search_path=pg_catalog,fm_v14 AS $$
BEGIN
 IF NOT EXISTS(SELECT 1 FROM fm_v14.m04_hypothesis_evidence e
   WHERE e.tenant_id=NEW.tenant_id AND e.hypothesis_id=NEW.hypothesis_id
   AND e.hypothesis_version=NEW.hypothesis_version AND e.subject_person_id=NEW.subject_person_id) THEN
   RAISE EXCEPTION 'Hypothesis requires exact same-subject fact evidence';
 END IF;
 RETURN NEW;
END $$;
CREATE CONSTRAINT TRIGGER hypothesis_evidence_required AFTER INSERT ON m04_clinical_hypotheses
 DEFERRABLE INITIALLY DEFERRED FOR EACH ROW EXECUTE FUNCTION fm_v14.require_hypothesis_evidence();
CREATE TRIGGER evidence_immutable BEFORE UPDATE OR DELETE ON m04_hypothesis_evidence FOR EACH ROW EXECUTE FUNCTION fm_v14.append_only();
CREATE TRIGGER event_identity_immutable BEFORE UPDATE OR DELETE ON m00_event_identity FOR EACH ROW EXECUTE FUNCTION fm_v14.append_only();

-- Every physical table, including partition children, is FORCE RLS.
DO $$ DECLARE t record;
BEGIN
 FOR t IN SELECT c.relname FROM pg_class c JOIN pg_namespace n ON n.oid=c.relnamespace
          WHERE n.nspname='fm_v14' AND c.relkind IN ('r','p') LOOP
   EXECUTE format('ALTER TABLE fm_v14.%I ENABLE ROW LEVEL SECURITY',t.relname);
   EXECUTE format('ALTER TABLE fm_v14.%I FORCE ROW LEVEL SECURITY',t.relname);
 END LOOP;
END $$;
CREATE POLICY knowledge_published ON m16_knowledge_chunks AS RESTRICTIVE FOR SELECT TO fm_v14_m04
 USING(release_state='APPROVED');
CREATE POLICY subject_tenant ON m01_subjects USING(tenant_id=fm_v14.ctx_tenant());
CREATE POLICY account_tenant ON m01_accounts USING(tenant_id=fm_v14.ctx_tenant());
CREATE POLICY barrier_tenant ON m01_authorization_barriers USING(tenant_id=fm_v14.ctx_tenant());
CREATE POLICY consent_tenant ON m01_consents USING(tenant_id=fm_v14.ctx_tenant()
 AND (grantee_actor_ref=fm_v14.ctx_actor() OR pg_has_role(current_user,'fm_v14_m01','member')));
CREATE POLICY signal_tenant ON m01_cancellation_signals USING(tenant_id=fm_v14.ctx_tenant());
CREATE POLICY ttl_tenant ON m02_freshness_policies USING(tenant_id=fm_v14.ctx_tenant());
DO $$ DECLARE t text;
BEGIN
 FOREACH t IN ARRAY ARRAY['m02_hfg_decisions','m02_fact_heads','m02_health_facts','m02_fact_lifecycle_events',
                         'm02_fact_conflict_tickets','m02_fact_conflict_members','m02_fact_conflict_decisions'] LOOP
   EXECUTE format('CREATE POLICY fact_read ON fm_v14.%I FOR SELECT USING(fm_v14.has_scope(tenant_id,subject_person_id,''HEALTH_READ''))',t);
   EXECUTE format('CREATE POLICY fact_insert ON fm_v14.%I FOR INSERT TO fm_v14_m02 WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,''FACT_WRITE''))',t);
 END LOOP;
END $$;
CREATE POLICY head_update ON m02_fact_heads FOR UPDATE TO fm_v14_m02
 USING(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'))
 WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
DO $$ DECLARE t text;
BEGIN
 FOREACH t IN ARRAY ARRAY['m04_tasks','m04_clinical_hypotheses','m04_hypothesis_evidence','m04_tool_invocations'] LOOP
   EXECUTE format('CREATE POLICY runtime_read ON fm_v14.%I FOR SELECT USING(fm_v14.has_scope(tenant_id,subject_person_id,''HEALTH_READ''))',t);
   EXECUTE format('CREATE POLICY runtime_insert ON fm_v14.%I FOR INSERT TO fm_v14_m04 WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,''TASK_RUN''))',t);
 END LOOP;
END $$;
CREATE POLICY task_update ON m04_tasks FOR UPDATE TO fm_v14_m04
 USING(fm_v14.has_scope(tenant_id,subject_person_id,'TASK_RUN')) WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'TASK_RUN'));
CREATE POLICY hypothesis_insert_scope ON m04_clinical_hypotheses AS RESTRICTIVE FOR INSERT TO fm_v14_m04
 WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'HYPOTHESIS_WRITE'));
CREATE POLICY hypothesis_evidence_insert_scope ON m04_hypothesis_evidence AS RESTRICTIVE FOR INSERT TO fm_v14_m04
 WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'HYPOTHESIS_WRITE'));
CREATE POLICY invocation_update ON m04_tool_invocations FOR UPDATE TO fm_v14_m04
 USING(fm_v14.has_scope(tenant_id,subject_person_id,'TASK_RUN')) WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'TASK_RUN'));
DO $$ DECLARE t text;
BEGIN
 FOREACH t IN ARRAY ARRAY['m16_knowledge_chunks','kg_nodes','kg_edges','m00_event_identity','m00_outbox',
 'm00_outbox_default','m00_inbox','m00_audit_log','m00_audit_log_default'] LOOP
   EXECUTE format('CREATE POLICY metadata_tenant ON fm_v14.%I USING(tenant_id=fm_v14.ctx_tenant())',t);
 END LOOP;
END $$;
REVOKE ALL ON ALL TABLES IN SCHEMA fm_v14 FROM PUBLIC;
REVOKE ALL ON ALL SEQUENCES IN SCHEMA fm_v14 FROM PUBLIC;
REVOKE ALL ON ALL FUNCTIONS IN SCHEMA fm_v14 FROM PUBLIC;
GRANT EXECUTE ON FUNCTION fm_v14.ctx_tenant(),fm_v14.ctx_subject(),fm_v14.ctx_actor(),fm_v14.ctx_purpose(),fm_v14.has_scope(uuid,uuid,text)
 TO fm_v14_m01,fm_v14_m02,fm_v14_m04,fm_v14_m00,fm_v14_m16,fm_v14_reader;
GRANT SELECT ON m01_subjects,m01_authorization_barriers,m01_consents
 TO fm_v14_m01,fm_v14_m02,fm_v14_m04,fm_v14_reader;
GRANT INSERT,UPDATE ON m01_subjects,m01_authorization_barriers,m01_consents TO fm_v14_m01;
GRANT SELECT,INSERT,UPDATE ON m01_accounts TO fm_v14_m01;
GRANT SELECT,INSERT ON m01_cancellation_signals TO fm_v14_m01;
GRANT SELECT ON m01_cancellation_signals TO fm_v14_m00,fm_v14_m04;
GRANT SELECT ON m02_freshness_policies TO fm_v14_m02,fm_v14_m04,fm_v14_reader;
-- Freshness policy publication is a separate governance deployment operation,
-- not an application write privilege.
GRANT SELECT ON m02_hfg_decisions,m02_fact_heads,m02_health_facts,m02_fact_lifecycle_events,
 m02_fact_conflict_tickets,m02_fact_conflict_members,m02_fact_conflict_decisions,
 m02_fact_system_history,m02_fact_current_state,m02_candidate_eligible_facts,m02_grade0_candidate_facts,m02_decision_eligible_facts
 TO fm_v14_m02,fm_v14_m04,fm_v14_reader;
GRANT INSERT ON m02_hfg_decisions,m02_fact_heads,m02_health_facts,m02_fact_lifecycle_events,
 m02_fact_conflict_tickets,m02_fact_conflict_members,m02_fact_conflict_decisions TO fm_v14_m02;
GRANT UPDATE(current_version_no) ON m02_fact_heads TO fm_v14_m02;
GRANT USAGE ON SEQUENCE m02_fact_lifecycle_events_event_seq_seq TO fm_v14_m02;
GRANT USAGE ON SEQUENCE m02_fact_conflict_decisions_decision_seq_seq TO fm_v14_m02;
GRANT SELECT,INSERT ON m04_tasks,m04_clinical_hypotheses,m04_hypothesis_evidence,m04_tool_invocations TO fm_v14_m04;
GRANT UPDATE ON m04_tasks,m04_tool_invocations TO fm_v14_m04;
GRANT SELECT,INSERT,UPDATE ON m16_knowledge_chunks,kg_nodes,kg_edges TO fm_v14_m16;
GRANT USAGE ON SEQUENCE m16_knowledge_chunks_search_id_seq TO fm_v14_m16;
GRANT SELECT ON m16_knowledge_chunks,kg_nodes,kg_edges TO fm_v14_m04;
GRANT SELECT,INSERT,UPDATE ON m00_event_identity,m00_outbox,m00_inbox TO fm_v14_m00;
GRANT SELECT,INSERT ON m00_audit_log TO fm_v14_m00;
-- Owner services use M00's local UoW Port. These candidate grants allow only
-- constrained append; no delivery-state updates by M01/M02/M04.
GRANT INSERT ON m00_event_identity,m00_outbox,m00_audit_log TO fm_v14_m01,fm_v14_m02,fm_v14_m04;
GRANT EXECUTE ON FUNCTION fm_v14.emit_local_event(uuid,uuid,bigint,text,text,text,text) TO fm_v14_m01,fm_v14_m02,fm_v14_m04;
GRANT EXECUTE ON FUNCTION fm_v14.revoke_consent(uuid,uuid,bigint) TO fm_v14_m01;

COMMENT ON SCHEMA fm_v14 IS 'S1 candidate only; original schemas unchanged; PG integration NOT_RUN';
COMMENT ON TABLE m02_health_facts IS 'M02/FACT01 single writer; append-only fact versions; TTL is purpose policy not clinical truth';
COMMENT ON TABLE m04_clinical_hypotheses IS 'M04 hypotheses only; no automatic promotion to M02 facts';






















-- BEGIN M08 CANDIDATE ADDITION 1.0; single source, synthetic DB guard inherited.
DO $$ BEGIN
 IF NOT EXISTS(SELECT 1 FROM pg_roles WHERE rolname='fm_v14_m08') THEN
  CREATE ROLE fm_v14_m08 NOLOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT NOBYPASSRLS;
 ELSIF EXISTS(SELECT 1 FROM pg_roles WHERE rolname='fm_v14_m08' AND (rolsuper OR rolbypassrls OR rolcreaterole OR rolcreatedb OR rolcanlogin)) THEN
  RAISE EXCEPTION 'Unsafe existing M08 role';
 END IF;
END $$;
GRANT USAGE ON SCHEMA fm_v14 TO fm_v14_m08;
GRANT EXECUTE ON FUNCTION fm_v14.ctx_tenant(),fm_v14.ctx_subject(),fm_v14.ctx_actor(),fm_v14.ctx_purpose(),fm_v14.has_scope(uuid,uuid,text) TO fm_v14_m08;
GRANT SELECT ON fm_v14.m01_consents,fm_v14.m01_authorization_barriers TO fm_v14_m08;
GRANT SELECT ON fm_v14.m02_decision_eligible_facts,fm_v14.m02_fact_current_state TO fm_v14_m08;
-- Underlying invoker-view relations are explicitly granted, still under FORCE RLS.
GRANT SELECT ON fm_v14.m02_health_facts,fm_v14.m02_fact_heads,fm_v14.m02_fact_lifecycle_events,
 fm_v14.m02_fact_conflict_tickets,fm_v14.m02_fact_conflict_members,fm_v14.m02_fact_conflict_decisions,fm_v14.m02_freshness_policies TO fm_v14_m08;
CREATE TABLE fm_v14.m08_rule_releases (
 tenant_id uuid NOT NULL, release_ref text NOT NULL, release_version bigint NOT NULL CHECK(release_version>0),
 baseline_release_ref text NOT NULL CHECK(baseline_release_ref='ARCH-20261102-V1.4-CANDIDATE'),
 manifest_sha256 text NOT NULL CHECK(manifest_sha256~'^[0-9a-f]{64}$'),
 engine_contract_version text NOT NULL DEFAULT 'M08-1.0',
 environment_scope text NOT NULL CHECK(environment_scope IN ('SYNTHETIC_DEV_SANDBOX_ONLY','PRODUCTION')),
 approval_status text NOT NULL CHECK(approval_status IN ('PROPOSED','SYNTHETIC_TEST_FIXTURE','APPROVED')),
 enabled boolean NOT NULL DEFAULT false, professional_approval_refs text[] NOT NULL DEFAULT '{}',
 signature_ref text, valid_from timestamptz NOT NULL, valid_until timestamptz NOT NULL,
 created_at timestamptz NOT NULL DEFAULT clock_timestamp(), created_by_actor_ref text NOT NULL,
 PRIMARY KEY(tenant_id,release_ref), CHECK(valid_until>valid_from),
 CHECK((approval_status='SYNTHETIC_TEST_FIXTURE')=(environment_scope='SYNTHETIC_DEV_SANDBOX_ONLY')),
 CHECK(environment_scope<>'SYNTHETIC_DEV_SANDBOX_ONLY' OR NOT enabled),
 CHECK(NOT enabled OR (approval_status='APPROVED' AND cardinality(professional_approval_refs)>0 AND signature_ref IS NOT NULL))
);
CREATE TABLE fm_v14.m08_rule_registry (
 tenant_id uuid NOT NULL, release_ref text NOT NULL, rule_id text NOT NULL, rule_version bigint NOT NULL CHECK(rule_version>0),
 rule_kind text NOT NULL CHECK(rule_kind IN ('RED_FLAG','POPULATION','DSSI','UL','EVIDENCE','METRIC_CHANGE','FRESHNESS')),
 source_refs text[] NOT NULL CHECK(cardinality(source_refs)>0), payload_schema_ref text NOT NULL,
 spec_sha256 text NOT NULL CHECK(spec_sha256~'^[0-9a-f]{64}$'),
 PRIMARY KEY(tenant_id,release_ref,rule_id,rule_version),
 UNIQUE(tenant_id,release_ref,rule_id,rule_version,rule_kind),
 FOREIGN KEY(tenant_id,release_ref) REFERENCES fm_v14.m08_rule_releases
);
CREATE TABLE fm_v14.m08_release_seals (
 tenant_id uuid NOT NULL, release_ref text NOT NULL, sealed_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 manifest_verification_receipt_ref text NOT NULL, PRIMARY KEY(tenant_id,release_ref),
 FOREIGN KEY(tenant_id,release_ref) REFERENCES fm_v14.m08_rule_releases
);
CREATE TABLE fm_v14.m08_release_revocations (
 tenant_id uuid NOT NULL, release_ref text NOT NULL, revoked_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 reason_code text NOT NULL, revocation_receipt_ref text NOT NULL, PRIMARY KEY(tenant_id,release_ref),
 FOREIGN KEY(tenant_id,release_ref) REFERENCES fm_v14.m08_rule_releases
);

CREATE TABLE fm_v14.m08_red_flag_rules (
 tenant_id uuid NOT NULL, release_ref text NOT NULL, rule_id text NOT NULL, rule_version bigint NOT NULL,
 rule_kind text NOT NULL DEFAULT 'RED_FLAG' CHECK(rule_kind='RED_FLAG'),
 signal_code text NOT NULL, emergency_route_code text NOT NULL DEFAULT 'LOCAL_EMERGENCY',
 predicate jsonb NOT NULL CHECK(jsonb_typeof(predicate)='object'),
 PRIMARY KEY(tenant_id,release_ref,rule_id,rule_version),
 FOREIGN KEY(tenant_id,release_ref,rule_id,rule_version,rule_kind)
 REFERENCES fm_v14.m08_rule_registry(tenant_id,release_ref,rule_id,rule_version,rule_kind)
);

CREATE TABLE fm_v14.m08_special_population_gates (
 tenant_id uuid NOT NULL, release_ref text NOT NULL, rule_id text NOT NULL, rule_version bigint NOT NULL,
 rule_kind text NOT NULL DEFAULT 'POPULATION' CHECK(rule_kind='POPULATION'),
 population_tag text NOT NULL CHECK(population_tag IN ('CHILD_ADOLESCENT','PERINATAL','COMPLEX_CHRONIC','POLYPHARMACY','SEVERE_HEPATIC_RENAL')),
 predicate jsonb NOT NULL CHECK(jsonb_typeof(predicate)='object'), forbidden_actions text[] NOT NULL, required_roles text[] NOT NULL CHECK(cardinality(required_roles)>0),
 role_bindings jsonb NOT NULL DEFAULT '{}' CHECK(jsonb_typeof(role_bindings)='object'), hard_boundary_codes text[] NOT NULL DEFAULT '{}',
 PRIMARY KEY(tenant_id,release_ref,rule_id,rule_version),
 FOREIGN KEY(tenant_id,release_ref,rule_id,rule_version,rule_kind)
 REFERENCES fm_v14.m08_rule_registry(tenant_id,release_ref,rule_id,rule_version,rule_kind)
);

CREATE TABLE fm_v14.m08_dssi_rules (
 tenant_id uuid NOT NULL, release_ref text NOT NULL, rule_id text NOT NULL, rule_version bigint NOT NULL,
 rule_kind text NOT NULL DEFAULT 'DSSI' CHECK(rule_kind='DSSI'),
 drug_atc text NOT NULL CHECK(drug_atc~'^[A-Z][0-9]{2}[A-Z]{2}[0-9]{2}$'), drug_name text NOT NULL, ingredient_code text NOT NULL,
 route text NOT NULL, formulation_scope text NOT NULL, severity text NOT NULL CHECK(severity IN ('ABSOLUTE_BLOCK','SERIOUS','MODERATE_WINDOW')),
 before_seconds integer CHECK(before_seconds>0), after_seconds integer CHECK(after_seconds>0),
 dose_trigger numeric CHECK(dose_trigger>=0), dose_unit text, required_roles text[] NOT NULL CHECK(cardinality(required_roles)>0),
 CHECK((severity='MODERATE_WINDOW' AND before_seconds IS NOT NULL AND after_seconds IS NOT NULL) OR (severity<>'MODERATE_WINDOW' AND before_seconds IS NULL AND after_seconds IS NULL)),
 CHECK((dose_trigger IS NULL)=(dose_unit IS NULL)),
 PRIMARY KEY(tenant_id,release_ref,rule_id,rule_version),
 FOREIGN KEY(tenant_id,release_ref,rule_id,rule_version,rule_kind)
 REFERENCES fm_v14.m08_rule_registry(tenant_id,release_ref,rule_id,rule_version,rule_kind)
);

CREATE TABLE fm_v14.m08_nutrient_ul_bounds (
 tenant_id uuid NOT NULL, release_ref text NOT NULL, rule_id text NOT NULL, rule_version bigint NOT NULL,
 rule_kind text NOT NULL DEFAULT 'UL' CHECK(rule_kind='UL'),
 nutrient_code text NOT NULL, chemical_form text NOT NULL, jurisdiction text NOT NULL,
 age_min_years integer NOT NULL CHECK(age_min_years>=0), age_max_years_exclusive integer NOT NULL, life_stage text NOT NULL,
 ul_value numeric CHECK(ul_value>0), absence_reason text, unit text NOT NULL,
 basis text NOT NULL CHECK(basis IN ('TOTAL','SUPPLEMENT_FORTIFIED','SUPPLEMENT_MEDICATION')), window_seconds integer NOT NULL CHECK(window_seconds>0),
 CHECK(age_max_years_exclusive>age_min_years), CHECK((ul_value IS NULL)=(absence_reason IS NOT NULL)),
 PRIMARY KEY(tenant_id,release_ref,rule_id,rule_version),
 FOREIGN KEY(tenant_id,release_ref,rule_id,rule_version,rule_kind)
 REFERENCES fm_v14.m08_rule_registry(tenant_id,release_ref,rule_id,rule_version,rule_kind)
);

CREATE TABLE fm_v14.m08_action_evidence_preconditions (
 tenant_id uuid NOT NULL, release_ref text NOT NULL, rule_id text NOT NULL, rule_version bigint NOT NULL,
 rule_kind text NOT NULL DEFAULT 'EVIDENCE' CHECK(rule_kind='EVIDENCE'),
 action_code text NOT NULL, required_metrics text[] NOT NULL, require_medication_inventory boolean NOT NULL DEFAULT false,
 require_exposure_inventory boolean NOT NULL DEFAULT false, require_red_flag_screen boolean NOT NULL DEFAULT false,
 missing_status text NOT NULL DEFAULT 'HOLD_FOR_CLINICIAN' CHECK(missing_status='HOLD_FOR_CLINICIAN'),
 PRIMARY KEY(tenant_id,release_ref,rule_id,rule_version),
 FOREIGN KEY(tenant_id,release_ref,rule_id,rule_version,rule_kind)
 REFERENCES fm_v14.m08_rule_registry(tenant_id,release_ref,rule_id,rule_version,rule_kind)
);

CREATE TABLE fm_v14.m08_metric_change_rules (
 tenant_id uuid NOT NULL, release_ref text NOT NULL, rule_id text NOT NULL, rule_version bigint NOT NULL,
 rule_kind text NOT NULL DEFAULT 'METRIC_CHANGE' CHECK(rule_kind='METRIC_CHANGE'),
 metric_code text NOT NULL, unit text NOT NULL, absolute_rate_ge numeric NOT NULL CHECK(absolute_rate_ge>0),
 min_interval_seconds integer NOT NULL CHECK(min_interval_seconds>0), max_interval_seconds integer NOT NULL,
 CHECK(max_interval_seconds>=min_interval_seconds),
 PRIMARY KEY(tenant_id,release_ref,rule_id,rule_version),
 FOREIGN KEY(tenant_id,release_ref,rule_id,rule_version,rule_kind)
 REFERENCES fm_v14.m08_rule_registry(tenant_id,release_ref,rule_id,rule_version,rule_kind)
);

CREATE TABLE fm_v14.m08_freshness_rules (
 tenant_id uuid NOT NULL, release_ref text NOT NULL, rule_id text NOT NULL, rule_version bigint NOT NULL,
 rule_kind text NOT NULL DEFAULT 'FRESHNESS' CHECK(rule_kind='FRESHNESS'),
 metric_family text NOT NULL, purpose text NOT NULL, source_tier text NOT NULL, sample_context text NOT NULL,
 ttl_seconds bigint CHECK(ttl_seconds>0), no_expiry boolean NOT NULL, half_life_seconds bigint CHECK(half_life_seconds>0),
 CHECK((no_expiry AND ttl_seconds IS NULL) OR (NOT no_expiry AND ttl_seconds IS NOT NULL)),
 PRIMARY KEY(tenant_id,release_ref,rule_id,rule_version),
 FOREIGN KEY(tenant_id,release_ref,rule_id,rule_version,rule_kind)
 REFERENCES fm_v14.m08_rule_registry(tenant_id,release_ref,rule_id,rule_version,rule_kind)
);

CREATE INDEX m08_dssi_lookup ON fm_v14.m08_dssi_rules(tenant_id,release_ref,drug_atc,ingredient_code,route);
CREATE INDEX m08_ul_lookup ON fm_v14.m08_nutrient_ul_bounds(tenant_id,release_ref,nutrient_code,jurisdiction,life_stage);
CREATE INDEX m08_evidence_lookup ON fm_v14.m08_action_evidence_preconditions(tenant_id,release_ref,action_code);
CREATE TABLE fm_v14.m08_eval_receipts (
 tenant_id uuid NOT NULL, subject_person_id uuid NOT NULL, rule_eval_receipt_ref text NOT NULL,
 evaluation_idempotency_key text NOT NULL, input_sha256 text NOT NULL CHECK(input_sha256~'^[0-9a-f]{64}$'),
 output_sha256 text NOT NULL CHECK(output_sha256~'^[0-9a-f]{64}$'),
 requested_release_ref text NOT NULL, requested_manifest_sha256 text NOT NULL CHECK(requested_manifest_sha256~'^[0-9a-f]{64}$'),
 resolved_release_ref text, engine_version text NOT NULL, plan_version_ref uuid NOT NULL, action_ref text NOT NULL,
 authorization_epoch bigint NOT NULL CHECK(authorization_epoch>0), guard_receipt_ref text NOT NULL, purpose text NOT NULL,
 status text NOT NULL CHECK(status IN ('PASS','HOLD_FOR_CLINICIAN','BLOCK_CONTRAINDICATED','EMERGENCY_REDIRECT','WAIT_RULE')),
 matches jsonb NOT NULL CHECK(jsonb_typeof(matches)='array'), population_tags text[] NOT NULL,
 required_roles text[] NOT NULL, suspend_item_refs text[] NOT NULL, safe_message_code text NOT NULL,
 evaluated_at timestamptz NOT NULL, recorded_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 production_usable boolean NOT NULL DEFAULT false,
 PRIMARY KEY(tenant_id,rule_eval_receipt_ref), UNIQUE(tenant_id,subject_person_id,evaluation_idempotency_key),
 UNIQUE(tenant_id,rule_eval_receipt_ref,subject_person_id),
 FOREIGN KEY(tenant_id,subject_person_id) REFERENCES fm_v14.m01_subjects,
 FOREIGN KEY(tenant_id,resolved_release_ref) REFERENCES fm_v14.m08_rule_releases,
 CHECK(rule_eval_receipt_ref~'^m08eval:sha256:[0-9a-f]{64}$'),
 CHECK((status='PASS' AND jsonb_array_length(matches)=0 AND resolved_release_ref IS NOT NULL)
    OR (status<>'PASS' AND jsonb_array_length(matches)>0))
 -- A missing release can still yield an immutable WAIT_RULE receipt.
);
CREATE TABLE fm_v14.m08_eval_receipt_facts (
 tenant_id uuid NOT NULL, subject_person_id uuid NOT NULL, rule_eval_receipt_ref text NOT NULL, fact_version_id uuid NOT NULL,
 PRIMARY KEY(tenant_id,rule_eval_receipt_ref,fact_version_id),
 FOREIGN KEY(tenant_id,rule_eval_receipt_ref,subject_person_id)
 REFERENCES fm_v14.m08_eval_receipts(tenant_id,rule_eval_receipt_ref,subject_person_id),
 FOREIGN KEY(tenant_id,fact_version_id,subject_person_id)
 REFERENCES fm_v14.m02_health_facts(tenant_id,fact_version_id,subject_person_id)
);
CREATE TABLE fm_v14.m08_m02_freshness_bindings (
 tenant_id uuid NOT NULL, policy_id uuid NOT NULL, release_ref text NOT NULL, rule_id text NOT NULL, rule_version bigint NOT NULL,
 rule_kind text NOT NULL DEFAULT 'FRESHNESS' CHECK(rule_kind='FRESHNESS'), projection_receipt_ref text NOT NULL,
 PRIMARY KEY(tenant_id,policy_id),
 FOREIGN KEY(tenant_id,policy_id) REFERENCES fm_v14.m02_freshness_policies,
 FOREIGN KEY(tenant_id,release_ref,rule_id,rule_version,rule_kind)
 REFERENCES fm_v14.m08_rule_registry(tenant_id,release_ref,rule_id,rule_version,rule_kind)
 -- M02 TTL storage is a projection of M08 authority; no independent publication.
);
CREATE FUNCTION fm_v14.m08_no_sealed_insert() RETURNS trigger LANGUAGE plpgsql
 SET search_path=pg_catalog,fm_v14 AS $$ BEGIN
 -- Same release lock is used by seal writers; row visibility requires READ COMMITTED.
 PERFORM 1 FROM fm_v14.m08_rule_releases WHERE tenant_id=NEW.tenant_id AND release_ref=NEW.release_ref FOR UPDATE;
 IF EXISTS(SELECT 1 FROM fm_v14.m08_release_seals WHERE tenant_id=NEW.tenant_id AND release_ref=NEW.release_ref) THEN
  RAISE EXCEPTION 'M08_RELEASE_SEALED'; END IF;
 RETURN NEW;
END $$;
CREATE FUNCTION fm_v14.m08_seal_guard() RETURNS trigger LANGUAGE plpgsql
 SET search_path=pg_catalog,fm_v14 AS $$ BEGIN
 PERFORM 1 FROM fm_v14.m08_rule_releases WHERE tenant_id=NEW.tenant_id AND release_ref=NEW.release_ref FOR UPDATE;
 IF NOT EXISTS(SELECT 1 FROM fm_v14.m08_rule_registry WHERE tenant_id=NEW.tenant_id AND release_ref=NEW.release_ref) THEN
  RAISE EXCEPTION 'EMPTY_M08_RELEASE'; END IF;
 -- Hash/signature and per-kind completeness are verified by the M08 publisher Port,
 -- never inferred from this nonempty SQL guard or from an opaque receipt string.
 RETURN NEW;
END $$;
CREATE TRIGGER m08_seal_check BEFORE INSERT ON fm_v14.m08_release_seals FOR EACH ROW EXECUTE FUNCTION fm_v14.m08_seal_guard();

ALTER TABLE fm_v14.m08_rule_releases ENABLE ROW LEVEL SECURITY;
ALTER TABLE fm_v14.m08_rule_releases FORCE ROW LEVEL SECURITY;
CREATE TRIGGER m08_rule_releases_immutable BEFORE UPDATE OR DELETE ON fm_v14.m08_rule_releases FOR EACH ROW EXECUTE FUNCTION fm_v14.append_only();
REVOKE ALL ON fm_v14.m08_rule_releases FROM PUBLIC;
CREATE POLICY m08_rule_tenant ON fm_v14.m08_rule_releases USING(tenant_id=fm_v14.ctx_tenant());
GRANT SELECT ON fm_v14.m08_rule_releases TO fm_v14_m08,fm_v14_m02,fm_v14_m04;

ALTER TABLE fm_v14.m08_release_seals ENABLE ROW LEVEL SECURITY;
ALTER TABLE fm_v14.m08_release_seals FORCE ROW LEVEL SECURITY;
CREATE TRIGGER m08_release_seals_immutable BEFORE UPDATE OR DELETE ON fm_v14.m08_release_seals FOR EACH ROW EXECUTE FUNCTION fm_v14.append_only();
REVOKE ALL ON fm_v14.m08_release_seals FROM PUBLIC;
CREATE POLICY m08_rule_tenant ON fm_v14.m08_release_seals USING(tenant_id=fm_v14.ctx_tenant());
GRANT SELECT ON fm_v14.m08_release_seals TO fm_v14_m08,fm_v14_m02,fm_v14_m04;

ALTER TABLE fm_v14.m08_release_revocations ENABLE ROW LEVEL SECURITY;
ALTER TABLE fm_v14.m08_release_revocations FORCE ROW LEVEL SECURITY;
CREATE TRIGGER m08_release_revocations_immutable BEFORE UPDATE OR DELETE ON fm_v14.m08_release_revocations FOR EACH ROW EXECUTE FUNCTION fm_v14.append_only();
REVOKE ALL ON fm_v14.m08_release_revocations FROM PUBLIC;
CREATE POLICY m08_rule_tenant ON fm_v14.m08_release_revocations USING(tenant_id=fm_v14.ctx_tenant());
GRANT SELECT ON fm_v14.m08_release_revocations TO fm_v14_m08,fm_v14_m02,fm_v14_m04;

ALTER TABLE fm_v14.m08_rule_registry ENABLE ROW LEVEL SECURITY;
ALTER TABLE fm_v14.m08_rule_registry FORCE ROW LEVEL SECURITY;
CREATE TRIGGER m08_rule_registry_immutable BEFORE UPDATE OR DELETE ON fm_v14.m08_rule_registry FOR EACH ROW EXECUTE FUNCTION fm_v14.append_only();
REVOKE ALL ON fm_v14.m08_rule_registry FROM PUBLIC;
CREATE POLICY m08_rule_tenant ON fm_v14.m08_rule_registry USING(tenant_id=fm_v14.ctx_tenant());
GRANT SELECT ON fm_v14.m08_rule_registry TO fm_v14_m08,fm_v14_m02,fm_v14_m04;
CREATE TRIGGER m08_rule_registry_sealed BEFORE INSERT ON fm_v14.m08_rule_registry FOR EACH ROW EXECUTE FUNCTION fm_v14.m08_no_sealed_insert();

ALTER TABLE fm_v14.m08_red_flag_rules ENABLE ROW LEVEL SECURITY;
ALTER TABLE fm_v14.m08_red_flag_rules FORCE ROW LEVEL SECURITY;
CREATE TRIGGER m08_red_flag_rules_immutable BEFORE UPDATE OR DELETE ON fm_v14.m08_red_flag_rules FOR EACH ROW EXECUTE FUNCTION fm_v14.append_only();
REVOKE ALL ON fm_v14.m08_red_flag_rules FROM PUBLIC;
CREATE POLICY m08_rule_tenant ON fm_v14.m08_red_flag_rules USING(tenant_id=fm_v14.ctx_tenant());
GRANT SELECT ON fm_v14.m08_red_flag_rules TO fm_v14_m08,fm_v14_m02,fm_v14_m04;
CREATE TRIGGER m08_red_flag_rules_sealed BEFORE INSERT ON fm_v14.m08_red_flag_rules FOR EACH ROW EXECUTE FUNCTION fm_v14.m08_no_sealed_insert();

ALTER TABLE fm_v14.m08_special_population_gates ENABLE ROW LEVEL SECURITY;
ALTER TABLE fm_v14.m08_special_population_gates FORCE ROW LEVEL SECURITY;
CREATE TRIGGER m08_special_population_gates_immutable BEFORE UPDATE OR DELETE ON fm_v14.m08_special_population_gates FOR EACH ROW EXECUTE FUNCTION fm_v14.append_only();
REVOKE ALL ON fm_v14.m08_special_population_gates FROM PUBLIC;
CREATE POLICY m08_rule_tenant ON fm_v14.m08_special_population_gates USING(tenant_id=fm_v14.ctx_tenant());
GRANT SELECT ON fm_v14.m08_special_population_gates TO fm_v14_m08,fm_v14_m02,fm_v14_m04;
CREATE TRIGGER m08_special_population_gates_sealed BEFORE INSERT ON fm_v14.m08_special_population_gates FOR EACH ROW EXECUTE FUNCTION fm_v14.m08_no_sealed_insert();

ALTER TABLE fm_v14.m08_dssi_rules ENABLE ROW LEVEL SECURITY;
ALTER TABLE fm_v14.m08_dssi_rules FORCE ROW LEVEL SECURITY;
CREATE TRIGGER m08_dssi_rules_immutable BEFORE UPDATE OR DELETE ON fm_v14.m08_dssi_rules FOR EACH ROW EXECUTE FUNCTION fm_v14.append_only();
REVOKE ALL ON fm_v14.m08_dssi_rules FROM PUBLIC;
CREATE POLICY m08_rule_tenant ON fm_v14.m08_dssi_rules USING(tenant_id=fm_v14.ctx_tenant());
GRANT SELECT ON fm_v14.m08_dssi_rules TO fm_v14_m08,fm_v14_m02,fm_v14_m04;
CREATE TRIGGER m08_dssi_rules_sealed BEFORE INSERT ON fm_v14.m08_dssi_rules FOR EACH ROW EXECUTE FUNCTION fm_v14.m08_no_sealed_insert();

ALTER TABLE fm_v14.m08_nutrient_ul_bounds ENABLE ROW LEVEL SECURITY;
ALTER TABLE fm_v14.m08_nutrient_ul_bounds FORCE ROW LEVEL SECURITY;
CREATE TRIGGER m08_nutrient_ul_bounds_immutable BEFORE UPDATE OR DELETE ON fm_v14.m08_nutrient_ul_bounds FOR EACH ROW EXECUTE FUNCTION fm_v14.append_only();
REVOKE ALL ON fm_v14.m08_nutrient_ul_bounds FROM PUBLIC;
CREATE POLICY m08_rule_tenant ON fm_v14.m08_nutrient_ul_bounds USING(tenant_id=fm_v14.ctx_tenant());
GRANT SELECT ON fm_v14.m08_nutrient_ul_bounds TO fm_v14_m08,fm_v14_m02,fm_v14_m04;
CREATE TRIGGER m08_nutrient_ul_bounds_sealed BEFORE INSERT ON fm_v14.m08_nutrient_ul_bounds FOR EACH ROW EXECUTE FUNCTION fm_v14.m08_no_sealed_insert();

ALTER TABLE fm_v14.m08_action_evidence_preconditions ENABLE ROW LEVEL SECURITY;
ALTER TABLE fm_v14.m08_action_evidence_preconditions FORCE ROW LEVEL SECURITY;
CREATE TRIGGER m08_action_evidence_preconditions_immutable BEFORE UPDATE OR DELETE ON fm_v14.m08_action_evidence_preconditions FOR EACH ROW EXECUTE FUNCTION fm_v14.append_only();
REVOKE ALL ON fm_v14.m08_action_evidence_preconditions FROM PUBLIC;
CREATE POLICY m08_rule_tenant ON fm_v14.m08_action_evidence_preconditions USING(tenant_id=fm_v14.ctx_tenant());
GRANT SELECT ON fm_v14.m08_action_evidence_preconditions TO fm_v14_m08,fm_v14_m02,fm_v14_m04;
CREATE TRIGGER m08_action_evidence_preconditions_sealed BEFORE INSERT ON fm_v14.m08_action_evidence_preconditions FOR EACH ROW EXECUTE FUNCTION fm_v14.m08_no_sealed_insert();

ALTER TABLE fm_v14.m08_metric_change_rules ENABLE ROW LEVEL SECURITY;
ALTER TABLE fm_v14.m08_metric_change_rules FORCE ROW LEVEL SECURITY;
CREATE TRIGGER m08_metric_change_rules_immutable BEFORE UPDATE OR DELETE ON fm_v14.m08_metric_change_rules FOR EACH ROW EXECUTE FUNCTION fm_v14.append_only();
REVOKE ALL ON fm_v14.m08_metric_change_rules FROM PUBLIC;
CREATE POLICY m08_rule_tenant ON fm_v14.m08_metric_change_rules USING(tenant_id=fm_v14.ctx_tenant());
GRANT SELECT ON fm_v14.m08_metric_change_rules TO fm_v14_m08,fm_v14_m02,fm_v14_m04;
CREATE TRIGGER m08_metric_change_rules_sealed BEFORE INSERT ON fm_v14.m08_metric_change_rules FOR EACH ROW EXECUTE FUNCTION fm_v14.m08_no_sealed_insert();

ALTER TABLE fm_v14.m08_freshness_rules ENABLE ROW LEVEL SECURITY;
ALTER TABLE fm_v14.m08_freshness_rules FORCE ROW LEVEL SECURITY;
CREATE TRIGGER m08_freshness_rules_immutable BEFORE UPDATE OR DELETE ON fm_v14.m08_freshness_rules FOR EACH ROW EXECUTE FUNCTION fm_v14.append_only();
REVOKE ALL ON fm_v14.m08_freshness_rules FROM PUBLIC;
CREATE POLICY m08_rule_tenant ON fm_v14.m08_freshness_rules USING(tenant_id=fm_v14.ctx_tenant());
GRANT SELECT ON fm_v14.m08_freshness_rules TO fm_v14_m08,fm_v14_m02,fm_v14_m04;
CREATE TRIGGER m08_freshness_rules_sealed BEFORE INSERT ON fm_v14.m08_freshness_rules FOR EACH ROW EXECUTE FUNCTION fm_v14.m08_no_sealed_insert();

ALTER TABLE fm_v14.m08_m02_freshness_bindings ENABLE ROW LEVEL SECURITY;
ALTER TABLE fm_v14.m08_m02_freshness_bindings FORCE ROW LEVEL SECURITY;
CREATE TRIGGER m08_m02_freshness_bindings_immutable BEFORE UPDATE OR DELETE ON fm_v14.m08_m02_freshness_bindings FOR EACH ROW EXECUTE FUNCTION fm_v14.append_only();
REVOKE ALL ON fm_v14.m08_m02_freshness_bindings FROM PUBLIC;
CREATE POLICY m08_rule_tenant ON fm_v14.m08_m02_freshness_bindings USING(tenant_id=fm_v14.ctx_tenant());
GRANT SELECT ON fm_v14.m08_m02_freshness_bindings TO fm_v14_m08,fm_v14_m02,fm_v14_m04;

ALTER TABLE fm_v14.m08_eval_receipts ENABLE ROW LEVEL SECURITY;
ALTER TABLE fm_v14.m08_eval_receipts FORCE ROW LEVEL SECURITY;
CREATE TRIGGER m08_eval_receipts_immutable BEFORE UPDATE OR DELETE ON fm_v14.m08_eval_receipts FOR EACH ROW EXECUTE FUNCTION fm_v14.append_only();
REVOKE ALL ON fm_v14.m08_eval_receipts FROM PUBLIC;
CREATE POLICY m08_receipt_read ON fm_v14.m08_eval_receipts FOR SELECT USING(fm_v14.has_scope(tenant_id,subject_person_id,'HEALTH_READ'));
CREATE POLICY m08_receipt_write ON fm_v14.m08_eval_receipts FOR INSERT TO fm_v14_m08 WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'TASK_RUN'));
GRANT SELECT ON fm_v14.m08_eval_receipts TO fm_v14_m08,fm_v14_m04,fm_v14_reader;
GRANT INSERT ON fm_v14.m08_eval_receipts TO fm_v14_m08;

ALTER TABLE fm_v14.m08_eval_receipt_facts ENABLE ROW LEVEL SECURITY;
ALTER TABLE fm_v14.m08_eval_receipt_facts FORCE ROW LEVEL SECURITY;
CREATE TRIGGER m08_eval_receipt_facts_immutable BEFORE UPDATE OR DELETE ON fm_v14.m08_eval_receipt_facts FOR EACH ROW EXECUTE FUNCTION fm_v14.append_only();
REVOKE ALL ON fm_v14.m08_eval_receipt_facts FROM PUBLIC;
CREATE POLICY m08_receipt_read ON fm_v14.m08_eval_receipt_facts FOR SELECT USING(fm_v14.has_scope(tenant_id,subject_person_id,'HEALTH_READ'));
CREATE POLICY m08_receipt_write ON fm_v14.m08_eval_receipt_facts FOR INSERT TO fm_v14_m08 WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'TASK_RUN'));
GRANT SELECT ON fm_v14.m08_eval_receipt_facts TO fm_v14_m08,fm_v14_m04,fm_v14_reader;
GRANT INSERT ON fm_v14.m08_eval_receipt_facts TO fm_v14_m08;
REVOKE ALL ON FUNCTION fm_v14.m08_no_sealed_insert(),fm_v14.m08_seal_guard() FROM PUBLIC;
-- END M08 CANDIDATE ADDITION













-- BEGIN M16 M03 CANDIDATE 1.0
-- The inherited synthetic DB guard applies. This is not a production migration.
DO $$ DECLARE r text; BEGIN
 FOREACH r IN ARRAY ARRAY['fm_v14_m03','fm_v14_m16_publisher'] LOOP
  IF NOT EXISTS(SELECT 1 FROM pg_roles WHERE rolname=r) THEN
   EXECUTE format('CREATE ROLE %I NOLOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT NOBYPASSRLS',r);
  ELSIF EXISTS(SELECT 1 FROM pg_roles WHERE rolname=r AND (rolsuper OR rolbypassrls OR rolcanlogin OR rolcreatedb OR rolcreaterole)) THEN
   RAISE EXCEPTION 'Unsafe M03/M16 candidate role: %',r;
  END IF;
 END LOOP;
END $$;
GRANT USAGE ON SCHEMA fm_v14 TO fm_v14_m03,fm_v14_m16_publisher;
GRANT EXECUTE ON FUNCTION fm_v14.ctx_tenant(),fm_v14.ctx_subject(),fm_v14.ctx_actor(),fm_v14.ctx_purpose(),fm_v14.has_scope(uuid,uuid,text)
 TO fm_v14_m03,fm_v14_m16_publisher;
CREATE TABLE fm_v14.m16_knowledge_releases (
 tenant_id uuid NOT NULL, release_ref text NOT NULL, release_version bigint NOT NULL CHECK(release_version>0),
 baseline_release_ref text NOT NULL CHECK(baseline_release_ref='ARCH-20261102-V1.4-CANDIDATE'),
 environment_scope text NOT NULL CHECK(environment_scope IN ('PRODUCTION','SYNTHETIC_DEV_SANDBOX_ONLY')),
 approval_status text NOT NULL CHECK(approval_status IN ('PROPOSED','APPROVED','SYNTHETIC_TEST_FIXTURE')),
 enabled boolean NOT NULL DEFAULT false, manifest_sha256 text NOT NULL CHECK(manifest_sha256~'^[0-9a-f]{64}$'),
 manifest_artifact_ref text NOT NULL, expert_approval_refs text[] NOT NULL DEFAULT '{}', signature_ref text,
 valid_from timestamptz NOT NULL, valid_until timestamptz NOT NULL, created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 PRIMARY KEY(tenant_id,release_ref), CHECK(valid_until>valid_from),
 CHECK((environment_scope='SYNTHETIC_DEV_SANDBOX_ONLY')=(approval_status='SYNTHETIC_TEST_FIXTURE')),
 CHECK(environment_scope<>'SYNTHETIC_DEV_SANDBOX_ONLY' OR NOT enabled),
 CHECK(NOT enabled OR (approval_status='APPROVED' AND signature_ref IS NOT NULL AND cardinality(expert_approval_refs)>0))
);
CREATE TABLE fm_v14.m16_release_seals (
 tenant_id uuid NOT NULL, release_ref text NOT NULL, verification_receipt_ref text NOT NULL,
 sealed_at timestamptz NOT NULL DEFAULT clock_timestamp(), PRIMARY KEY(tenant_id,release_ref),
 FOREIGN KEY(tenant_id,release_ref) REFERENCES fm_v14.m16_knowledge_releases
);
CREATE TABLE fm_v14.m16_release_revocations (
 tenant_id uuid NOT NULL, release_ref text NOT NULL, reason_code text NOT NULL, revocation_receipt_ref text NOT NULL,
 revoked_at timestamptz NOT NULL DEFAULT clock_timestamp(), PRIMARY KEY(tenant_id,release_ref),
 FOREIGN KEY(tenant_id,release_ref) REFERENCES fm_v14.m16_knowledge_releases
);
CREATE TABLE fm_v14.m16_evidence_sources (
 tenant_id uuid NOT NULL, release_ref text NOT NULL, source_ref text NOT NULL, source_version text NOT NULL,
 canonical_url text NOT NULL, source_content_sha256 text NOT NULL CHECK(source_content_sha256~'^[0-9a-f]{64}$'),
 publisher text NOT NULL, study_design text NOT NULL, retraction_checked_at timestamptz NOT NULL,
 source_snapshot_ref text NOT NULL, publication_date date, license_ref text NOT NULL,
 PRIMARY KEY(tenant_id,release_ref,source_ref),
 FOREIGN KEY(tenant_id,release_ref) REFERENCES fm_v14.m16_knowledge_releases
 -- A source listing or PubMed indexing alone is not expert evidence approval.
);
CREATE TABLE fm_v14.m16_m08_safety_bindings (
 tenant_id uuid NOT NULL, release_ref text NOT NULL, binding_ref text NOT NULL, requested_rule_id text NOT NULL,
 resolution_status text NOT NULL CHECK(resolution_status IN ('UNRESOLVED','RESOLVED')),
 resolved_m08_release_ref text, resolved_rule_id text, resolved_rule_version bigint,
 PRIMARY KEY(tenant_id,release_ref,binding_ref),
 FOREIGN KEY(tenant_id,release_ref) REFERENCES fm_v14.m16_knowledge_releases,
 FOREIGN KEY(tenant_id,resolved_m08_release_ref,resolved_rule_id,resolved_rule_version)
 REFERENCES fm_v14.m08_rule_registry(tenant_id,release_ref,rule_id,rule_version),
 CHECK((resolution_status='UNRESOLVED' AND resolved_m08_release_ref IS NULL AND resolved_rule_id IS NULL AND resolved_rule_version IS NULL)
 OR (resolution_status='RESOLVED' AND resolved_m08_release_ref IS NOT NULL AND resolved_rule_id=requested_rule_id AND resolved_rule_version>0))
);
CREATE TABLE fm_v14.m16_kg_nodes (
 tenant_id uuid NOT NULL, release_ref text NOT NULL, node_id uuid NOT NULL, canonical_code text NOT NULL,
 node_type text NOT NULL CHECK(node_type IN ('METABOLITE','ENZYME','GENE_LOCUS','COFACTOR','METRIC','MICROBIAL_TAXON',
 'PHENOTYPE','INTERVENTION','REACTION','PROCESS','TRANSPORTER','SAFETY_CONDITION','HORMONE')),
 label text NOT NULL, pathway_codes text[] NOT NULL CHECK(cardinality(pathway_codes)>0), metric_code text,
 evidence_source_ref text NOT NULL, caution text, clinical_use text NOT NULL DEFAULT 'MECHANISTIC_CONTEXT_ONLY',
 PRIMARY KEY(tenant_id,release_ref,node_id), UNIQUE(tenant_id,release_ref,canonical_code),
 FOREIGN KEY(tenant_id,release_ref) REFERENCES fm_v14.m16_knowledge_releases,
 FOREIGN KEY(tenant_id,release_ref,evidence_source_ref) REFERENCES fm_v14.m16_evidence_sources,
 CHECK((node_type='METRIC')=(metric_code IS NOT NULL))
 -- Deliberately no subject, fact value, diagnosis, patient probability or dose fields.
);
CREATE TABLE fm_v14.m16_kg_edges (
 tenant_id uuid NOT NULL, release_ref text NOT NULL, edge_id uuid NOT NULL,
 from_node_id uuid NOT NULL, to_node_id uuid NOT NULL, relation_type text NOT NULL, pathway_code text NOT NULL,
 enzyme_node_id uuid, evidence_source_ref text NOT NULL,
 evidence_tier text NOT NULL CHECK(evidence_tier IN ('EVIDENCE_TIER_A','EVIDENCE_TIER_B','EVIDENCE_TIER_C')),
 grade_level text NOT NULL CHECK(grade_level IN ('HIGH','MODERATE','LOW','VERY_LOW','NOT_ASSESSED')),
 edge_semantics text NOT NULL CHECK(edge_semantics IN ('BIOCHEMICAL','ASSOCIATION','ACTION_PREREQUISITE','SAFETY_CONSTRAINT')),
 condition_code text, m08_rule_binding_ref text, clinical_causality_claim boolean NOT NULL DEFAULT false CHECK(NOT clinical_causality_claim),
 PRIMARY KEY(tenant_id,release_ref,edge_id),
 FOREIGN KEY(tenant_id,release_ref,from_node_id) REFERENCES fm_v14.m16_kg_nodes,
 FOREIGN KEY(tenant_id,release_ref,to_node_id) REFERENCES fm_v14.m16_kg_nodes,
 FOREIGN KEY(tenant_id,release_ref,enzyme_node_id) REFERENCES fm_v14.m16_kg_nodes,
 FOREIGN KEY(tenant_id,release_ref,evidence_source_ref) REFERENCES fm_v14.m16_evidence_sources,
 FOREIGN KEY(tenant_id,release_ref,m08_rule_binding_ref) REFERENCES fm_v14.m16_m08_safety_bindings,
 CHECK(edge_semantics NOT IN ('ACTION_PREREQUISITE','SAFETY_CONSTRAINT') OR m08_rule_binding_ref IS NOT NULL)
);
CREATE INDEX m16_edge_out ON fm_v14.m16_kg_edges(tenant_id,release_ref,from_node_id,pathway_code,relation_type);
CREATE INDEX m16_edge_in ON fm_v14.m16_kg_edges(tenant_id,release_ref,to_node_id,pathway_code,relation_type);
CREATE INDEX m16_node_pathways ON fm_v14.m16_kg_nodes USING gin(pathway_codes);
CREATE TABLE fm_v14.m16_kb_canonical_chunks (
 search_id bigint GENERATED ALWAYS AS IDENTITY UNIQUE,
 tenant_id uuid NOT NULL, release_ref text NOT NULL, chunk_id uuid NOT NULL, source_ref text NOT NULL,
 source_version text NOT NULL, content text NOT NULL CHECK(length(content) BETWEEN 1 AND 16000),
 content_sha256 text NOT NULL CHECK(content_sha256~'^[0-9a-f]{64}$'), excerpt_locator text NOT NULL,
 study_design text NOT NULL CHECK(study_design IN ('CLINICAL_GUIDELINE','HUMAN_RCT','HUMAN_COHORT','HUMAN_ASSAY_VALIDATION',
 'BIOCHEMICAL_MECHANISM','MECHANISTIC_REVIEW','MECHANISM_DATABASE','EXPERT_CONSENSUS','EXPERT_REFERENCE','SOCIETY_REFERENCE')),
 evidence_tier text NOT NULL CHECK(evidence_tier IN ('EVIDENCE_TIER_A','EVIDENCE_TIER_B','EVIDENCE_TIER_C')),
 grade_level text NOT NULL CHECK(grade_level IN ('HIGH','MODERATE','LOW','VERY_LOW','NOT_ASSESSED')),
 population_scope_codes text[] NOT NULL CHECK(cardinality(population_scope_codes)>0), exclusion_scope_codes text[] NOT NULL DEFAULT '{}',
 claim_scope_code text NOT NULL, jurisdiction text NOT NULL, language text NOT NULL,
 curation_decision_ref text NOT NULL, non_personal_content boolean NOT NULL CHECK(non_personal_content),
 CHECK(study_design IN ('CLINICAL_GUIDELINE','HUMAN_RCT','HUMAN_COHORT','HUMAN_ASSAY_VALIDATION') OR evidence_tier='EVIDENCE_TIER_C'),
 CHECK(evidence_tier<>'EVIDENCE_TIER_A' OR study_design='CLINICAL_GUIDELINE'),
 PRIMARY KEY(tenant_id,release_ref,chunk_id), FOREIGN KEY(tenant_id,release_ref) REFERENCES fm_v14.m16_knowledge_releases,
 FOREIGN KEY(tenant_id,release_ref,source_ref) REFERENCES fm_v14.m16_evidence_sources
);
CREATE INDEX m16_canonical_population ON fm_v14.m16_kb_canonical_chunks USING gin(population_scope_codes);
CREATE TABLE fm_v14.m16_edge_evidence (
 tenant_id uuid NOT NULL, release_ref text NOT NULL, edge_id uuid NOT NULL, source_ref text NOT NULL,
 excerpt_locator text NOT NULL, supporting_claim_code text NOT NULL,
 PRIMARY KEY(tenant_id,release_ref,edge_id,source_ref,excerpt_locator),
 FOREIGN KEY(tenant_id,release_ref,edge_id) REFERENCES fm_v14.m16_kg_edges,
 FOREIGN KEY(tenant_id,release_ref,source_ref) REFERENCES fm_v14.m16_evidence_sources
);
CREATE TABLE fm_v14.m16_kb_staging_quarantine (
 tenant_id uuid NOT NULL, quarantine_id uuid NOT NULL, source_url text NOT NULL, source_external_id text,
 content_sha256 text NOT NULL CHECK(content_sha256~'^[0-9a-f]{64}$'), sanitized_content_ref text NOT NULL,
 retrieval_policy_ref text NOT NULL, scrubber_receipt_ref text NOT NULL, fetched_at timestamptz NOT NULL,
 status text NOT NULL DEFAULT 'PENDING_EXPERT_CURATION' CHECK(status='PENDING_EXPERT_CURATION'),
 eligible_for_rag boolean NOT NULL DEFAULT false CHECK(NOT eligible_for_rag),
 executable_instructions_allowed boolean NOT NULL DEFAULT false CHECK(NOT executable_instructions_allowed),
 PRIMARY KEY(tenant_id,quarantine_id), UNIQUE(tenant_id,content_sha256,source_url)
 -- No embedding column, graph FK, auto-publish trigger or retrieval-model grant.
);
CREATE TABLE fm_v14.m16_curation_decisions (
 tenant_id uuid NOT NULL, decision_ref text NOT NULL, quarantine_id uuid NOT NULL,
 professional_review_decision_ref text NOT NULL, reviewer_qualification_ref text NOT NULL,
 decision text NOT NULL CHECK(decision IN ('APPROVED_FOR_NEW_RELEASE','REJECTED','NEEDS_REVISION')),
 approved_content_sha256 text NOT NULL CHECK(approved_content_sha256~'^[0-9a-f]{64}$'),
 target_release_ref text, decided_at timestamptz NOT NULL,
 PRIMARY KEY(tenant_id,decision_ref), FOREIGN KEY(tenant_id,quarantine_id) REFERENCES fm_v14.m16_kb_staging_quarantine,
 FOREIGN KEY(tenant_id,target_release_ref) REFERENCES fm_v14.m16_knowledge_releases
 -- A reference to M17, never a second authoritative ProfessionalReviewDecision.
);
ALTER TABLE fm_v14.m16_kb_canonical_chunks ADD FOREIGN KEY(tenant_id,curation_decision_ref)
 REFERENCES fm_v14.m16_curation_decisions(tenant_id,decision_ref);
CREATE FUNCTION fm_v14.m16_curation_guard() RETURNS trigger LANGUAGE plpgsql SET search_path=pg_catalog,fm_v14 AS $$
BEGIN
 IF NOT EXISTS(SELECT 1 FROM fm_v14.m16_curation_decisions d WHERE d.tenant_id=NEW.tenant_id
  AND d.decision_ref=NEW.curation_decision_ref AND d.decision='APPROVED_FOR_NEW_RELEASE'
  AND d.target_release_ref=NEW.release_ref AND d.approved_content_sha256=NEW.content_sha256) THEN
  RAISE EXCEPTION 'M16_CURATION_CONTENT_OR_RELEASE_MISMATCH'; END IF;
 RETURN NEW;
END $$;
CREATE TRIGGER m16_chunk_curation BEFORE INSERT ON fm_v14.m16_kb_canonical_chunks
 FOR EACH ROW EXECUTE FUNCTION fm_v14.m16_curation_guard();
CREATE TABLE fm_v14.m04_pathway_hypothesis_assessments (
 tenant_id uuid NOT NULL, subject_person_id uuid NOT NULL, hypothesis_id uuid NOT NULL, hypothesis_version bigint NOT NULL,
 pathway_code text NOT NULL, knowledge_release_ref text NOT NULL, graph_path_edge_refs uuid[] NOT NULL CHECK(cardinality(graph_path_edge_refs)>0),
 retrieval_receipt_ref text NOT NULL, m07_ratio_receipt_refs text[] NOT NULL DEFAULT '{}', m08_rule_eval_receipt_ref text NOT NULL,
 evidence_tier text NOT NULL CHECK(evidence_tier IN ('EVIDENCE_TIER_A','EVIDENCE_TIER_B','EVIDENCE_TIER_C')),
 grade_level text NOT NULL CHECK(grade_level IN ('HIGH','MODERATE','LOW','VERY_LOW','NOT_ASSESSED')),
 independent_observation_groups integer NOT NULL CHECK(independent_observation_groups>0),
 abnormality_severity text NOT NULL CHECK(abnormality_severity IN ('MILD','SIGNIFICANT','UNKNOWN')),
 confidence_band text NOT NULL CHECK(confidence_band IN ('MECHANISM_ONLY','LOW','MODERATE','HIGH')),
 intervention_target text NOT NULL CHECK(intervention_target IN ('NONE','SUPPLEMENT_CANDIDATE')),
 alternative_explanation_refs text[] NOT NULL CHECK(cardinality(alternative_explanation_refs)>0),
 is_diagnosis boolean NOT NULL DEFAULT false CHECK(NOT is_diagnosis),
 PRIMARY KEY(tenant_id,hypothesis_id,hypothesis_version),
 FOREIGN KEY(tenant_id,hypothesis_id,hypothesis_version,subject_person_id)
 REFERENCES fm_v14.m04_clinical_hypotheses(tenant_id,hypothesis_id,hypothesis_version,subject_person_id),
 FOREIGN KEY(tenant_id,knowledge_release_ref) REFERENCES fm_v14.m16_knowledge_releases,
 FOREIGN KEY(tenant_id,m08_rule_eval_receipt_ref,subject_person_id)
 REFERENCES fm_v14.m08_eval_receipts(tenant_id,rule_eval_receipt_ref,subject_person_id),
 CHECK(evidence_tier<>'EVIDENCE_TIER_C' OR confidence_band IN ('MECHANISM_ONLY','LOW')),
 CHECK(confidence_band<>'HIGH' OR (independent_observation_groups>=2 AND abnormality_severity='SIGNIFICANT')),
 CHECK(intervention_target<>'SUPPLEMENT_CANDIDATE' OR confidence_band<>'HIGH' OR grade_level IN ('HIGH','MODERATE'))
);
CREATE FUNCTION fm_v14.m16_lock_release() RETURNS trigger LANGUAGE plpgsql SET search_path=pg_catalog,fm_v14 AS $$
BEGIN
 PERFORM pg_advisory_xact_lock(hashtextextended(NEW.tenant_id::text||':'||NEW.release_ref,0));
 IF TG_TABLE_NAME<>'m16_release_seals' AND EXISTS(SELECT 1 FROM fm_v14.m16_release_seals WHERE tenant_id=NEW.tenant_id AND release_ref=NEW.release_ref) THEN
  RAISE EXCEPTION 'M16_RELEASE_SEALED'; END IF;
 RETURN NEW;
END $$;
CREATE OR REPLACE FUNCTION fm_v14.m16_release_active(t uuid,r text) RETURNS boolean LANGUAGE sql STABLE
 SET search_path=pg_catalog,fm_v14 AS $$
 SELECT EXISTS(SELECT 1 FROM fm_v14.m16_knowledge_releases k
  JOIN fm_v14.m16_release_seals s USING(tenant_id,release_ref)
  WHERE k.tenant_id=t AND k.release_ref=r
   AND k.valid_from<=statement_timestamp() AND statement_timestamp()<k.valid_until
   AND (
     (k.environment_scope='PRODUCTION' AND k.approval_status='APPROVED' AND k.enabled)
     OR
     (k.environment_scope='SYNTHETIC_DEV_SANDBOX_ONLY'
      AND k.approval_status='SYNTHETIC_TEST_FIXTURE' AND NOT k.enabled
      AND current_database() ~ '^fm_v14_synthetic_[a-z0-9_]+$'
      AND current_setting('fm_v14.synthetic_path_query',true)='on'
      AND (pg_has_role(current_user,'fm_v14_m04','member')
           OR pg_has_role(current_user,'fm_v14_m16','member')))
   )
   AND NOT EXISTS(SELECT 1 FROM fm_v14.m16_release_revocations v
                  WHERE v.tenant_id=t AND v.release_ref=r))
$$;
-- Application RAG reads only this security-invoker view and a current release gate.
CREATE VIEW fm_v14.m16_rag_eligible_chunks WITH(security_invoker=true) AS
 SELECT c.* FROM fm_v14.m16_kb_canonical_chunks c WHERE fm_v14.m16_release_active(c.tenant_id,c.release_ref);
-- Legacy candidate tables are frozen historical structures, not a second live graph/corpus.
REVOKE INSERT,UPDATE,DELETE ON fm_v14.kg_nodes,fm_v14.kg_edges,fm_v14.m16_knowledge_chunks FROM fm_v14_m16;
REVOKE SELECT ON fm_v14.kg_nodes,fm_v14.kg_edges,fm_v14.m16_knowledge_chunks FROM fm_v14_m16,fm_v14_m04;
GRANT SELECT ON fm_v14.kg_nodes,fm_v14.kg_edges,fm_v14.m16_knowledge_chunks TO fm_v14_m16_publisher;
CREATE VIEW fm_v14.m16_kg_nodes_legacy_projection WITH(security_invoker=true) AS
 SELECT tenant_id,node_id,node_type,canonical_code,release_ref AS graph_release_ref,
 ARRAY[evidence_source_ref] AS evidence_refs FROM fm_v14.m16_kg_nodes WHERE fm_v14.m16_release_active(tenant_id,release_ref);
CREATE VIEW fm_v14.m16_kg_edges_legacy_projection WITH(security_invoker=true) AS
 SELECT tenant_id,edge_id,from_node_id,to_node_id,relation_type,release_ref AS graph_release_ref,
 ARRAY[evidence_source_ref] AS evidence_refs FROM fm_v14.m16_kg_edges WHERE fm_v14.m16_release_active(tenant_id,release_ref);
CREATE VIEW fm_v14.m03_person_profile_base WITH(security_invoker=true) AS
 SELECT s.tenant_id,s.subject_person_id,s.subject_ref,s.subject_version,
 ARRAY(SELECT f.fact_version_id FROM fm_v14.m02_decision_eligible_facts f
       WHERE f.tenant_id=s.tenant_id AND f.subject_person_id=s.subject_person_id
       ORDER BY f.metric_code,f.effective_time NULLS LAST,f.fact_version_id) AS decision_eligible_fact_version_refs
 FROM fm_v14.m01_subjects s WHERE fm_v14.has_scope(s.tenant_id,s.subject_person_id,'HEALTH_READ');
CREATE VIEW fm_v14.m03_current_trend_points WITH(security_invoker=true) AS
 SELECT tenant_id,subject_person_id,fact_id,fact_version_id,version_no,metric_code,normalized_value,normalized_unit,
 effective_time,effective_date,effective_time_precision,recorded_time,source_context_ref
 FROM fm_v14.m02_decision_eligible_facts;
-- No M03 authoritative profile, snapshot, goal, plan, hypothesis or patient-state table.
GRANT SELECT ON fm_v14.m01_subjects,fm_v14.m01_consents,fm_v14.m01_authorization_barriers,
 fm_v14.m02_health_facts,fm_v14.m02_fact_heads,fm_v14.m02_fact_lifecycle_events,fm_v14.m02_freshness_policies,
 fm_v14.m02_fact_conflict_tickets,fm_v14.m02_fact_conflict_members,fm_v14.m02_fact_conflict_decisions,
 fm_v14.m02_fact_current_state,fm_v14.m02_fact_system_history,fm_v14.m02_decision_eligible_facts,
 fm_v14.m03_person_profile_base,fm_v14.m03_current_trend_points TO fm_v14_m03;
DO $$ DECLARE t text; BEGIN
 FOREACH t IN ARRAY ARRAY['m16_knowledge_releases','m16_release_seals','m16_release_revocations','m16_evidence_sources',
 'm16_m08_safety_bindings','m16_kg_nodes','m16_kg_edges','m16_kb_canonical_chunks','m16_edge_evidence',
 'm16_kb_staging_quarantine','m16_curation_decisions','m04_pathway_hypothesis_assessments'] LOOP
  EXECUTE format('ALTER TABLE fm_v14.%I ENABLE ROW LEVEL SECURITY',t);
  EXECUTE format('ALTER TABLE fm_v14.%I FORCE ROW LEVEL SECURITY',t);
  EXECUTE format('CREATE TRIGGER %I BEFORE UPDATE OR DELETE ON fm_v14.%I FOR EACH ROW EXECUTE FUNCTION fm_v14.append_only()',t||'_immutable',t);
  EXECUTE format('REVOKE ALL ON fm_v14.%I FROM PUBLIC',t);
  IF t='m04_pathway_hypothesis_assessments' THEN
   EXECUTE format('CREATE POLICY assessment_read ON fm_v14.%I FOR SELECT USING(fm_v14.has_scope(tenant_id,subject_person_id,''HEALTH_READ''))',t);
   EXECUTE format('CREATE POLICY assessment_insert ON fm_v14.%I FOR INSERT TO fm_v14_m04 WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,''HYPOTHESIS_WRITE''))',t);
   EXECUTE format('GRANT SELECT,INSERT ON fm_v14.%I TO fm_v14_m04',t);
  ELSE
   EXECUTE format('CREATE POLICY m16_tenant ON fm_v14.%I USING(tenant_id=fm_v14.ctx_tenant())',t);
   EXECUTE format('GRANT SELECT,INSERT ON fm_v14.%I TO fm_v14_m16_publisher',t);
   IF t='m16_kb_staging_quarantine' THEN
    EXECUTE format('GRANT SELECT,INSERT ON fm_v14.%I TO fm_v14_m16',t);
   ELSIF t<>'m16_curation_decisions' THEN
    EXECUTE format('GRANT SELECT ON fm_v14.%I TO fm_v14_m16,fm_v14_m04',t);
   END IF;
  END IF;
 END LOOP;
 FOREACH t IN ARRAY ARRAY['m16_evidence_sources','m16_m08_safety_bindings','m16_kg_nodes','m16_kg_edges','m16_kb_canonical_chunks','m16_edge_evidence','m16_release_seals'] LOOP
  EXECUTE format('CREATE TRIGGER %I BEFORE INSERT ON fm_v14.%I FOR EACH ROW EXECUTE FUNCTION fm_v14.m16_lock_release()',t||'_sealed',t);
 END LOOP;
END $$;
-- Runtime retrieval cannot read unpublished knowledge even through base table grants.
CREATE POLICY m16_nodes_published ON fm_v14.m16_kg_nodes AS RESTRICTIVE FOR SELECT TO fm_v14_m04,fm_v14_m16 USING(fm_v14.m16_release_active(tenant_id,release_ref));
CREATE POLICY m16_edges_published ON fm_v14.m16_kg_edges AS RESTRICTIVE FOR SELECT TO fm_v14_m04,fm_v14_m16 USING(fm_v14.m16_release_active(tenant_id,release_ref));
CREATE POLICY m16_chunks_published ON fm_v14.m16_kb_canonical_chunks AS RESTRICTIVE FOR SELECT TO fm_v14_m04,fm_v14_m16 USING(fm_v14.m16_release_active(tenant_id,release_ref));
GRANT SELECT ON fm_v14.m16_rag_eligible_chunks,fm_v14.m16_kg_nodes_legacy_projection,fm_v14.m16_kg_edges_legacy_projection TO fm_v14_m04,fm_v14_m16;
GRANT USAGE ON SEQUENCE fm_v14.m16_kb_canonical_chunks_search_id_seq TO fm_v14_m16_publisher;
REVOKE ALL ON FUNCTION fm_v14.m16_lock_release(),fm_v14.m16_curation_guard(),fm_v14.m16_release_active(uuid,text) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION fm_v14.m16_release_active(uuid,text) TO fm_v14_m16,fm_v14_m04,fm_v14_m16_publisher;
-- END M16 M03 CANDIDATE 1.0

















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
 delivery_grade text NOT NULL DEFAULT 'DELIVERY_GRADE_1_STANDARD' CHECK(delivery_grade IN ('DELIVERY_GRADE_0_FOUNDATIONAL','DELIVERY_GRADE_1_STANDARD')),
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
CREATE FUNCTION fm_v14.m17_text_array_unique_nonempty(p_values text[]) RETURNS boolean
LANGUAGE sql IMMUTABLE STRICT PARALLEL SAFE SET search_path=pg_catalog AS $m17$
 SELECT cardinality(p_values)>0 AND cardinality(p_values)=(SELECT count(DISTINCT v) FROM unnest(p_values) AS x(v)) AND (SELECT bool_and(v ~ '^[^[:space:]]{1,128}$') FROM unnest(p_values) AS x(v))
$m17$;
CREATE FUNCTION fm_v14.m17_tech_assertions_valid(p_assertions jsonb,p_status text) RETURNS boolean
LANGUAGE plpgsql IMMUTABLE SET search_path=pg_catalog AS $m17$
DECLARE a jsonb; st text; has_fail boolean:=false; has_blocking_fail boolean:=false; has_unblocked_fail boolean:=false;
 mandatory text[]:=ARRAY['VERIFIER_IDENTITY','OWNER_BOUNDARIES','AUTHORIZATION','DEPENDENCIES','M08_SAFETY','DOMAIN_COVERAGE','DOMAIN_ACTION_SCOPE'];
BEGIN
 IF p_assertions IS NULL OR p_status IS NULL OR p_status NOT IN ('PASS','FAIL') THEN RETURN false; END IF;
 IF jsonb_typeof(p_assertions)<>'array' THEN RETURN false; END IF;
 IF jsonb_array_length(p_assertions)=0 THEN RETURN false; END IF;
 FOR a IN SELECT value FROM jsonb_array_elements(p_assertions) LOOP
  IF jsonb_typeof(a)<>'object' THEN RETURN false; END IF;
  IF NOT (a ?& ARRAY['assertion_code','status','policy_release_ref'])
    OR EXISTS(SELECT 1 FROM jsonb_object_keys(a) AS keys(key) WHERE key NOT IN ('assertion_code','status','blocking_path','policy_release_ref','reason_code'))
    OR jsonb_typeof(a->'assertion_code')<>'string' OR (a->>'assertion_code') !~ '^[^[:space:]]{1,128}$'
    OR jsonb_typeof(a->'status')<>'string' OR a->>'status' NOT IN ('PASS','FAIL','NOT_APPLICABLE')
    OR jsonb_typeof(a->'policy_release_ref')<>'string' OR (a->>'policy_release_ref') !~ '^[^[:space:]]{1,128}$' THEN RETURN false; END IF;
  IF a ? 'blocking_path' AND jsonb_typeof(a->'blocking_path') NOT IN ('string','null') THEN RETURN false; END IF;
  IF jsonb_typeof(a->'blocking_path')='string' AND a->>'blocking_path'='' THEN RETURN false; END IF;
  IF a ? 'reason_code' AND jsonb_typeof(a->'reason_code') NOT IN ('string','null') THEN RETURN false; END IF;
  IF jsonb_typeof(a->'reason_code')='string' AND (a->>'reason_code') !~ '^[^[:space:]]{1,128}$' THEN RETURN false; END IF;
  st:=a->>'status';
  IF st='FAIL' THEN has_fail:=true; IF nullif(a->>'blocking_path','') IS NOT NULL THEN has_blocking_fail:=true; ELSE has_unblocked_fail:=true; END IF; END IF;
  IF p_status='PASS' AND st='FAIL' THEN RETURN false; END IF;
 END LOOP;
 IF (SELECT count(*) FROM jsonb_array_elements(p_assertions))<>(SELECT count(DISTINCT value->>'assertion_code') FROM jsonb_array_elements(p_assertions)) THEN RETURN false; END IF;
 IF p_status='FAIL' THEN RETURN has_fail AND has_blocking_fail AND NOT has_unblocked_fail; END IF;
 RETURN NOT has_fail AND NOT EXISTS (
  SELECT 1 FROM unnest(mandatory) m(code)
  WHERE NOT EXISTS (SELECT 1 FROM jsonb_array_elements(p_assertions) x(value)
                    WHERE x.value->>'assertion_code'=m.code AND x.value->>'status'='PASS')
 );
END $m17$;
REVOKE ALL ON FUNCTION fm_v14.m17_text_array_unique_nonempty(text[]) FROM PUBLIC;
REVOKE ALL ON FUNCTION fm_v14.m17_tech_assertions_valid(jsonb,text) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION fm_v14.m17_text_array_unique_nonempty(text[]) TO fm_v14_m17;
GRANT EXECUTE ON FUNCTION fm_v14.m17_tech_assertions_valid(jsonb,text) TO fm_v14_m17;
CREATE TABLE fm_v14.m17_tech_verification_receipts (
 tenant_id uuid NOT NULL,subject_person_id uuid NOT NULL,receipt_ref uuid NOT NULL,plan_version_ref uuid NOT NULL,plan_content_sha256 text NOT NULL,dependency_sha256 text NOT NULL,authorization_epoch bigint NOT NULL CHECK(authorization_epoch>0),
 verifier_actor_ref text NOT NULL,planner_actor_ref text NOT NULL,implementation_release_ref text NOT NULL,independent_validation_evidence_ref text NOT NULL,
 domain_coverage text[] NOT NULL CHECK(domain_coverage <@ ARRAY['NUTRITION','GASTROINTESTINAL','SLEEP','EXERCISE','STRESS','REHABILITATION','MEDICAL_COLLABORATION','LIFE_STAGE']::text[] AND fm_v14.m17_text_array_unique_nonempty(domain_coverage)),m07_recalculation_receipt_ref uuid,m08_rule_eval_receipt_ref text NOT NULL,assertions jsonb NOT NULL,
 status text NOT NULL CHECK(status IN ('PASS','FAIL')),verified_at timestamptz NOT NULL,valid_until timestamptz NOT NULL,
 PRIMARY KEY(tenant_id,receipt_ref),UNIQUE(tenant_id,receipt_ref,plan_version_ref,subject_person_id,status),
 FOREIGN KEY(tenant_id,plan_version_ref,subject_person_id) REFERENCES fm_v14.m11_plan_versions(tenant_id,plan_version_ref,subject_person_id),
 FOREIGN KEY(tenant_id,m07_recalculation_receipt_ref,subject_person_id) REFERENCES fm_v14.m07_recipe_recalculations(tenant_id,receipt_ref,subject_person_id),
 FOREIGN KEY(tenant_id,m08_rule_eval_receipt_ref,subject_person_id) REFERENCES fm_v14.m08_eval_receipts(tenant_id,rule_eval_receipt_ref,subject_person_id),
 CHECK(plan_content_sha256 ~ '^[0-9a-f]{64}$'),CHECK(dependency_sha256 ~ '^[0-9a-f]{64}$'),
 CHECK(fm_v14.m17_tech_assertions_valid(assertions,status)),
 CHECK(verifier_actor_ref<>planner_actor_ref),CHECK(valid_until>verified_at)
);
CREATE TABLE fm_v14.m17_review_work_items (
 tenant_id uuid NOT NULL,subject_person_id uuid NOT NULL,work_item_ref uuid NOT NULL,plan_version_ref uuid NOT NULL,tech_verification_receipt_ref uuid NOT NULL,tech_status text NOT NULL DEFAULT 'PASS' CHECK(tech_status='PASS'),
 state text NOT NULL DEFAULT 'QUEUED' CHECK(state IN ('QUEUED','ASSIGNED','IN_REVIEW','WAITING_FOR_INFO','PAUSED','CLOSED','CANCELLED')),work_item_version bigint NOT NULL CHECK(work_item_version>0),
 required_roles text[] NOT NULL CHECK(fm_v14.m17_text_array_unique_nonempty(required_roles)),domain_scope text[] NOT NULL CHECK(domain_scope <@ ARRAY['NUTRITION','GASTROINTESTINAL','SLEEP','EXERCISE','STRESS','REHABILITATION','MEDICAL_COLLABORATION','LIFE_STAGE']::text[] AND fm_v14.m17_text_array_unique_nonempty(domain_scope)),requesting_organization_ref text NOT NULL,assigned_actor_ref text,credential_verification_ref text,
 CHECK((assigned_actor_ref IS NULL)=(credential_verification_ref IS NULL)),
 CHECK(state NOT IN ('ASSIGNED','IN_REVIEW','WAITING_FOR_INFO','PAUSED') OR (assigned_actor_ref ~ '^[^[:space:]]{1,128}$' AND credential_verification_ref ~ '^[^[:space:]]{1,128}$')),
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

ALTER TABLE fm_v14.m07_food_nutrition_catalog ADD CONSTRAINT edible_fraction_finite CHECK(edible_fraction::text NOT IN ('NaN','Infinity','-Infinity'));

ALTER TABLE fm_v14.m07_food_nutrition_catalog ADD CONSTRAINT purine_mg_per100g_finite CHECK(purine_mg_per100g::text NOT IN ('NaN','Infinity','-Infinity'));

ALTER TABLE fm_v14.m07_food_nutrition_catalog ADD CONSTRAINT oxalate_mg_per100g_finite CHECK(oxalate_mg_per100g::text NOT IN ('NaN','Infinity','-Infinity'));

ALTER TABLE fm_v14.m07_food_nutrition_catalog ADD CONSTRAINT fodmap_serving_g_finite CHECK(fodmap_serving_g::text NOT IN ('NaN','Infinity','-Infinity'));

ALTER TABLE fm_v14.m07_food_nutrition_catalog ADD CONSTRAINT gi_glucose100_finite CHECK(gi_glucose100::text NOT IN ('NaN','Infinity','-Infinity'));

ALTER TABLE fm_v14.m07_food_nutrition_catalog ADD CONSTRAINT available_carbohydrate_g_per100g_finite CHECK(available_carbohydrate_g_per100g::text NOT IN ('NaN','Infinity','-Infinity'));

ALTER TABLE fm_v14.m07_food_nutrition_catalog ADD CONSTRAINT gl_per100g_finite CHECK(gl_per100g::text NOT IN ('NaN','Infinity','-Infinity'));

ALTER TABLE fm_v14.m07_food_nutrients ADD CONSTRAINT amount_per100g_finite CHECK(amount_per100g::text NOT IN ('NaN','Infinity','-Infinity'));

ALTER TABLE fm_v14.m07_food_nutrients ADD CONSTRAINT lower_estimate_finite CHECK(lower_estimate::text NOT IN ('NaN','Infinity','-Infinity'));

ALTER TABLE fm_v14.m07_food_nutrients ADD CONSTRAINT upper_estimate_finite CHECK(upper_estimate::text NOT IN ('NaN','Infinity','-Infinity'));

ALTER TABLE fm_v14.m07_cooking_profiles ADD CONSTRAINT yield_cooked_over_raw_edible_finite CHECK(yield_cooked_over_raw_edible::text NOT IN ('NaN','Infinity','-Infinity'));

ALTER TABLE fm_v14.m07_cook_retention_factors ADD CONSTRAINT rho_cook_finite CHECK(rho_cook::text NOT IN ('NaN','Infinity','-Infinity'));

ALTER TABLE fm_v14.m07_calculation_receipts ADD CONSTRAINT result_value_finite CHECK(result_value::text NOT IN ('NaN','Infinity','-Infinity'));

ALTER TABLE fm_v14.m09_solver_solutions ADD CONSTRAINT cost_minor_finite CHECK(cost_minor::text NOT IN ('NaN','Infinity','-Infinity'));

ALTER TABLE fm_v14.m09_solution_lines ADD CONSTRAINT raw_edible_g_finite CHECK(raw_edible_g::text NOT IN ('NaN','Infinity','-Infinity'));

ALTER TABLE fm_v14.m09_solution_lines ADD CONSTRAINT cooked_edible_g_finite CHECK(cooked_edible_g::text NOT IN ('NaN','Infinity','-Infinity'));

ALTER TABLE fm_v14.m09_solution_lines ADD CONSTRAINT gross_purchase_g_finite CHECK(gross_purchase_g::text NOT IN ('NaN','Infinity','-Infinity'));

ALTER TABLE fm_v14.m09_solution_nutrient_totals ADD CONSTRAINT amount_finite CHECK(amount::text NOT IN ('NaN','Infinity','-Infinity'));

ALTER TABLE fm_v14.m07_catalog_releases ENABLE ROW LEVEL SECURITY;
ALTER TABLE fm_v14.m07_catalog_releases FORCE ROW LEVEL SECURITY;
REVOKE ALL ON fm_v14.m07_catalog_releases FROM PUBLIC;
CREATE TRIGGER m07_catalog_releases_immutable BEFORE UPDATE OR DELETE ON fm_v14.m07_catalog_releases FOR EACH ROW EXECUTE FUNCTION fm_v14.append_only();
CREATE POLICY scoped_tenant ON fm_v14.m07_catalog_releases USING(tenant_id=fm_v14.ctx_tenant());
GRANT SELECT,INSERT ON fm_v14.m07_catalog_releases TO fm_v14_m07_publisher;
GRANT SELECT ON fm_v14.m07_catalog_releases TO fm_v14_m07,fm_v14_m09,fm_v14_m11,fm_v14_m17;

ALTER TABLE fm_v14.m07_food_nutrition_catalog ENABLE ROW LEVEL SECURITY;
ALTER TABLE fm_v14.m07_food_nutrition_catalog FORCE ROW LEVEL SECURITY;
REVOKE ALL ON fm_v14.m07_food_nutrition_catalog FROM PUBLIC;
CREATE TRIGGER m07_food_nutrition_catalog_immutable BEFORE UPDATE OR DELETE ON fm_v14.m07_food_nutrition_catalog FOR EACH ROW EXECUTE FUNCTION fm_v14.append_only();
CREATE POLICY scoped_tenant ON fm_v14.m07_food_nutrition_catalog USING(tenant_id=fm_v14.ctx_tenant());
GRANT SELECT,INSERT ON fm_v14.m07_food_nutrition_catalog TO fm_v14_m07_publisher;
GRANT SELECT ON fm_v14.m07_food_nutrition_catalog TO fm_v14_m07,fm_v14_m09,fm_v14_m11,fm_v14_m17;

ALTER TABLE fm_v14.m07_food_nutrients ENABLE ROW LEVEL SECURITY;
ALTER TABLE fm_v14.m07_food_nutrients FORCE ROW LEVEL SECURITY;
REVOKE ALL ON fm_v14.m07_food_nutrients FROM PUBLIC;
CREATE TRIGGER m07_food_nutrients_immutable BEFORE UPDATE OR DELETE ON fm_v14.m07_food_nutrients FOR EACH ROW EXECUTE FUNCTION fm_v14.append_only();
CREATE POLICY scoped_tenant ON fm_v14.m07_food_nutrients USING(tenant_id=fm_v14.ctx_tenant());
GRANT SELECT,INSERT ON fm_v14.m07_food_nutrients TO fm_v14_m07_publisher;
GRANT SELECT ON fm_v14.m07_food_nutrients TO fm_v14_m07,fm_v14_m09,fm_v14_m11,fm_v14_m17;

ALTER TABLE fm_v14.m07_cooking_profiles ENABLE ROW LEVEL SECURITY;
ALTER TABLE fm_v14.m07_cooking_profiles FORCE ROW LEVEL SECURITY;
REVOKE ALL ON fm_v14.m07_cooking_profiles FROM PUBLIC;
CREATE TRIGGER m07_cooking_profiles_immutable BEFORE UPDATE OR DELETE ON fm_v14.m07_cooking_profiles FOR EACH ROW EXECUTE FUNCTION fm_v14.append_only();
CREATE POLICY scoped_tenant ON fm_v14.m07_cooking_profiles USING(tenant_id=fm_v14.ctx_tenant());
GRANT SELECT,INSERT ON fm_v14.m07_cooking_profiles TO fm_v14_m07_publisher;
GRANT SELECT ON fm_v14.m07_cooking_profiles TO fm_v14_m07,fm_v14_m09,fm_v14_m11,fm_v14_m17;

ALTER TABLE fm_v14.m07_cook_retention_factors ENABLE ROW LEVEL SECURITY;
ALTER TABLE fm_v14.m07_cook_retention_factors FORCE ROW LEVEL SECURITY;
REVOKE ALL ON fm_v14.m07_cook_retention_factors FROM PUBLIC;
CREATE TRIGGER m07_cook_retention_factors_immutable BEFORE UPDATE OR DELETE ON fm_v14.m07_cook_retention_factors FOR EACH ROW EXECUTE FUNCTION fm_v14.append_only();
CREATE POLICY scoped_tenant ON fm_v14.m07_cook_retention_factors USING(tenant_id=fm_v14.ctx_tenant());
GRANT SELECT,INSERT ON fm_v14.m07_cook_retention_factors TO fm_v14_m07_publisher;
GRANT SELECT ON fm_v14.m07_cook_retention_factors TO fm_v14_m07,fm_v14_m09,fm_v14_m11,fm_v14_m17;

ALTER TABLE fm_v14.m17_credential_attestations ENABLE ROW LEVEL SECURITY;
ALTER TABLE fm_v14.m17_credential_attestations FORCE ROW LEVEL SECURITY;
REVOKE ALL ON fm_v14.m17_credential_attestations FROM PUBLIC;
CREATE TRIGGER m17_credential_attestations_immutable BEFORE UPDATE OR DELETE ON fm_v14.m17_credential_attestations FOR EACH ROW EXECUTE FUNCTION fm_v14.append_only();
CREATE POLICY scoped_tenant ON fm_v14.m17_credential_attestations USING(tenant_id=fm_v14.ctx_tenant());
GRANT SELECT,INSERT ON fm_v14.m17_credential_attestations TO fm_v14_m17;
GRANT SELECT ON fm_v14.m17_credential_attestations TO fm_v14_m07,fm_v14_m09,fm_v14_m11,fm_v14_m17;

ALTER TABLE fm_v14.m17_credential_revocations ENABLE ROW LEVEL SECURITY;
ALTER TABLE fm_v14.m17_credential_revocations FORCE ROW LEVEL SECURITY;
REVOKE ALL ON fm_v14.m17_credential_revocations FROM PUBLIC;
CREATE TRIGGER m17_credential_revocations_immutable BEFORE UPDATE OR DELETE ON fm_v14.m17_credential_revocations FOR EACH ROW EXECUTE FUNCTION fm_v14.append_only();
CREATE POLICY scoped_tenant ON fm_v14.m17_credential_revocations USING(tenant_id=fm_v14.ctx_tenant());
GRANT SELECT,INSERT ON fm_v14.m17_credential_revocations TO fm_v14_m17;
GRANT SELECT ON fm_v14.m17_credential_revocations TO fm_v14_m07,fm_v14_m09,fm_v14_m11,fm_v14_m17;

ALTER TABLE fm_v14.m07_calculation_receipts ENABLE ROW LEVEL SECURITY;
ALTER TABLE fm_v14.m07_calculation_receipts FORCE ROW LEVEL SECURITY;
REVOKE ALL ON fm_v14.m07_calculation_receipts FROM PUBLIC;
CREATE TRIGGER m07_calculation_receipts_immutable BEFORE UPDATE OR DELETE ON fm_v14.m07_calculation_receipts FOR EACH ROW EXECUTE FUNCTION fm_v14.append_only();
CREATE POLICY source_read ON fm_v14.m07_calculation_receipts FOR SELECT USING(fm_v14.has_scope(tenant_id,subject_person_id,'HEALTH_READ'));
CREATE POLICY owner_insert ON fm_v14.m07_calculation_receipts FOR INSERT TO fm_v14_m07 WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'CALCULATE'));
GRANT SELECT,INSERT ON fm_v14.m07_calculation_receipts TO fm_v14_m07;
GRANT SELECT ON fm_v14.m07_calculation_receipts TO fm_v14_m04,fm_v14_m11,fm_v14_m17,fm_v14_m07,fm_v14_m09;

ALTER TABLE fm_v14.m07_calculation_fact_inputs ENABLE ROW LEVEL SECURITY;
ALTER TABLE fm_v14.m07_calculation_fact_inputs FORCE ROW LEVEL SECURITY;
REVOKE ALL ON fm_v14.m07_calculation_fact_inputs FROM PUBLIC;
CREATE TRIGGER m07_calculation_fact_inputs_immutable BEFORE UPDATE OR DELETE ON fm_v14.m07_calculation_fact_inputs FOR EACH ROW EXECUTE FUNCTION fm_v14.append_only();
CREATE POLICY source_read ON fm_v14.m07_calculation_fact_inputs FOR SELECT USING(fm_v14.has_scope(tenant_id,subject_person_id,'HEALTH_READ'));
CREATE POLICY owner_insert ON fm_v14.m07_calculation_fact_inputs FOR INSERT TO fm_v14_m07 WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'CALCULATE'));
GRANT SELECT,INSERT ON fm_v14.m07_calculation_fact_inputs TO fm_v14_m07;
GRANT SELECT ON fm_v14.m07_calculation_fact_inputs TO fm_v14_m04,fm_v14_m11,fm_v14_m17,fm_v14_m07,fm_v14_m09;

ALTER TABLE fm_v14.m07_recipe_recalculations ENABLE ROW LEVEL SECURITY;
ALTER TABLE fm_v14.m07_recipe_recalculations FORCE ROW LEVEL SECURITY;
REVOKE ALL ON fm_v14.m07_recipe_recalculations FROM PUBLIC;
CREATE TRIGGER m07_recipe_recalculations_immutable BEFORE UPDATE OR DELETE ON fm_v14.m07_recipe_recalculations FOR EACH ROW EXECUTE FUNCTION fm_v14.append_only();
CREATE POLICY source_read ON fm_v14.m07_recipe_recalculations FOR SELECT USING(fm_v14.has_scope(tenant_id,subject_person_id,'HEALTH_READ'));
CREATE POLICY owner_insert ON fm_v14.m07_recipe_recalculations FOR INSERT TO fm_v14_m07 WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'CALCULATE'));
GRANT SELECT,INSERT ON fm_v14.m07_recipe_recalculations TO fm_v14_m07;
GRANT SELECT ON fm_v14.m07_recipe_recalculations TO fm_v14_m04,fm_v14_m11,fm_v14_m17,fm_v14_m07,fm_v14_m09;

ALTER TABLE fm_v14.m09_solver_requests ENABLE ROW LEVEL SECURITY;
ALTER TABLE fm_v14.m09_solver_requests FORCE ROW LEVEL SECURITY;
REVOKE ALL ON fm_v14.m09_solver_requests FROM PUBLIC;
CREATE TRIGGER m09_solver_requests_immutable BEFORE UPDATE OR DELETE ON fm_v14.m09_solver_requests FOR EACH ROW EXECUTE FUNCTION fm_v14.append_only();
CREATE POLICY source_read ON fm_v14.m09_solver_requests FOR SELECT USING(fm_v14.has_scope(tenant_id,subject_person_id,'HEALTH_READ'));
CREATE POLICY owner_insert ON fm_v14.m09_solver_requests FOR INSERT TO fm_v14_m09 WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'SOLVE_MEAL'));
GRANT SELECT,INSERT ON fm_v14.m09_solver_requests TO fm_v14_m09;
GRANT SELECT ON fm_v14.m09_solver_requests TO fm_v14_m04,fm_v14_m11,fm_v14_m17,fm_v14_m07,fm_v14_m09;

ALTER TABLE fm_v14.m09_solver_constraints ENABLE ROW LEVEL SECURITY;
ALTER TABLE fm_v14.m09_solver_constraints FORCE ROW LEVEL SECURITY;
REVOKE ALL ON fm_v14.m09_solver_constraints FROM PUBLIC;
CREATE TRIGGER m09_solver_constraints_immutable BEFORE UPDATE OR DELETE ON fm_v14.m09_solver_constraints FOR EACH ROW EXECUTE FUNCTION fm_v14.append_only();
CREATE POLICY source_read ON fm_v14.m09_solver_constraints FOR SELECT USING(fm_v14.has_scope(tenant_id,subject_person_id,'HEALTH_READ'));
CREATE POLICY owner_insert ON fm_v14.m09_solver_constraints FOR INSERT TO fm_v14_m09 WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'SOLVE_MEAL'));
GRANT SELECT,INSERT ON fm_v14.m09_solver_constraints TO fm_v14_m09;
GRANT SELECT ON fm_v14.m09_solver_constraints TO fm_v14_m04,fm_v14_m11,fm_v14_m17,fm_v14_m07,fm_v14_m09;

ALTER TABLE fm_v14.m09_solver_solutions ENABLE ROW LEVEL SECURITY;
ALTER TABLE fm_v14.m09_solver_solutions FORCE ROW LEVEL SECURITY;
REVOKE ALL ON fm_v14.m09_solver_solutions FROM PUBLIC;
CREATE TRIGGER m09_solver_solutions_immutable BEFORE UPDATE OR DELETE ON fm_v14.m09_solver_solutions FOR EACH ROW EXECUTE FUNCTION fm_v14.append_only();
CREATE POLICY source_read ON fm_v14.m09_solver_solutions FOR SELECT USING(fm_v14.has_scope(tenant_id,subject_person_id,'HEALTH_READ'));
CREATE POLICY owner_insert ON fm_v14.m09_solver_solutions FOR INSERT TO fm_v14_m09 WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'SOLVE_MEAL'));
GRANT SELECT,INSERT ON fm_v14.m09_solver_solutions TO fm_v14_m09;
GRANT SELECT ON fm_v14.m09_solver_solutions TO fm_v14_m04,fm_v14_m11,fm_v14_m17,fm_v14_m07,fm_v14_m09;

ALTER TABLE fm_v14.m09_solution_lines ENABLE ROW LEVEL SECURITY;
ALTER TABLE fm_v14.m09_solution_lines FORCE ROW LEVEL SECURITY;
REVOKE ALL ON fm_v14.m09_solution_lines FROM PUBLIC;
CREATE TRIGGER m09_solution_lines_immutable BEFORE UPDATE OR DELETE ON fm_v14.m09_solution_lines FOR EACH ROW EXECUTE FUNCTION fm_v14.append_only();
CREATE POLICY source_read ON fm_v14.m09_solution_lines FOR SELECT USING(fm_v14.has_scope(tenant_id,subject_person_id,'HEALTH_READ'));
CREATE POLICY owner_insert ON fm_v14.m09_solution_lines FOR INSERT TO fm_v14_m09 WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'SOLVE_MEAL'));
GRANT SELECT,INSERT ON fm_v14.m09_solution_lines TO fm_v14_m09;
GRANT SELECT ON fm_v14.m09_solution_lines TO fm_v14_m04,fm_v14_m11,fm_v14_m17,fm_v14_m07,fm_v14_m09;

ALTER TABLE fm_v14.m09_solution_nutrient_totals ENABLE ROW LEVEL SECURITY;
ALTER TABLE fm_v14.m09_solution_nutrient_totals FORCE ROW LEVEL SECURITY;
REVOKE ALL ON fm_v14.m09_solution_nutrient_totals FROM PUBLIC;
CREATE TRIGGER m09_solution_nutrient_totals_immutable BEFORE UPDATE OR DELETE ON fm_v14.m09_solution_nutrient_totals FOR EACH ROW EXECUTE FUNCTION fm_v14.append_only();
CREATE POLICY source_read ON fm_v14.m09_solution_nutrient_totals FOR SELECT USING(fm_v14.has_scope(tenant_id,subject_person_id,'HEALTH_READ'));
CREATE POLICY owner_insert ON fm_v14.m09_solution_nutrient_totals FOR INSERT TO fm_v14_m09 WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'SOLVE_MEAL'));
GRANT SELECT,INSERT ON fm_v14.m09_solution_nutrient_totals TO fm_v14_m09;
GRANT SELECT ON fm_v14.m09_solution_nutrient_totals TO fm_v14_m04,fm_v14_m11,fm_v14_m17,fm_v14_m07,fm_v14_m09;

ALTER TABLE fm_v14.m09_infeasibility_certificates ENABLE ROW LEVEL SECURITY;
ALTER TABLE fm_v14.m09_infeasibility_certificates FORCE ROW LEVEL SECURITY;
REVOKE ALL ON fm_v14.m09_infeasibility_certificates FROM PUBLIC;
CREATE TRIGGER m09_infeasibility_certificates_immutable BEFORE UPDATE OR DELETE ON fm_v14.m09_infeasibility_certificates FOR EACH ROW EXECUTE FUNCTION fm_v14.append_only();
CREATE POLICY source_read ON fm_v14.m09_infeasibility_certificates FOR SELECT USING(fm_v14.has_scope(tenant_id,subject_person_id,'HEALTH_READ'));
CREATE POLICY owner_insert ON fm_v14.m09_infeasibility_certificates FOR INSERT TO fm_v14_m09 WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'SOLVE_MEAL'));
GRANT SELECT,INSERT ON fm_v14.m09_infeasibility_certificates TO fm_v14_m09;
GRANT SELECT ON fm_v14.m09_infeasibility_certificates TO fm_v14_m04,fm_v14_m11,fm_v14_m17,fm_v14_m07,fm_v14_m09;

ALTER TABLE fm_v14.m11_goal_versions ENABLE ROW LEVEL SECURITY;
ALTER TABLE fm_v14.m11_goal_versions FORCE ROW LEVEL SECURITY;
REVOKE ALL ON fm_v14.m11_goal_versions FROM PUBLIC;
CREATE TRIGGER m11_goal_versions_immutable BEFORE UPDATE OR DELETE ON fm_v14.m11_goal_versions FOR EACH ROW EXECUTE FUNCTION fm_v14.append_only();
CREATE POLICY source_read ON fm_v14.m11_goal_versions FOR SELECT USING(fm_v14.has_scope(tenant_id,subject_person_id,'HEALTH_READ'));
CREATE POLICY owner_insert ON fm_v14.m11_goal_versions FOR INSERT TO fm_v14_m11 WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'PLAN_WRITE'));
GRANT SELECT,INSERT ON fm_v14.m11_goal_versions TO fm_v14_m11;
GRANT SELECT ON fm_v14.m11_goal_versions TO fm_v14_m04,fm_v14_m11,fm_v14_m17;

ALTER TABLE fm_v14.m11_plan_versions ENABLE ROW LEVEL SECURITY;
ALTER TABLE fm_v14.m11_plan_versions FORCE ROW LEVEL SECURITY;
REVOKE ALL ON fm_v14.m11_plan_versions FROM PUBLIC;
CREATE TRIGGER m11_plan_versions_immutable BEFORE UPDATE OR DELETE ON fm_v14.m11_plan_versions FOR EACH ROW EXECUTE FUNCTION fm_v14.append_only();
CREATE POLICY source_read ON fm_v14.m11_plan_versions FOR SELECT USING(fm_v14.has_scope(tenant_id,subject_person_id,'HEALTH_READ'));
CREATE POLICY owner_insert ON fm_v14.m11_plan_versions FOR INSERT TO fm_v14_m11 WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'PLAN_WRITE'));
GRANT SELECT,INSERT ON fm_v14.m11_plan_versions TO fm_v14_m11;
GRANT SELECT ON fm_v14.m11_plan_versions TO fm_v14_m04,fm_v14_m11,fm_v14_m17;

ALTER TABLE fm_v14.m11_plan_domain_sections ENABLE ROW LEVEL SECURITY;
ALTER TABLE fm_v14.m11_plan_domain_sections FORCE ROW LEVEL SECURITY;
REVOKE ALL ON fm_v14.m11_plan_domain_sections FROM PUBLIC;
CREATE TRIGGER m11_plan_domain_sections_immutable BEFORE UPDATE OR DELETE ON fm_v14.m11_plan_domain_sections FOR EACH ROW EXECUTE FUNCTION fm_v14.append_only();
CREATE POLICY source_read ON fm_v14.m11_plan_domain_sections FOR SELECT USING(fm_v14.has_scope(tenant_id,subject_person_id,'HEALTH_READ'));
CREATE POLICY owner_insert ON fm_v14.m11_plan_domain_sections FOR INSERT TO fm_v14_m11 WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'PLAN_WRITE'));
GRANT SELECT,INSERT ON fm_v14.m11_plan_domain_sections TO fm_v14_m11;
GRANT SELECT ON fm_v14.m11_plan_domain_sections TO fm_v14_m04,fm_v14_m11,fm_v14_m17;

ALTER TABLE fm_v14.m11_plan_fact_dependencies ENABLE ROW LEVEL SECURITY;
ALTER TABLE fm_v14.m11_plan_fact_dependencies FORCE ROW LEVEL SECURITY;
REVOKE ALL ON fm_v14.m11_plan_fact_dependencies FROM PUBLIC;
CREATE TRIGGER m11_plan_fact_dependencies_immutable BEFORE UPDATE OR DELETE ON fm_v14.m11_plan_fact_dependencies FOR EACH ROW EXECUTE FUNCTION fm_v14.append_only();
CREATE POLICY source_read ON fm_v14.m11_plan_fact_dependencies FOR SELECT USING(fm_v14.has_scope(tenant_id,subject_person_id,'HEALTH_READ'));
CREATE POLICY owner_insert ON fm_v14.m11_plan_fact_dependencies FOR INSERT TO fm_v14_m11 WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'PLAN_WRITE'));
GRANT SELECT,INSERT ON fm_v14.m11_plan_fact_dependencies TO fm_v14_m11;
GRANT SELECT ON fm_v14.m11_plan_fact_dependencies TO fm_v14_m04,fm_v14_m11,fm_v14_m17;

ALTER TABLE fm_v14.m11_plan_states ENABLE ROW LEVEL SECURITY;
ALTER TABLE fm_v14.m11_plan_states FORCE ROW LEVEL SECURITY;
REVOKE ALL ON fm_v14.m11_plan_states FROM PUBLIC;
CREATE POLICY source_read ON fm_v14.m11_plan_states FOR SELECT USING(fm_v14.has_scope(tenant_id,subject_person_id,'HEALTH_READ'));
CREATE POLICY owner_insert ON fm_v14.m11_plan_states FOR INSERT TO fm_v14_m11 WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'PLAN_WRITE'));
GRANT SELECT,INSERT ON fm_v14.m11_plan_states TO fm_v14_m11;
GRANT SELECT ON fm_v14.m11_plan_states TO fm_v14_m04,fm_v14_m11,fm_v14_m17;
CREATE POLICY owner_update ON fm_v14.m11_plan_states FOR UPDATE TO fm_v14_m11 USING(fm_v14.has_scope(tenant_id,subject_person_id,'PLAN_WRITE')) WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'PLAN_WRITE'));
GRANT UPDATE ON fm_v14.m11_plan_states TO fm_v14_m11;

ALTER TABLE fm_v14.m11_plan_state_events ENABLE ROW LEVEL SECURITY;
ALTER TABLE fm_v14.m11_plan_state_events FORCE ROW LEVEL SECURITY;
REVOKE ALL ON fm_v14.m11_plan_state_events FROM PUBLIC;
CREATE TRIGGER m11_plan_state_events_immutable BEFORE UPDATE OR DELETE ON fm_v14.m11_plan_state_events FOR EACH ROW EXECUTE FUNCTION fm_v14.append_only();
CREATE POLICY source_read ON fm_v14.m11_plan_state_events FOR SELECT USING(fm_v14.has_scope(tenant_id,subject_person_id,'HEALTH_READ'));
CREATE POLICY owner_insert ON fm_v14.m11_plan_state_events FOR INSERT TO fm_v14_m11 WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'PLAN_WRITE'));
GRANT SELECT,INSERT ON fm_v14.m11_plan_state_events TO fm_v14_m11;
GRANT SELECT ON fm_v14.m11_plan_state_events TO fm_v14_m04,fm_v14_m11,fm_v14_m17;

ALTER TABLE fm_v14.m11_plan_revision_links ENABLE ROW LEVEL SECURITY;
ALTER TABLE fm_v14.m11_plan_revision_links FORCE ROW LEVEL SECURITY;
REVOKE ALL ON fm_v14.m11_plan_revision_links FROM PUBLIC;
CREATE TRIGGER m11_plan_revision_links_immutable BEFORE UPDATE OR DELETE ON fm_v14.m11_plan_revision_links FOR EACH ROW EXECUTE FUNCTION fm_v14.append_only();
CREATE POLICY source_read ON fm_v14.m11_plan_revision_links FOR SELECT USING(fm_v14.has_scope(tenant_id,subject_person_id,'HEALTH_READ'));
CREATE POLICY owner_insert ON fm_v14.m11_plan_revision_links FOR INSERT TO fm_v14_m11 WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'PLAN_WRITE'));
GRANT SELECT,INSERT ON fm_v14.m11_plan_revision_links TO fm_v14_m11;
GRANT SELECT ON fm_v14.m11_plan_revision_links TO fm_v14_m04,fm_v14_m11,fm_v14_m17;

ALTER TABLE fm_v14.m11_user_confirmations ENABLE ROW LEVEL SECURITY;
ALTER TABLE fm_v14.m11_user_confirmations FORCE ROW LEVEL SECURITY;
REVOKE ALL ON fm_v14.m11_user_confirmations FROM PUBLIC;
CREATE TRIGGER m11_user_confirmations_immutable BEFORE UPDATE OR DELETE ON fm_v14.m11_user_confirmations FOR EACH ROW EXECUTE FUNCTION fm_v14.append_only();
CREATE POLICY source_read ON fm_v14.m11_user_confirmations FOR SELECT USING(fm_v14.has_scope(tenant_id,subject_person_id,'HEALTH_READ'));
CREATE POLICY owner_insert ON fm_v14.m11_user_confirmations FOR INSERT TO fm_v14_m11 WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'PLAN_WRITE'));
GRANT SELECT,INSERT ON fm_v14.m11_user_confirmations TO fm_v14_m11;
GRANT SELECT ON fm_v14.m11_user_confirmations TO fm_v14_m04,fm_v14_m11,fm_v14_m17;

ALTER TABLE fm_v14.m11_confirmation_revocations ENABLE ROW LEVEL SECURITY;
ALTER TABLE fm_v14.m11_confirmation_revocations FORCE ROW LEVEL SECURITY;
REVOKE ALL ON fm_v14.m11_confirmation_revocations FROM PUBLIC;
CREATE TRIGGER m11_confirmation_revocations_immutable BEFORE UPDATE OR DELETE ON fm_v14.m11_confirmation_revocations FOR EACH ROW EXECUTE FUNCTION fm_v14.append_only();
CREATE POLICY source_read ON fm_v14.m11_confirmation_revocations FOR SELECT USING(fm_v14.has_scope(tenant_id,subject_person_id,'HEALTH_READ'));
CREATE POLICY owner_insert ON fm_v14.m11_confirmation_revocations FOR INSERT TO fm_v14_m11 WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'PLAN_WRITE'));
GRANT SELECT,INSERT ON fm_v14.m11_confirmation_revocations TO fm_v14_m11;
GRANT SELECT ON fm_v14.m11_confirmation_revocations TO fm_v14_m04,fm_v14_m11,fm_v14_m17;

ALTER TABLE fm_v14.m11_plan_hold_events ENABLE ROW LEVEL SECURITY;
ALTER TABLE fm_v14.m11_plan_hold_events FORCE ROW LEVEL SECURITY;
REVOKE ALL ON fm_v14.m11_plan_hold_events FROM PUBLIC;
CREATE TRIGGER m11_plan_hold_events_immutable BEFORE UPDATE OR DELETE ON fm_v14.m11_plan_hold_events FOR EACH ROW EXECUTE FUNCTION fm_v14.append_only();
CREATE POLICY source_read ON fm_v14.m11_plan_hold_events FOR SELECT USING(fm_v14.has_scope(tenant_id,subject_person_id,'HEALTH_READ'));
CREATE POLICY owner_insert ON fm_v14.m11_plan_hold_events FOR INSERT TO fm_v14_m11 WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'PLAN_WRITE'));
GRANT SELECT,INSERT ON fm_v14.m11_plan_hold_events TO fm_v14_m11;
GRANT SELECT ON fm_v14.m11_plan_hold_events TO fm_v14_m04,fm_v14_m11,fm_v14_m17;

ALTER TABLE fm_v14.m11_activation_receipts ENABLE ROW LEVEL SECURITY;
ALTER TABLE fm_v14.m11_activation_receipts FORCE ROW LEVEL SECURITY;
REVOKE ALL ON fm_v14.m11_activation_receipts FROM PUBLIC;
CREATE TRIGGER m11_activation_receipts_immutable BEFORE UPDATE OR DELETE ON fm_v14.m11_activation_receipts FOR EACH ROW EXECUTE FUNCTION fm_v14.append_only();
CREATE POLICY source_read ON fm_v14.m11_activation_receipts FOR SELECT USING(fm_v14.has_scope(tenant_id,subject_person_id,'HEALTH_READ'));
CREATE POLICY owner_insert ON fm_v14.m11_activation_receipts FOR INSERT TO fm_v14_m11 WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'PLAN_WRITE'));
GRANT SELECT,INSERT ON fm_v14.m11_activation_receipts TO fm_v14_m11;
GRANT SELECT ON fm_v14.m11_activation_receipts TO fm_v14_m04,fm_v14_m11,fm_v14_m17;

ALTER TABLE fm_v14.m17_tech_verification_receipts ENABLE ROW LEVEL SECURITY;
ALTER TABLE fm_v14.m17_tech_verification_receipts FORCE ROW LEVEL SECURITY;
REVOKE ALL ON fm_v14.m17_tech_verification_receipts FROM PUBLIC;
CREATE TRIGGER m17_tech_verification_receipts_immutable BEFORE UPDATE OR DELETE ON fm_v14.m17_tech_verification_receipts FOR EACH ROW EXECUTE FUNCTION fm_v14.append_only();
CREATE POLICY source_read ON fm_v14.m17_tech_verification_receipts FOR SELECT USING(fm_v14.has_scope(tenant_id,subject_person_id,'HEALTH_READ'));
CREATE POLICY owner_insert ON fm_v14.m17_tech_verification_receipts FOR INSERT TO fm_v14_m17 WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'REVIEW_WRITE'));
GRANT SELECT,INSERT ON fm_v14.m17_tech_verification_receipts TO fm_v14_m17;
GRANT SELECT ON fm_v14.m17_tech_verification_receipts TO fm_v14_m04,fm_v14_m11,fm_v14_m17;

ALTER TABLE fm_v14.m17_review_work_items ENABLE ROW LEVEL SECURITY;
ALTER TABLE fm_v14.m17_review_work_items FORCE ROW LEVEL SECURITY;
REVOKE ALL ON fm_v14.m17_review_work_items FROM PUBLIC;
CREATE POLICY source_read ON fm_v14.m17_review_work_items FOR SELECT USING(fm_v14.has_scope(tenant_id,subject_person_id,'HEALTH_READ'));
CREATE POLICY owner_insert ON fm_v14.m17_review_work_items FOR INSERT TO fm_v14_m17 WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'REVIEW_WRITE'));
GRANT SELECT,INSERT ON fm_v14.m17_review_work_items TO fm_v14_m17;
GRANT SELECT ON fm_v14.m17_review_work_items TO fm_v14_m04,fm_v14_m11,fm_v14_m17;
CREATE POLICY owner_update ON fm_v14.m17_review_work_items FOR UPDATE TO fm_v14_m17 USING(fm_v14.has_scope(tenant_id,subject_person_id,'REVIEW_WRITE')) WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'REVIEW_WRITE'));
GRANT UPDATE ON fm_v14.m17_review_work_items TO fm_v14_m17;

ALTER TABLE fm_v14.m17_professional_review_decisions ENABLE ROW LEVEL SECURITY;
ALTER TABLE fm_v14.m17_professional_review_decisions FORCE ROW LEVEL SECURITY;
REVOKE ALL ON fm_v14.m17_professional_review_decisions FROM PUBLIC;
CREATE TRIGGER m17_professional_review_decisions_immutable BEFORE UPDATE OR DELETE ON fm_v14.m17_professional_review_decisions FOR EACH ROW EXECUTE FUNCTION fm_v14.append_only();
CREATE POLICY source_read ON fm_v14.m17_professional_review_decisions FOR SELECT USING(fm_v14.has_scope(tenant_id,subject_person_id,'HEALTH_READ'));
CREATE POLICY owner_insert ON fm_v14.m17_professional_review_decisions FOR INSERT TO fm_v14_m17 WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'REVIEW_WRITE'));
GRANT SELECT,INSERT ON fm_v14.m17_professional_review_decisions TO fm_v14_m17;
GRANT SELECT ON fm_v14.m17_professional_review_decisions TO fm_v14_m04,fm_v14_m11,fm_v14_m17;

ALTER TABLE fm_v14.m17_decision_revocations ENABLE ROW LEVEL SECURITY;
ALTER TABLE fm_v14.m17_decision_revocations FORCE ROW LEVEL SECURITY;
REVOKE ALL ON fm_v14.m17_decision_revocations FROM PUBLIC;
CREATE TRIGGER m17_decision_revocations_immutable BEFORE UPDATE OR DELETE ON fm_v14.m17_decision_revocations FOR EACH ROW EXECUTE FUNCTION fm_v14.append_only();
CREATE POLICY source_read ON fm_v14.m17_decision_revocations FOR SELECT USING(fm_v14.has_scope(tenant_id,subject_person_id,'HEALTH_READ'));
CREATE POLICY owner_insert ON fm_v14.m17_decision_revocations FOR INSERT TO fm_v14_m17 WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'REVIEW_WRITE'));
GRANT SELECT,INSERT ON fm_v14.m17_decision_revocations TO fm_v14_m17;
GRANT SELECT ON fm_v14.m17_decision_revocations TO fm_v14_m04,fm_v14_m11,fm_v14_m17;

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
DECLARE edges jsonb:='{"DRAFT":["CANCELLED","TECH_VERIFYING"],"TECH_VERIFYING":["CANCELLED","SAFETY_HOLD","TECH_FAILED","WAIT_PROFESSIONAL"],"WAIT_PROFESSIONAL":["CANCELLED","CLINICAL_REFERRAL","REJECTED","RETURNED","REVISION_REQUIRED","SAFETY_HOLD","WAIT_USER_CONFIRMATION"],"WAIT_USER_CONFIRMATION":["ACTIVE","CANCELLED","SAFETY_HOLD","SUPERSEDED"],"ACTIVE":["CANCELLED","COMPLETED","SAFETY_HOLD","SUPERSEDED"],"SAFETY_HOLD":["CANCELLED","CLINICAL_REFERRAL","SUPERSEDED","TECH_VERIFYING"],"TECH_FAILED":[],"REVISION_REQUIRED":[],"RETURNED":[],"REJECTED":[],"CLINICAL_REFERRAL":[],"SUPERSEDED":[],"COMPLETED":[],"CANCELLED":[]}'::jsonb;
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
DECLARE edges jsonb:='{"QUEUED":["ASSIGNED","CANCELLED"],"ASSIGNED":["CANCELLED","IN_REVIEW","QUEUED"],"IN_REVIEW":["CANCELLED","CLOSED","PAUSED","WAITING_FOR_INFO"],"WAITING_FOR_INFO":["CANCELLED","IN_REVIEW"],"PAUSED":["CANCELLED","IN_REVIEW"],"CLOSED":[],"CANCELLED":[]}'::jsonb;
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
 SELECT 1 FROM fm_v14.m02_candidate_eligible_facts f WHERE (p.delivery_grade='DELIVERY_GRADE_0_FOUNDATIONAL' OR f.source_tier<>'TIER_2B_USER_CONFIRMED_REPORT') AND f.tenant_id=d.tenant_id AND f.subject_person_id=d.subject_person_id AND f.fact_version_id=d.fact_version_id)) THEN RAISE EXCEPTION 'M11_FACT_DEPENDENCY_NOT_CURRENT'; END IF;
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
 fm_v14.m02_fact_conflict_tickets,fm_v14.m02_fact_conflict_members,fm_v14.m02_fact_conflict_decisions,fm_v14.m02_fact_current_state,fm_v14.m02_candidate_eligible_facts,fm_v14.m02_grade0_candidate_facts,fm_v14.m02_decision_eligible_facts
 TO fm_v14_m07,fm_v14_m09,fm_v14_m11,fm_v14_m17;
GRANT SELECT ON fm_v14.m08_eval_receipts,fm_v14.m08_rule_releases,fm_v14.m08_release_seals,fm_v14.m08_release_revocations TO fm_v14_m07,fm_v14_m09,fm_v14_m11,fm_v14_m17;
REVOKE ALL ON FUNCTION fm_v14.m11_eight_domains_required(),fm_v14.m11_plan_state_guard(),fm_v14.m17_work_item_guard(),fm_v14.m17_decision_guard(),fm_v14.m11_activation_guard() FROM PUBLIC;
-- No payment, entitlement or K1 capacity field controls plan ACTIVE. K1 owns its
-- independent production guard and side effects; this slice stores no second inventory.
-- END M07 M09 M11 M17 CANDIDATE 1.0



-- Seven deep patches. Builder input; executed only as part of core_contracts.sql.
-- Telemetry has no HFG/head/outbox trigger. Ingestion uses COPY/batch INSERT in a
-- short subject-authorized transaction; duplicate same-key/different-value fails.
DO $$ BEGIN
 IF NOT EXISTS(SELECT 1 FROM pg_roles WHERE rolname='fm_v14_telemetry_ingest') THEN
  CREATE ROLE fm_v14_telemetry_ingest NOLOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT NOBYPASSRLS;
 ELSIF EXISTS(SELECT 1 FROM pg_roles WHERE rolname='fm_v14_telemetry_ingest' AND (rolsuper OR rolbypassrls OR rolcanlogin OR rolcreatedb OR rolcreaterole)) THEN
  RAISE EXCEPTION 'Unsafe telemetry role';
 END IF;
END $$;
GRANT USAGE ON SCHEMA fm_v14 TO fm_v14_telemetry_ingest;
GRANT EXECUTE ON FUNCTION fm_v14.ctx_tenant(),fm_v14.ctx_subject(),fm_v14.ctx_actor(),fm_v14.ctx_purpose(),fm_v14.has_scope(uuid,uuid,text) TO fm_v14_telemetry_ingest;
GRANT SELECT ON fm_v14.m01_consents,fm_v14.m01_authorization_barriers TO fm_v14_telemetry_ingest;
CREATE TABLE fm_v14.m02_timeseries_telemetry (
 tenant_id uuid NOT NULL, subject_person_id uuid NOT NULL, batch_ref uuid NOT NULL,
 device_stream_ref text NOT NULL, metric_code text NOT NULL CHECK(metric_code IN ('CGM_GLUCOSE_RAW','HEART_RATE_RAW','HRV_RAW')),
 measured_at timestamptz NOT NULL, received_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 value numeric CHECK(value::text NOT IN ('NaN','Infinity','-Infinity')),
 unit text NOT NULL, source_ref text NOT NULL,
 quality_flag text NOT NULL CHECK(quality_flag IN ('VALID','SUSPECT','MISSING')),
 CHECK((quality_flag='MISSING')=(value IS NULL)),
 PRIMARY KEY(tenant_id,subject_person_id,device_stream_ref,metric_code,measured_at),
 FOREIGN KEY(tenant_id,subject_person_id) REFERENCES fm_v14.m01_subjects
);
CREATE INDEX telemetry_window_idx ON fm_v14.m02_timeseries_telemetry(tenant_id,subject_person_id,metric_code,measured_at);
CREATE INDEX telemetry_time_brin ON fm_v14.m02_timeseries_telemetry USING brin(measured_at);
CREATE TRIGGER telemetry_immutable BEFORE UPDATE OR DELETE ON fm_v14.m02_timeseries_telemetry
 FOR EACH ROW EXECUTE FUNCTION fm_v14.append_only();
ALTER TABLE fm_v14.m02_timeseries_telemetry ENABLE ROW LEVEL SECURITY;
ALTER TABLE fm_v14.m02_timeseries_telemetry FORCE ROW LEVEL SECURITY;
CREATE POLICY telemetry_read ON fm_v14.m02_timeseries_telemetry FOR SELECT
 USING(fm_v14.has_scope(tenant_id,subject_person_id,'HEALTH_READ'));
CREATE POLICY telemetry_append ON fm_v14.m02_timeseries_telemetry FOR INSERT TO fm_v14_telemetry_ingest
 WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'TELEMETRY_WRITE'));
REVOKE ALL ON fm_v14.m02_timeseries_telemetry FROM PUBLIC;
GRANT SELECT,INSERT ON fm_v14.m02_timeseries_telemetry TO fm_v14_telemetry_ingest;
GRANT SELECT ON fm_v14.m02_timeseries_telemetry TO fm_v14_m07;
-- M07 owns window/critical operators and submits HFG proposals; it has no FACT_WRITE.
CREATE TABLE fm_v14.m02_panel_groups (
 tenant_id uuid NOT NULL, subject_person_id uuid NOT NULL, panel_group_ref text NOT NULL,
 source_report_ref text NOT NULL, protocol_release_ref text NOT NULL,
 panel_kind text NOT NULL CHECK(panel_kind IN ('SALIVARY_CORTISOL_CURVE','OGTT_INSULIN_CURVE','SIBO_BREATH_CURVE','MICROBIOME_PANEL','OTHER_REGISTERED_PANEL')),
 PRIMARY KEY(tenant_id,subject_person_id,panel_group_ref),
 FOREIGN KEY(tenant_id,subject_person_id) REFERENCES fm_v14.m01_subjects
);
ALTER TABLE fm_v14.m02_health_facts ADD FOREIGN KEY(tenant_id,subject_person_id,panel_group_ref)
 REFERENCES fm_v14.m02_panel_groups(tenant_id,subject_person_id,panel_group_ref);
CREATE TRIGGER panels_immutable BEFORE UPDATE OR DELETE ON fm_v14.m02_panel_groups
 FOR EACH ROW EXECUTE FUNCTION fm_v14.append_only();
ALTER TABLE fm_v14.m02_panel_groups ENABLE ROW LEVEL SECURITY;
ALTER TABLE fm_v14.m02_panel_groups FORCE ROW LEVEL SECURITY;
CREATE POLICY panel_read ON fm_v14.m02_panel_groups FOR SELECT USING(fm_v14.has_scope(tenant_id,subject_person_id,'HEALTH_READ'));
CREATE POLICY panel_append ON fm_v14.m02_panel_groups FOR INSERT TO fm_v14_m02 WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,'FACT_WRITE'));
GRANT SELECT,INSERT ON fm_v14.m02_panel_groups TO fm_v14_m02;
GRANT SELECT ON fm_v14.m02_panel_groups TO fm_v14_m04,fm_v14_m07,fm_v14_m17;
GRANT SELECT ON fm_v14.m02_candidate_eligible_facts,fm_v14.m02_grade0_candidate_facts
 TO fm_v14_m02,fm_v14_m03,fm_v14_m04,fm_v14_m07,fm_v14_m08,fm_v14_m09,fm_v14_m11,fm_v14_m17,fm_v14_reader;

CREATE FUNCTION fm_v14.grade0_action_guard() RETURNS trigger LANGUAGE plpgsql SET search_path=pg_catalog,fm_v14 AS $$
BEGIN
 IF EXISTS(SELECT 1 FROM fm_v14.m11_plan_versions p WHERE p.tenant_id=NEW.tenant_id AND p.plan_version_ref=NEW.plan_version_ref
    AND p.delivery_grade='DELIVERY_GRADE_0_FOUNDATIONAL') AND
    NOT NEW.action_refs <@ ARRAY['FOUNDATIONAL_DIET','HYDRATION_ROUTINE','SLEEP_ROUTINE','LIFESTYLE_MICROSTEP']::text[] THEN
  RAISE EXCEPTION 'GRADE0_FOUNDATIONAL_ACTIONS_ONLY';
 END IF;
 RETURN NEW;
END $$;
CREATE TRIGGER grade0_action_guard BEFORE INSERT ON fm_v14.m11_plan_domain_sections
 FOR EACH ROW EXECUTE FUNCTION fm_v14.grade0_action_guard();
REVOKE ALL ON FUNCTION fm_v14.grade0_action_guard() FROM PUBLIC;

-- Pure routing helper. Flags must be resolved from the exact current M08 receipt.
-- This result queues reviews; it never signs a plan or clears a safety HOLD.
CREATE FUNCTION fm_v14.m17_required_review_roles(primary_role text,special_population boolean,dssi boolean,high_risk_supplement boolean)
 RETURNS text[] LANGUAGE plpgsql IMMUTABLE SET search_path=pg_catalog AS $$
DECLARE roles text[];
BEGIN
 IF primary_role IS NULL OR primary_role NOT IN ('NUTRITIONIST','HEALTH_MANAGER') OR special_population IS NULL OR dssi IS NULL OR high_risk_supplement IS NULL THEN
  RAISE EXCEPTION 'REVIEW_ROUTE_REQUIRES_VERIFIED_INPUT'; END IF;
 roles:=ARRAY[primary_role];
 IF special_population THEN roles:=array_append(roles,'PHYSICIAN'); END IF;
 IF dssi OR high_risk_supplement THEN roles:=array_append(roles,'CLINICAL_PHARMACIST'); END IF;
 RETURN roles;
END $$;
REVOKE ALL ON FUNCTION fm_v14.m17_required_review_roles(text,boolean,boolean,boolean) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION fm_v14.m17_required_review_roles(text,boolean,boolean,boolean) TO fm_v14_m17,fm_v14_m11;
COMMENT ON TABLE fm_v14.m02_timeseries_telemetry IS 'M02 batch raw telemetry; no fact head lock or per-point outbox; M07 aggregates then HFG';













-- BEGIN GENERATED PEV GUARD from core_schemas.PEV_EDGES
CREATE FUNCTION fm_v14.task_update_guard() RETURNS trigger LANGUAGE plpgsql
SET search_path=pg_catalog,fm_v14 AS $$
DECLARE edges jsonb:='{"RECEIVED":["CANCELLED","DENIED","GUARDED","SAFETY_HOLD"],"GUARDED":["CANCELLED","ROUTED","WAIT_RULE"],"ROUTED":["CANCELLED","EXECUTING","PLANNING","WAIT_USER"],"PLANNING":["CANCELLED","EXECUTING","HITL","WAIT_RULE","WAIT_USER"],"EXECUTING":["CANCELLED","HITL","VERIFYING","WAIT_EXTERNAL"],"VERIFYING":["CANCELLED","HITL","REPAIRING","SUCCEEDED","WAIT_CONFIRMATION","WAIT_PROFESSIONAL"],"REPAIRING":["CANCELLED","EXECUTING","HITL"],"WAIT_USER":["CANCELLED","GUARDED","HITL"],"WAIT_EXTERNAL":["CANCELLED","GUARDED","HITL"],"WAIT_RULE":["CANCELLED","GUARDED","HITL"],"WAIT_PROFESSIONAL":["CANCELLED","GUARDED","HITL"],"WAIT_CONFIRMATION":["CANCELLED","GUARDED"],"SAFETY_HOLD":["CANCELLED","HITL"],"HITL":["CANCELLED","GUARDED"],"DENIED":[],"CANCELLED":[],"SUCCEEDED":[]}'::jsonb;
BEGIN
 IF NEW.tenant_id<>OLD.tenant_id OR NEW.subject_person_id<>OLD.subject_person_id OR NEW.task_id<>OLD.task_id THEN
   RAISE EXCEPTION 'Immutable task identity'; END IF;
 IF NEW.task_version<>OLD.task_version+1 THEN RAISE EXCEPTION 'STALE_VERSION'; END IF;
 IF NEW.max_steps_per_turn>OLD.max_steps_per_turn THEN RAISE EXCEPTION 'Budget escalation forbidden'; END IF;
 IF NEW.runtime_state<>OLD.runtime_state AND NOT coalesce((edges->OLD.runtime_state) ? NEW.runtime_state,false) THEN
   RAISE EXCEPTION 'Illegal PEV edge'; END IF;
 IF NEW.runtime_state='REPAIRING' AND OLD.runtime_state<>'REPAIRING'
    AND (OLD.repair_count<>0 OR NEW.repair_count<>OLD.repair_count+1) THEN
   RAISE EXCEPTION 'Exactly one counted semantic repair is permitted'; END IF;
 IF NEW.turn_id=OLD.turn_id AND NEW.runtime_state='EXECUTING' AND OLD.runtime_state<>'EXECUTING'
    AND NEW.steps_used<>OLD.steps_used+1 THEN
   RAISE EXCEPTION 'Entering execution must atomically consume one step'; END IF;
 IF NEW.turn_id=OLD.turn_id THEN
   IF NEW.steps_used<OLD.steps_used OR NEW.repair_count<OLD.repair_count
      OR NEW.natural_language_question_rounds<OLD.natural_language_question_rounds THEN
     RAISE EXCEPTION 'Budget counters cannot roll back'; END IF;
 ELSE
   -- This reference must be authenticated by middleware against a registered
   -- NEW user input event. A custom GUC alone is not proof of authenticity.
   IF OLD.runtime_state<>'WAIT_USER' OR NEW.runtime_state<>'GUARDED'
      OR nullif(current_setting('fm_v14.new_user_turn_event_ref',true),'') IS NULL THEN
     RAISE EXCEPTION 'Unverified turn reset'; END IF;
 END IF;
 RETURN NEW;
END $$;
CREATE TRIGGER task_transition_guard BEFORE UPDATE ON fm_v14.m04_tasks
 FOR EACH ROW EXECUTE FUNCTION fm_v14.task_update_guard();
REVOKE ALL ON FUNCTION fm_v14.task_update_guard() FROM PUBLIC;
-- END GENERATED PEV GUARD

COMMIT;
