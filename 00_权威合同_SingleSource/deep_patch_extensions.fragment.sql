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

-- delivery_grade is declared in core m11_plan_versions CREATE TABLE.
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
