"""CR19 SQL/Python byte and per-depth BFS golden vectors, synthetic graph only."""
import copy
import hashlib
import json
import os
from pathlib import Path
import unittest
import sys
from uuid import UUID
import psycopg
from pydantic import ValidationError
from psycopg.types.json import Jsonb
import test_cr20_pg16_candidate as base
sys.path.insert(0,str(base.ROOT/'00_权威合同_SingleSource'))
from core_schemas import M16PathQuery
from cr19_synthetic_path_port import SyntheticM16GraphPort
from synthetic_graph_port import synthetic_graph_transaction
from cr19_codec_candidate import VERSION,BUDGETS,integer,text,strings,uuids,request_bytes,path_bytes,result_bytes,sha
from cr19_bfs_reference import reference_bfs
from cr19_result_candidate import M16PathQueryResultCandidate

HERE=Path(__file__).resolve().parent
VECTORS=[]
NODES=[{'node_id':str(UUID(int=i)),'canonical_code':code,'pathway_codes':['ONE_CARBON']}
       for i,code in enumerate(['ROOT','ZETA','ALPHA','N4','N5','N6','ISOLATED'],1)]
EDGES=[{'edge_id':str(UUID(int=i)),'from_node_id':str(UUID(int=a)),'to_node_id':str(UUID(int=b)),
        'relation_type':'CONVERTS_TO','pathway_code':'ONE_CARBON','edge_semantics':'BIOCHEMICAL'}
       for i,a,b in [(101,1,2),(102,1,3),(201,2,4),(202,2,5),(203,2,6),(301,4,1)]]
QUERY=dict(tenant_id=str(base.T1),graph_release_ref='PATHS',start_node_code='ROOT',pathway_code='ONE_CARBON',
           direction='DOWNSTREAM',allowed_relations=['CONVERTS_TO'],max_depth=3,max_rows=20,max_frontier=20,
           max_expansions=50,statement_timeout_ms=1500,include_action_constraints=False)
SQL_SHA=''


def prepare():
    global SQL_SHA
    base.prepare()
    for name in ('cr19_codec_candidate.sql','cr19_bfs_candidate.sql'):
        base.ADMIN.execute((HERE/name).read_text('utf-8'))
    combined=b''.join(integer(len((HERE/name).read_bytes()))+(HERE/name).read_bytes()
                      for name in ('cr20_gate_candidate.sql','cr19_codec_candidate.sql','cr19_bfs_candidate.sql'))
    SQL_SHA=hashlib.sha256(combined).hexdigest()
    signature='fm_v14.m16_bounded_bfs_v2_candidate(uuid,text,text,text,text,text[],integer,integer,integer,integer,boolean,integer)'
    base.ADMIN.execute(f"ALTER FUNCTION {signature} SET fm_v14.cr19_sql_contract_sha256='{SQL_SHA}'")
    for release,reverse in [('PATHS',False),('PATHS_REVERSED',True)]:
        base.ADMIN.execute("SELECT set_config('fm_v14.tenant_id',%s,false)",(str(base.T1),))
        base.ADMIN.execute("""INSERT INTO fm_v14.m16_knowledge_releases
          (tenant_id,release_ref,release_version,baseline_release_ref,environment_scope,approval_status,manifest_sha256,manifest_artifact_ref,valid_from,valid_until)
          VALUES(%s,%s,1,'ARCH-20261102-V1.4-CANDIDATE','SYNTHETIC_DEV_SANDBOX_ONLY','SYNTHETIC_TEST_FIXTURE',repeat('a',64),'SYNTHETIC-NOT-APPROVAL',now()-interval '1 day',now()+interval '1 day')""",(base.T1,release))
        base.ADMIN.execute("""INSERT INTO fm_v14.m16_evidence_sources
          (tenant_id,release_ref,source_ref,source_version,canonical_url,source_content_sha256,publisher,study_design,retraction_checked_at,source_snapshot_ref,license_ref)
          VALUES(%s,%s,'SOURCE','fixture-v1','https://example.invalid/synthetic',repeat('a',64),'SYNTHETIC','BIOCHEMICAL_MECHANISM',now(),'SNAPSHOT','SYNTHETIC-LICENSE')""",(base.T1,release))
        for n in reversed(NODES) if reverse else NODES:
            base.ADMIN.execute("""INSERT INTO fm_v14.m16_kg_nodes(tenant_id,release_ref,node_id,canonical_code,node_type,label,pathway_codes,evidence_source_ref)
              VALUES(%s,%s,%s,%s,'METABOLITE','Synthetic',ARRAY['ONE_CARBON'],'SOURCE')""",(base.T1,release,UUID(n['node_id']),n['canonical_code']))
        for e in reversed(EDGES) if reverse else EDGES:
            base.ADMIN.execute("""INSERT INTO fm_v14.m16_kg_edges
              (tenant_id,release_ref,edge_id,from_node_id,to_node_id,relation_type,pathway_code,evidence_source_ref,evidence_tier,grade_level,edge_semantics)
              VALUES(%s,%s,%s,%s,%s,'CONVERTS_TO','ONE_CARBON','SOURCE','EVIDENCE_TIER_C','NOT_ASSESSED','BIOCHEMICAL')""",
              (base.T1,release,UUID(e['edge_id']),UUID(e['from_node_id']),UUID(e['to_node_id'])))
        base.ADMIN.execute("INSERT INTO fm_v14.m16_release_seals(tenant_id,release_ref,verification_receipt_ref) VALUES(%s,%s,'SYNTHETIC-NOT-REAL-APPROVAL')",(base.T1,release))
    base.ADMIN.execute('RESET ALL')


class CR19Tests(unittest.TestCase):
    def setUp(self):
        self.c=base.connect()
        self.addCleanup(self.c.close)
    def port(self):
        return synthetic_graph_transaction(self.c,verified_context=base.CONTEXT)
    def bytes_equal(self,kind,payload,expected):
        raw=bytes(self.c.execute('SELECT fm_v14.m16_candidate_'+kind+'_bytes(%s)',(Jsonb(payload),)).fetchone()[0])
        self.assertEqual(raw,expected)
        VECTORS.append({'kind':kind,'input':payload,'bytes_hex':raw.hex(),'sha256':sha(raw)})
    def parity(self,**changes):
        query=dict(QUERY,**changes)
        expected=reference_bfs(NODES,EDGES,query,SQL_SHA)
        with self.port():
            actual=self.c.execute("""SELECT fm_v14.m16_bounded_bfs_v2_candidate
              (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)""",
              tuple(query[k] for k in ('tenant_id','graph_release_ref','start_node_code','pathway_code','direction','allowed_relations',
                                       'max_depth','max_rows','max_frontier','max_expansions','include_action_constraints','statement_timeout_ms'))).fetchone()[0]
        M16PathQueryResultCandidate.model_validate_json(json.dumps(actual))
        actual.pop('executed_at')
        self.assertEqual(actual,expected)
        VECTORS.append({'kind':'bfs','request':query,'result':actual})
        return actual
    def test_01_request_unicode_uuid_and_relation_order_bytes(self):
        with self.port():
            for release in ('发布_é','发布_e\u0301','ASCII'):
                for relations in (['CONVERTS_TO','ASSOCIATED_WITH'],['ASSOCIATED_WITH','CONVERTS_TO']):
                    payload=dict(QUERY,graph_release_ref=release,allowed_relations=relations)
                    self.bytes_equal('request',payload,request_bytes(payload))
            self.assertNotEqual(request_bytes(dict(QUERY,graph_release_ref='é')),request_bytes(dict(QUERY,graph_release_ref='e\u0301')))
    def test_02_primitive_empty_arrays_and_multibyte_length(self):
        with self.port():
            for values in ([],['中文','é'],['e\u0301']):
                raw=bytes(self.c.execute('SELECT fm_v14.m16_candidate_strings(%s::text[])',(values,)).fetchone()[0])
                self.assertEqual(raw,strings(values))
                VECTORS.append({'kind':'string_array','input':values,'bytes_hex':raw.hex(),'sha256':sha(raw)})
            for values in ([],[str(UUID(int=0)),str(UUID(int=2**128-1))]):
                raw=bytes(self.c.execute('SELECT fm_v14.m16_candidate_uuids(%s::uuid[])',([UUID(v) for v in values],)).fetchone()[0])
                self.assertEqual(raw,uuids(values))
    def test_03_path_and_result_bytes_with_empty_or_truncated_paths(self):
        path=dict(graph_release_ref='图谱',path_index=0,depth=1,node_ids=[str(UUID(int=1)),str(UUID(int=2))],
                  edge_ids=[str(UUID(int=101))],algorithm_version=VERSION)
        with self.port():
            self.bytes_equal('path',path,path_bytes(path))
            for status,reason,paths in [('NOT_FOUND',None,[]),('TRUNCATED','MAX_ROWS',[]),('OK_WITHIN_BOUNDED_SCOPE',None,[path])]:
                payload=dict(QUERY,graph_release_ref='图谱',request_sha256='a'*64,status=status,truncation_reason=reason,paths=paths,
                             discovered_states=2,max_frontier_seen=1,algorithm_version=VERSION,sql_contract_sha256=SQL_SHA)
                self.bytes_equal('result',payload,result_bytes(payload))
    def test_04_per_depth_frontier_not_global_pending_queue(self):
        result=self.parity(max_frontier=3)
        self.assertEqual(result['status'],'OK_WITHIN_BOUNDED_SCOPE')
        self.assertEqual(result['max_frontier_seen'],3)
        self.assertEqual(result['discovered_states'],6)
        self.assertEqual(len(result['paths']),5)
    def test_05_frontier_budget_n_minus_one_n_n_plus_one(self):
        for budget in (2,3,4):
            with self.subTest(max_frontier=budget):
                result=self.parity(max_frontier=budget)
                self.assertEqual(result['status'],'TRUNCATED' if budget==2 else 'OK_WITHIN_BOUNDED_SCOPE')
                if budget==2:self.assertEqual(result['paths'],[])
    def test_06_discovered_budget_includes_root_and_sentinel(self):
        for budget in (1,5,6,7):
            with self.subTest(max_expansions=budget):
                result=self.parity(max_expansions=budget)
                self.assertEqual(result['status'],'TRUNCATED' if budget<6 else 'OK_WITHIN_BOUNDED_SCOPE')
                if budget<6:
                    self.assertEqual(result['paths'],[])
                    self.assertEqual(result['discovered_states'],budget+1)
    def test_07_row_budget_sentinel_never_published(self):
        for budget in (4,5,6):
            with self.subTest(max_rows=budget):
                result=self.parity(max_rows=budget)
                self.assertEqual(result['status'],'TRUNCATED' if budget==4 else 'OK_WITHIN_BOUNDED_SCOPE')
                if budget==4:self.assertEqual(result['paths'],[])
    def test_08_depth_boundaries_cycle_and_not_found(self):
        for depth,count in ((1,2),(2,5),(3,5)):
            with self.subTest(max_depth=depth):
                result=self.parity(max_depth=depth)
                self.assertEqual(len(result['paths']),count)
                for path in result['paths']:
                    self.assertEqual(len(set(path['node_ids'])),len(path['node_ids']))
        self.assertEqual(self.parity(start_node_code='ISOLATED')['status'],'NOT_FOUND')
        self.assertEqual(self.parity(start_node_code='ABSENT')['status'],'NOT_FOUND')
    def test_09_insertion_order_does_not_change_path_order(self):
        left=self.parity()
        right=self.parity(graph_release_ref='PATHS_REVERSED')
        self.assertEqual([(p['node_ids'],p['edge_ids']) for p in left['paths']],[(p['node_ids'],p['edge_ids']) for p in right['paths']])
        self.assertEqual(left['paths'][0]['node_ids'][-1],str(UUID(int=2)))
    def test_10_upstream_query_hash_and_paths(self):
        self.parity(start_node_code='N4',direction='UPSTREAM')
    def test_11_invalid_codec_contracts_rejected_in_both_languages(self):
        for changes in ({'allowed_relations':['CONVERTS_TO','CONVERTS_TO']},{'allowed_relations':[]},{'max_rows':-1}):
            payload=dict(QUERY,**changes)
            with self.subTest(changes=changes):
                with self.assertRaises(ValueError): request_bytes(payload)
                with self.assertRaises(psycopg.Error):
                    with self.port(): self.c.execute('SELECT fm_v14.m16_candidate_request_bytes(%s)',(Jsonb(payload),))
    def test_12_result_has_no_clinical_completeness_or_persistent_authority(self):
        result=self.parity()
        self.assertIs(result['clinical_completeness_claim'],False)
        self.assertNotIn('receipt_ref',result)
        self.assertNotIn('path_query_result_ref',result)
        changed=dict(result,executed_at='different-time')
        self.assertEqual(result_bytes(result),result_bytes(changed))
        self.assertNotEqual(result_bytes(result),result_bytes(dict(result,sql_contract_sha256='f'*64)))
    def test_13_dto_rejects_hash_tampering_and_clinical_or_receipt_fields(self):
        result=self.parity()
        result['executed_at']='2026-11-07T00:00:00Z'
        M16PathQueryResultCandidate.model_validate_json(json.dumps(result))
        for changes in ({'max_rows':21},{'request_sha256':'0'*64},{'result_sha256':'0'*64},
                        {'confidence_band':'HIGH'},{'receipt_ref':'not-a-second-receipt'},
                        {'clinical_completeness_claim':True}):
            with self.subTest(changes=changes),self.assertRaises(ValidationError):
                M16PathQueryResultCandidate.model_validate_json(json.dumps(dict(result,**changes)))
        changed=copy.deepcopy(result)
        changed['paths'][0]['path_sha256']='0'*64
        with self.assertRaises(ValidationError):M16PathQueryResultCandidate.model_validate_json(json.dumps(changed))
    def test_14_dto_never_publishes_truncated_partial_paths(self):
        result=self.parity()
        result.update(status='TRUNCATED',truncation_reason='MAX_ROWS',executed_at='2026-11-07T00:00:00Z')
        with self.assertRaises(ValidationError):M16PathQueryResultCandidate.model_validate_json(json.dumps(result))
    def test_15_port_binds_query_and_build_artifact(self):
        payload={k:v for k,v in QUERY.items() if k not in ('tenant_id','graph_release_ref')}
        payload['release_ref']=QUERY['graph_release_ref']
        request=M16PathQuery.model_validate_json(json.dumps(payload))
        port=SyntheticM16GraphPort(self.c,sql_contract_sha256=SQL_SHA)
        result=port.query(request,verified_context=base.CONTEXT)
        self.assertEqual(result.status,'OK_WITHIN_BOUNDED_SCOPE')
        self.assertFalse(base.queryable(self.c))
        with self.assertRaises(ValueError):
            SyntheticM16GraphPort(self.c,sql_contract_sha256='0'*64).query(request,verified_context=base.CONTEXT)
    def test_16_real_bfs_timeout_maps_to_empty_result_and_clean_pool(self):
        payload={k:v for k,v in QUERY.items() if k not in ('tenant_id','graph_release_ref')}
        payload.update(release_ref=QUERY['graph_release_ref'],statement_timeout_ms=30)
        request=M16PathQuery.model_validate_json(json.dumps(payload))
        port=SyntheticM16GraphPort(self.c,sql_contract_sha256=SQL_SHA)
        base.ADMIN.execute("CREATE POLICY synthetic_cr19_delay ON fm_v14.m16_kg_nodes AS RESTRICTIVE FOR SELECT TO fm_v14_m04 USING((SELECT true FROM pg_sleep(0.1)))")
        try:
            result=port.query(request,verified_context=base.CONTEXT)
            self.assertEqual(result.status,'TIMEOUT')
            self.assertEqual(result.paths,[])
            self.assertFalse(base.queryable(self.c))
        finally:
            base.ADMIN.execute('DROP POLICY synthetic_cr19_delay ON fm_v14.m16_kg_nodes')
        self.assertEqual(port.query(request,verified_context=base.CONTEXT).status,'OK_WITHIN_BOUNDED_SCOPE')
    def test_17_numeric_byte_boundaries(self):
        with self.port():
            for changes in (dict(max_depth=1,max_rows=1,max_frontier=1,max_expansions=1,statement_timeout_ms=1),
                            dict(max_depth=6,max_rows=200,max_frontier=1000,max_expansions=5000,statement_timeout_ms=1500)):
                payload=dict(QUERY,**changes)
                self.bytes_equal('request',payload,request_bytes(payload))
            self.assertEqual(bytes(self.c.execute('SELECT int4send(2147483647)').fetchone()[0]),integer(2147483647))
        with self.assertRaises(ValueError):integer(2147483648)
        with self.assertRaises(psycopg.errors.NumericValueOutOfRange):
            with self.port():self.c.execute('SELECT int4send(%s::integer)',(2147483648,))
    def test_18_action_constraints_rejected_without_m08_receipt_port(self):
        payload={k:v for k,v in QUERY.items() if k not in ('tenant_id','graph_release_ref')}
        payload.update(release_ref='PATHS',include_action_constraints=True)
        request=M16PathQuery.model_validate_json(json.dumps(payload))
        with self.assertRaisesRegex(ValueError,'M08_RECEIPT'):
            SyntheticM16GraphPort(self.c,sql_contract_sha256=SQL_SHA).query(request,verified_context=base.CONTEXT)


if __name__=='__main__':
    prepare()
    suite=unittest.defaultTestLoader.loadTestsFromTestCase(CR19Tests)
    result=unittest.TextTestRunner(verbosity=2).run(suite)
    report={'scope':'CR19_SYNTHETIC_ALGORITHM_AND_BYTE_ENCODING_PROPOSAL','passed':result.wasSuccessful(),
            'tests':result.testsRun,'golden_vectors':VECTORS,'sql_contract_sha256':SQL_SHA,
            'authoritative_source_modified':False,'formal_cr_approved':False,'production_authorized':False,
            'path_result_storage_authorized':False,'private_oracle_used':False}
    Path(os.environ.get('M16_CR19_EVIDENCE','m16-cr19-candidate-evidence.json')).write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n','utf-8')
    base.ADMIN.close()
    raise SystemExit(not result.wasSuccessful())
