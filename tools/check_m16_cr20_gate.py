"""Check the exact Owner-approved development patch and graph-only boundary."""
from pathlib import Path
import hashlib,json,re

ROOT=Path(__file__).resolve().parents[1]

def blob(raw):return hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()

def check():
    decision=json.loads((ROOT/'03_模块方案/M16_循证知识库与功能医学通路/m16_cr20_decision.json').read_text('utf-8'))
    assert decision['id']=='M16-CR20-20261107-DEV'
    assert decision['status']=='OWNER_APPROVED_APPLIED_DEVELOPMENT_SYNTHETIC_ONLY'
    assert decision['approval_text']=='批准 CR20，仅开发/合成环境'
    for flag in ('production_authorized','high_enabled','new_storage_tables','path_result_archive_authorized','clinical_signoff','independent_judge_accepted','issue11_history_gate_waived'):
        assert decision[flag] is False,flag
    assert {r['path'] for r in decision['changes']}=={'00_权威合同_SingleSource/core_contracts.sql','00_权威合同_SingleSource/m16_recursive_path_contract.sql'}
    for row in decision['changes']:
        raw=(ROOT/row['path']).read_bytes()
        assert blob(raw)==row['after_blob'],'Approved SQL revision changed without a reviewed decision'
        assert hashlib.sha256(raw).hexdigest()==row['after_sha256']
    ext=decision['unchanged_embedding_source']
    assert blob((ROOT/ext['path']).read_bytes())==ext['blob'],'Embedding source changed'
    core=(ROOT/'00_权威合同_SingleSource/core_contracts.sql').read_text('utf-8')
    bfs=(ROOT/'00_权威合同_SingleSource/m16_recursive_path_contract.sql').read_text('utf-8')
    active=re.search(r'FUNCTION fm_v14\.m16_release_active\([\s\S]*?AS \$\$([\s\S]*?)\$\$;',core).group(1)
    for required in ("environment_scope='PRODUCTION'","approval_status='APPROVED'",'k.enabled','m16_release_seals','m16_release_revocations','valid_from','valid_until'):
        assert required in active,required
    assert 'SYNTHETIC' not in active and 'synthetic_path_query' not in active
    queryable=re.search(r'FUNCTION fm_v14\.m16_release_queryable\([\s\S]*?\$\$;',core).group(0)
    for required in ('STABLE SECURITY INVOKER SET search_path=pg_catalog,fm_v14','ctx_tenant()','ctx_actor()',"'fm_v14_m04','member'","'fm_v14_m16','member'",'synthetic_transaction','pg_current_xact_id_if_assigned()',"'SYNTHETIC_DEV_SANDBOX_ONLY'","'SYNTHETIC_TEST_FIXTURE'",'NOT k.enabled','m16_release_seals','m16_release_revocations','valid_from','valid_until'):
        assert required in queryable,required
    assert 'REVOKE ALL ON FUNCTION fm_v14.m16_release_queryable(uuid,text) FROM PUBLIC;' in core
    assert 'GRANT EXECUTE ON FUNCTION fm_v14.m16_release_queryable(uuid,text) TO fm_v14_m04,fm_v14_m16;' in core
    policies=re.findall(r'CREATE POLICY ([^;]+);',core)
    q=[p for p in policies if 'm16_release_queryable' in p]
    assert len(q)==2
    for name,table in [('m16_nodes_published','m16_kg_nodes'),('m16_edges_published','m16_kg_edges')]:
        assert any(p==f'{name} ON fm_v14.{table} AS RESTRICTIVE FOR SELECT TO fm_v14_m04,fm_v14_m16 USING(fm_v14.m16_release_queryable(tenant_id,release_ref))' for p in q)
    assert core.count('m16_release_queryable(')==5,'Queryable leaked beyond definition, ACL and two graph policies'
    assert bfs.count('fm_v14.m16_release_queryable(p_tenant_id,p_release_ref)')==1
    assert 'fm_v14.m16_release_active(p_tenant_id,p_release_ref)' not in bfs
    assert 'm16_chunks_published ON fm_v14.m16_kb_canonical_chunks AS RESTRICTIVE FOR SELECT TO fm_v14_m04,fm_v14_m16 USING(fm_v14.m16_release_active(tenant_id,release_ref))' in core
    assert not re.search(r'm16_release_queryable', (ROOT/ext['path']).read_text('utf-8'))
    print('M16_APPROVED_DEV_CR20_PRODUCTION_ACTIVE_GRAPH_ONLY_QUERYABLE_PASS')

if __name__=='__main__':check()
