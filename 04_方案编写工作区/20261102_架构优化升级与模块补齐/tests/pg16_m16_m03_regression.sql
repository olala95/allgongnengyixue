-- Prepared negative assertions. NOT_RUN until invoked on a disposable PG16 DB.
\set ON_ERROR_STOP on
\encoding UTF8
BEGIN;
DO $$ BEGIN
 IF current_database() !~ '^fm_v14_synthetic_[a-z0-9_]+$'
 OR current_setting('server_version_num')::integer NOT BETWEEN 160000 AND 169999 THEN
 RAISE EXCEPTION 'PG16 disposable synthetic database required'; END IF;
END $$;
SELECT set_config('fm_v14.tenant_id','10000000-0000-4000-8000-000000000001',true);
INSERT INTO fm_v14.m16_knowledge_releases(tenant_id,release_ref,release_version,baseline_release_ref,
 environment_scope,approval_status,manifest_sha256,manifest_artifact_ref,valid_from,valid_until)
SELECT '10000000-0000-4000-8000-000000000001',r,1,'ARCH-20261102-V1.4-CANDIDATE',
 'SYNTHETIC_DEV_SANDBOX_ONLY','SYNTHETIC_TEST_FIXTURE',repeat('a',64),'SYNTHETIC-MANIFEST','2026-11-02T00:00:00Z','2027-11-02T00:00:00Z'
FROM unnest(ARRAY['SYNTHETIC-KB-A','SYNTHETIC-KB-B']) r;
INSERT INTO fm_v14.m16_evidence_sources(tenant_id,release_ref,source_ref,source_version,canonical_url,source_content_sha256,
 publisher,study_design,retraction_checked_at,source_snapshot_ref,license_ref)
SELECT tenant_id,release_ref,'SYNTHETIC-SOURCE','fixture-v1','https://example.invalid/synthetic',repeat('a',64),
 'SYNTHETIC-PUBLISHER','BIOCHEMICAL_MECHANISM',clock_timestamp(),'SYNTHETIC-SNAPSHOT','SYNTHETIC-LICENSE'
FROM fm_v14.m16_knowledge_releases WHERE release_ref LIKE 'SYNTHETIC-KB-%';
INSERT INTO fm_v14.m16_kg_nodes(tenant_id,release_ref,node_id,canonical_code,node_type,label,pathway_codes,evidence_source_ref)
VALUES('10000000-0000-4000-8000-000000000001','SYNTHETIC-KB-A','00000000-0000-4000-8000-000000000001','SYNTHETIC-A','METABOLITE','Synthetic A',ARRAY['ONE_CARBON'],'SYNTHETIC-SOURCE'),
 ('10000000-0000-4000-8000-000000000001','SYNTHETIC-KB-B','00000000-0000-4000-8000-000000000002','SYNTHETIC-B','METABOLITE','Synthetic B',ARRAY['ONE_CARBON'],'SYNTHETIC-SOURCE');
DO $$ BEGIN
 BEGIN
  INSERT INTO fm_v14.m16_kg_edges(tenant_id,release_ref,edge_id,from_node_id,to_node_id,relation_type,pathway_code,
  evidence_source_ref,evidence_tier,grade_level,edge_semantics)
  VALUES('10000000-0000-4000-8000-000000000001','SYNTHETIC-KB-A',gen_random_uuid(),
   '00000000-0000-4000-8000-000000000001','00000000-0000-4000-8000-000000000002','CONVERTS_TO','ONE_CARBON','SYNTHETIC-SOURCE','EVIDENCE_TIER_C','NOT_ASSESSED','BIOCHEMICAL');
  RAISE EXCEPTION 'M16-PG-001 cross-release edge unexpectedly accepted';
 EXCEPTION WHEN foreign_key_violation THEN NULL; END;
 IF fm_v14.m16_release_active('10000000-0000-4000-8000-000000000001','SYNTHETIC-KB-A') THEN
  RAISE EXCEPTION 'M16-PG-002 unapproved synthetic release active'; END IF;
 IF has_table_privilege('fm_v14_m04','fm_v14.m16_kb_staging_quarantine','SELECT') THEN
  RAISE EXCEPTION 'M16-PG-003 model runtime can read quarantine'; END IF;
 IF has_table_privilege('fm_v14_m16','fm_v14.m16_kb_canonical_chunks','INSERT') THEN
  RAISE EXCEPTION 'M16-PG-004 retriever can publish canonical chunks'; END IF;
 IF has_table_privilege('fm_v14_m16','fm_v14.kg_nodes','INSERT')
 OR has_table_privilege('fm_v14_m04','fm_v14.kg_nodes','SELECT') THEN
  RAISE EXCEPTION 'M16-PG-005 legacy graph still writable'; END IF;
 IF has_table_privilege('fm_v14_m03','fm_v14.m02_health_facts','INSERT')
 OR has_table_privilege('fm_v14_m03','fm_v14.m04_clinical_hypotheses','SELECT') THEN
  RAISE EXCEPTION 'M03-PG-006 source write or hypothesis-to-fact visibility'; END IF;
 BEGIN
  INSERT INTO fm_v14.m16_kb_staging_quarantine(tenant_id,quarantine_id,source_url,content_sha256,sanitized_content_ref,
    retrieval_policy_ref,scrubber_receipt_ref,fetched_at,eligible_for_rag)
  VALUES('10000000-0000-4000-8000-000000000001',gen_random_uuid(),'https://example.invalid/synthetic',repeat('a',64),'SYNTHETIC',
    'SYNTHETIC-POLICY','SYNTHETIC-SCRUBBER',clock_timestamp(),true);
  RAISE EXCEPTION 'M16-PG-007 quarantine eligible unexpectedly accepted';
 EXCEPTION WHEN check_violation THEN NULL; END;
 IF EXISTS(SELECT 1 FROM pg_indexes WHERE schemaname='fm_v14' AND tablename='m16_kb_staging_quarantine'
    AND (indexdef LIKE '%USING hnsw%' OR indexdef LIKE '%USING paradedb%' OR indexdef LIKE '%USING bm25%')) THEN
  RAISE EXCEPTION 'M16-PG-008 quarantine indexed for RAG'; END IF;
END $$;
INSERT INTO fm_v14.m16_release_seals(tenant_id,release_ref,verification_receipt_ref)
VALUES('10000000-0000-4000-8000-000000000001','SYNTHETIC-KB-A','SYNTHETIC-NOT-REAL-APPROVAL');
DO $$ BEGIN
 BEGIN
  INSERT INTO fm_v14.m16_kg_nodes(tenant_id,release_ref,node_id,canonical_code,node_type,label,pathway_codes,evidence_source_ref)
  VALUES('10000000-0000-4000-8000-000000000001','SYNTHETIC-KB-A',gen_random_uuid(),'FORBIDDEN','METABOLITE','Synthetic',ARRAY['ONE_CARBON'],'SYNTHETIC-SOURCE');
  RAISE EXCEPTION 'M16-PG-009 sealed release extended';
 EXCEPTION WHEN raise_exception THEN IF SQLERRM<>'M16_RELEASE_SEALED' THEN RAISE; END IF; END;
 IF NOT EXISTS(SELECT 1 FROM pg_class c JOIN pg_namespace n ON n.oid=c.relnamespace
  WHERE n.nspname='fm_v14' AND c.relname='m03_person_profile_base' AND 'security_invoker=true'=ANY(c.reloptions)) THEN
  RAISE EXCEPTION 'M03-PG-010 invoker view missing'; END IF;
END $$;
ROLLBACK;
\echo Prepared M16/M03 assertions 001 through 010 completed; all fixtures rolled back.
-- Still required separately: actual HNSW/lexical EXPLAIN and RLS, CTE timeout,
-- concurrency seal/insert and revocation/read, M01/M02/M11 authenticated APIs.
