"""Real PG16 tests of the approved canonical development CR20 SQL."""
import json
import os
from pathlib import Path
import re
import unittest
from uuid import UUID
import psycopg
from psycopg.conninfo import make_conninfo
from synthetic_graph_port import SyntheticOperatorContext,synthetic_graph_transaction

HERE=Path(__file__).resolve().parent
ROOT=next(p for p in HERE.parents if (p/'00_权威合同_SingleSource').is_dir())
URL=os.environ['M16_CR20_DATABASE_URL']
ADMIN=psycopg.connect(URL,autocommit=True)
DATABASE=ADMIN.execute('SELECT current_database()').fetchone()[0]
if not re.fullmatch(r'fm_v14_synthetic_m16cr20_[a-z0-9_]+',DATABASE):
    raise SystemExit('isolated CR20 test database required')
T1=UUID('10000000-0000-4000-8000-000000000001')
T2=UUID('20000000-0000-4000-8000-000000000002')
CONTEXT=SyntheticOperatorContext(T1,'SYNTHETIC-OPERATOR-A')
RESULTS=[]


def connect(user='m16cr20_app',database=DATABASE):
    return psycopg.connect(make_conninfo(URL,user=user,password='synthetic-only',dbname=database),autocommit=True)


def prepare():
    ADMIN.execute("SET fm_v14.synthetic_ddl='on'")
    ADMIN.execute((ROOT/'00_权威合同_SingleSource/core_contracts.sql').read_text('utf-8'))
    # Exercise the canonical source directly; do not patch it in the harness.
    bfs=(ROOT/'00_权威合同_SingleSource/m16_recursive_path_contract.sql').read_text('utf-8')
    needle='fm_v14.m16_release_queryable(p_tenant_id,p_release_ref)'
    assert bfs.count(needle)==1
    assert 'fm_v14.m16_release_active(p_tenant_id,p_release_ref)' not in bfs
    ADMIN.execute(bfs)
    for login,role in [('m16cr20_app','fm_v14_m04'),('m16cr20_reader','fm_v14_reader'),('m16cr20_publisher','fm_v14_m16_publisher')]:
        ADMIN.execute(f"CREATE ROLE {login} LOGIN INHERIT NOSUPERUSER NOBYPASSRLS NOCREATEROLE NOCREATEDB PASSWORD 'synthetic-only'")
        ADMIN.execute(f'GRANT {role} TO {login}')
    cases=[(T1,'VALID',-1,1,True),(T1,'NO_SEAL',-1,1,False),
           (T1,'EXPIRED',-2,-1,True),(T1,'FUTURE',1,2,True),
           (T1,'REVOKED',-1,1,True),(T2,'VALID',-1,1,True)]
    for tenant,release,start,end,sealed in cases:
        ADMIN.execute("SELECT set_config('fm_v14.tenant_id',%s,false)",(str(tenant),))
        ADMIN.execute("""INSERT INTO fm_v14.m16_knowledge_releases
          (tenant_id,release_ref,release_version,baseline_release_ref,environment_scope,approval_status,manifest_sha256,manifest_artifact_ref,valid_from,valid_until)
          VALUES(%s,%s,1,'ARCH-20261102-V1.4-CANDIDATE','SYNTHETIC_DEV_SANDBOX_ONLY','SYNTHETIC_TEST_FIXTURE',repeat('a',64),'SYNTHETIC-NOT-APPROVAL',now()+%s*interval '1 day',now()+%s*interval '1 day')""",
          (tenant,release,start,end))
        if release=='VALID':
            ADMIN.execute("""INSERT INTO fm_v14.m16_evidence_sources
              (tenant_id,release_ref,source_ref,source_version,canonical_url,source_content_sha256,publisher,study_design,retraction_checked_at,source_snapshot_ref,license_ref)
              VALUES(%s,%s,'SOURCE','fixture-v1','https://example.invalid/synthetic',repeat('a',64),'SYNTHETIC','BIOCHEMICAL_MECHANISM',now(),'SNAPSHOT','SYNTHETIC-LICENSE')""",(tenant,release))
            for n in (1,2):
                ADMIN.execute("""INSERT INTO fm_v14.m16_kg_nodes
                  (tenant_id,release_ref,node_id,canonical_code,node_type,label,pathway_codes,evidence_source_ref)
                  VALUES(%s,%s,%s,%s,'METABOLITE','Synthetic',ARRAY['ONE_CARBON'],'SOURCE')""",
                  (tenant,release,UUID(int=n),'SYNTHETIC-'+('A' if n==1 else 'B')))
            ADMIN.execute("""INSERT INTO fm_v14.m16_kg_edges
              (tenant_id,release_ref,edge_id,from_node_id,to_node_id,relation_type,pathway_code,evidence_source_ref,evidence_tier,grade_level,edge_semantics)
              VALUES(%s,%s,%s,%s,%s,'CONVERTS_TO','ONE_CARBON','SOURCE','EVIDENCE_TIER_C','NOT_ASSESSED','BIOCHEMICAL')""",
              (tenant,release,UUID(int=100),UUID(int=1),UUID(int=2)))
            ADMIN.execute("""INSERT INTO fm_v14.m16_kb_staging_quarantine
              (tenant_id,quarantine_id,source_url,content_sha256,sanitized_content_ref,retrieval_policy_ref,scrubber_receipt_ref,fetched_at)
              VALUES(%s,%s,'https://example.invalid/synthetic',repeat('b',64),'SYNTHETIC','SYNTHETIC','SYNTHETIC',now())""",(tenant,UUID(int=200)))
            ADMIN.execute("""INSERT INTO fm_v14.m16_curation_decisions
              (tenant_id,decision_ref,quarantine_id,professional_review_decision_ref,reviewer_qualification_ref,decision,approved_content_sha256,target_release_ref,decided_at)
              VALUES(%s,'SYNTHETIC-CURATION',%s,'SYNTHETIC-NOT-REAL-APPROVAL','SYNTHETIC-NOT-REAL-CREDENTIAL','APPROVED_FOR_NEW_RELEASE',repeat('b',64),%s,now())""",
              (tenant,UUID(int=200),release))
            ADMIN.execute("""INSERT INTO fm_v14.m16_kb_canonical_chunks
              (tenant_id,release_ref,chunk_id,source_ref,source_version,content,content_sha256,excerpt_locator,study_design,evidence_tier,grade_level,population_scope_codes,claim_scope_code,jurisdiction,language,curation_decision_ref,non_personal_content)
              VALUES(%s,%s,%s,'SOURCE','fixture-v1','SYNTHETIC-NOT-PATIENT',repeat('b',64),'fixture','BIOCHEMICAL_MECHANISM','EVIDENCE_TIER_C','NOT_ASSESSED',ARRAY['SYNTHETIC'],'MECHANISM_ONLY','SYNTHETIC','zh','SYNTHETIC-CURATION',true)""",
              (tenant,release,UUID(int=300)))
        if sealed:
            ADMIN.execute("INSERT INTO fm_v14.m16_release_seals(tenant_id,release_ref,verification_receipt_ref) VALUES(%s,%s,'SYNTHETIC-NOT-REAL-APPROVAL')",(tenant,release))
        if release=='REVOKED':
            ADMIN.execute("INSERT INTO fm_v14.m16_release_revocations(tenant_id,release_ref,reason_code,revocation_receipt_ref) VALUES(%s,%s,'SYNTHETIC','SYNTHETIC-NOT-REAL-RECEIPT')",(tenant,release))
    extension=(ROOT/'00_权威合同_SingleSource/m16_retrieval_extensions.sql').read_text('utf-8')
    guard=re.search(r'CREATE FUNCTION fm_v14\.m16_embedding_guard\(\)[\s\S]*?\$\$;',extension).group(0)
    ADMIN.execute(guard)
    ADMIN.execute("""CREATE TABLE fm_v14.synthetic_cr20_embedding_probe(tenant_id uuid,release_ref text);
      CREATE TRIGGER guard BEFORE INSERT ON fm_v14.synthetic_cr20_embedding_probe FOR EACH ROW EXECUTE FUNCTION fm_v14.m16_embedding_guard();
      ALTER TABLE fm_v14.synthetic_cr20_embedding_probe ENABLE ROW LEVEL SECURITY;
      ALTER TABLE fm_v14.synthetic_cr20_embedding_probe FORCE ROW LEVEL SECURITY;
      CREATE POLICY tenant ON fm_v14.synthetic_cr20_embedding_probe USING(tenant_id=fm_v14.ctx_tenant());
      CREATE POLICY active ON fm_v14.synthetic_cr20_embedding_probe AS RESTRICTIVE FOR SELECT TO fm_v14_m04 USING(fm_v14.m16_release_active(tenant_id,release_ref));
      GRANT SELECT ON fm_v14.synthetic_cr20_embedding_probe TO fm_v14_m04;
      GRANT INSERT ON fm_v14.synthetic_cr20_embedding_probe TO fm_v14_m16_publisher;""")
    # Probe policy visibility without applying the insert guard as a publisher.
    ADMIN.execute('ALTER TABLE fm_v14.synthetic_cr20_embedding_probe DISABLE TRIGGER guard')
    ADMIN.execute("INSERT INTO fm_v14.synthetic_cr20_embedding_probe VALUES(%s,'VALID')",(T1,))
    ADMIN.execute('ALTER TABLE fm_v14.synthetic_cr20_embedding_probe ENABLE TRIGGER guard')
    ADMIN.execute('RESET ALL')


def queryable(c,release='VALID',tenant=T1):
    return c.execute('SELECT fm_v14.m16_release_queryable(%s,%s)',(tenant,release)).fetchone()[0] is True


class CR20Tests(unittest.TestCase):
    def setUp(self):
        self.c=connect()
        self.addCleanup(self.c.close)
    def port(self,**kwargs):
        return synthetic_graph_transaction(self.c,verified_context=CONTEXT,**kwargs)
    def test_01_synthetic_bfs_positive(self):
        with self.port():
            self.assertTrue(queryable(self.c))
            result=self.c.execute("SELECT fm_v14.m16_bounded_bfs(%s,'VALID','SYNTHETIC-A','ONE_CARBON','DOWNSTREAM',ARRAY['CONVERTS_TO'],2,10,10,10,false)",(T1,)).fetchone()[0]
            self.assertEqual(result['status'],'OK_WITHIN_BOUNDED_SCOPE')
            self.assertEqual(result['returned_path_count'],1)
    def test_02_active_never_accepts_synthetic(self):
        with self.port():
            self.assertFalse(self.c.execute("SELECT fm_v14.m16_release_active(%s,'VALID')",(T1,)).fetchone()[0])
    def test_03_graph_only_no_chunks_rag_or_legacy(self):
        with self.port():
            self.assertEqual(self.c.execute('SELECT count(*) FROM fm_v14.m16_kg_nodes').fetchone()[0],2)
            for table in ('m16_kb_canonical_chunks','m16_rag_eligible_chunks','m16_kg_nodes_legacy_projection','m16_kg_edges_legacy_projection','synthetic_cr20_embedding_probe'):
                self.assertEqual(self.c.execute('SELECT count(*) FROM fm_v14.'+table).fetchone()[0],0,table)
    def test_04_unsealed_denied(self):
        with self.port(): self.assertFalse(queryable(self.c,'NO_SEAL'))
    def test_05_expired_denied(self):
        with self.port(): self.assertFalse(queryable(self.c,'EXPIRED'))
    def test_06_future_denied(self):
        with self.port(): self.assertFalse(queryable(self.c,'FUTURE'))
    def test_07_revoked_denied(self):
        with self.port(): self.assertFalse(queryable(self.c,'REVOKED'))
    def test_08_cross_tenant_denied(self):
        with self.port(): self.assertFalse(queryable(self.c,tenant=T2))
    def test_09_missing_actor_denied(self):
        with self.port():
            self.c.execute("SELECT set_config('fm_v14.actor_ref','',true)")
            self.assertFalse(queryable(self.c))
    def test_10_wrong_identity_cannot_execute(self):
        with connect('m16cr20_reader') as reader:
            with self.assertRaises(psycopg.errors.InsufficientPrivilege):
                reader.execute("SELECT fm_v14.m16_release_queryable(%s,'VALID')",(T1,))
    def test_11_session_on_without_transaction_marker_denied(self):
        self.c.execute("SELECT set_config('fm_v14.tenant_id',%s,false),set_config('fm_v14.actor_ref','SYNTHETIC',false),set_config('fm_v14.synthetic_path_query','on',false)",(str(T1),))
        self.assertFalse(queryable(self.c))
    def test_12_stale_session_marker_denied(self):
        self.c.execute("SELECT set_config('fm_v14.tenant_id',%s,false),set_config('fm_v14.actor_ref','SYNTHETIC',false),set_config('fm_v14.synthetic_path_query','on',false),set_config('fm_v14.synthetic_transaction',pg_current_xact_id()::text,false)",(str(T1),))
        self.assertFalse(queryable(self.c))
    def test_13_pool_reuse_cleans_context(self):
        with self.port(): self.assertTrue(queryable(self.c))
        self.assertFalse(queryable(self.c))
        with synthetic_graph_transaction(self.c,verified_context=SyntheticOperatorContext(T2,'SYNTHETIC-B')):
            self.assertTrue(queryable(self.c,tenant=T2))
            self.assertFalse(queryable(self.c,tenant=T1))
        self.assertFalse(queryable(self.c,tenant=T2))
    def test_14_readonly_rejects_write_and_cleans_rollback(self):
        with self.assertRaises(psycopg.errors.ReadOnlySqlTransaction):
            with self.port(): self.c.execute('INSERT INTO fm_v14.m04_tasks(tenant_id) VALUES(%s)',(T1,))
        self.assertFalse(queryable(self.c))
    def test_15_timeout_rolls_back_and_cleans_pool(self):
        with self.assertRaises(psycopg.errors.QueryCanceled):
            with self.port(timeout_ms=30): self.c.execute('SELECT pg_sleep(0.2)')
        self.assertFalse(queryable(self.c))
    def test_16_non_synthetic_database_port_denied(self):
        with connect(database='postgres') as denied:
            with self.assertRaises(PermissionError):
                with synthetic_graph_transaction(denied,verified_context=CONTEXT): self.fail('unexpected admission')
    def test_17_superuser_port_denied(self):
        with self.assertRaises(PermissionError):
            with synthetic_graph_transaction(ADMIN,verified_context=CONTEXT): self.fail('unexpected admission')
    def test_18_embedding_guard_rejects_synthetic(self):
        with connect('m16cr20_publisher') as publisher:
            publisher.execute("SELECT set_config('fm_v14.tenant_id',%s,false)",(str(T1),))
            with self.assertRaises(psycopg.errors.RaiseException) as caught:
                publisher.execute("INSERT INTO fm_v14.synthetic_cr20_embedding_probe VALUES(%s,'VALID')",(T1,))
            self.assertIn('WAIT_RELEASE',str(caught.exception))
    def test_19_exact_production_body_and_readonly_attributes(self):
        patch=(ROOT/'00_权威合同_SingleSource/core_contracts.sql').read_text('utf-8')
        body=re.search(r'FUNCTION fm_v14\.m16_release_active[\s\S]*?AS \$\$([\s\S]*?)\$\$;',patch).group(1)
        self.assertNotIn('SYNTHETIC',body)
        self.assertNotIn('synthetic_path_query',body)
        fn=self.c.execute("SELECT provolatile,prosecdef,proconfig FROM pg_proc WHERE oid='fm_v14.m16_release_queryable(uuid,text)'::regprocedure").fetchone()
        self.assertEqual(fn[0],'s'); self.assertFalse(fn[1])
        self.assertIn('search_path=pg_catalog, fm_v14',fn[2])

if __name__=='__main__':
    prepare()
    suite=unittest.defaultTestLoader.loadTestsFromTestCase(CR20Tests)
    result=unittest.TextTestRunner(verbosity=2).run(suite)
    report={'scope':'CR20_APPROVED_CANONICAL_DEVELOPMENT_SYNTHETIC_ONLY','tests':result.testsRun,
            'passed':result.wasSuccessful(),'canonical_sql_executed_without_harness_patch':True,
            'private_oracle_used':False,'embedding_test_scope':'actual guard and SELECT policy on isolated probe; vector/search extensions not tested',
            'production_authorized':False,'cr20_development_approved':True,'production_cr_approved':False}
    Path(os.environ.get('M16_CR20_EVIDENCE','m16-cr20-candidate-evidence.json')).write_text(json.dumps(report,indent=2)+'\n','utf-8')
    ADMIN.close()
    raise SystemExit(not result.wasSuccessful())
