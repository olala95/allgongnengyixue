"""Append the isolated M16/M03 candidate block, preserving prior module DDL."""
from pathlib import Path
B=Path(__file__).resolve().parent;SS=B.parents[1]/'00_权威合同_SingleSource'
block=r'''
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
CREATE FUNCTION fm_v14.m16_release_active(t uuid,r text) RETURNS boolean LANGUAGE sql STABLE
 SET search_path=pg_catalog,fm_v14 AS $$
 SELECT EXISTS(SELECT 1 FROM fm_v14.m16_knowledge_releases k
  JOIN fm_v14.m16_release_seals s USING(tenant_id,release_ref)
  WHERE k.tenant_id=t AND k.release_ref=r AND k.environment_scope='PRODUCTION'
   AND k.approval_status='APPROVED' AND k.enabled AND k.valid_from<=statement_timestamp() AND statement_timestamp()<k.valid_until
   AND NOT EXISTS(SELECT 1 FROM fm_v14.m16_release_revocations v WHERE v.tenant_id=t AND v.release_ref=r))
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
'''
p=SS/'core_contracts.sql';s=p.read_text(encoding='utf-8')
if '-- BEGIN M16 M03 CANDIDATE' in s:
    a=s.index('-- BEGIN M16 M03 CANDIDATE');z=s.index('-- END M16 M03 CANDIDATE 1.0',a)+len('-- END M16 M03 CANDIDATE 1.0');s=s[:a]+s[z:]
p.write_text(s.replace('\nCOMMIT;',block+'\nCOMMIT;'),encoding='utf-8')
print('Appended M16/M03 candidate DDL, legacy writes frozen')
