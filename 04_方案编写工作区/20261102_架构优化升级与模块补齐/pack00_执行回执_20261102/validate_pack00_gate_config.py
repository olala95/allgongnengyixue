"""Validate registered DESIGN config only; no live RLS or activation implementation."""
from pathlib import Path
import copy,json,unittest,sys
B=Path(__file__).resolve().parent.parent;S=B.parents[1]/'00_权威合同_SingleSource'
sys.path.insert(0,str(S))
import core_schemas as core
from m07_m09_m11_m17_reference import PLAN_EDGES,REVIEW_EDGES
G=json.loads((S/'synthetic_dev_gate_approvals.json').read_text(encoding='utf-8'))
M=json.loads((S/'f01_v14_state_mapping.json').read_text(encoding='utf-8'))

def validate(g,m):
    assert g['environment_scope']==m['environment_scope']=='SYNTHETIC_DEV_SANDBOX_ONLY'
    assert g['production_usable'] is False and m['production_usable'] is False
    assert not g['human_signatures'] and g['independent_acceptance_status']=='NOT_APPROVED'
    judge=g['gates']['G-EVAL-02'];role=judge['role']
    assert all(role[k] is False for k in ('login','superuser','bypassrls','createdb','createrole','inherit','owns_tables'))
    assert judge['applicable_database_pattern']=='^eval_[a-z0-9_]+$'
    assert judge['rls_policy']['enable_and_force_rls'] is True and judge['rls_policy']['default']=='DENY'
    assert judge['rls_policy']['untrusted_custom_guc_is_authorization'] is False
    assert not judge['result_storage']['judge_role_writes_results']
    adapter=g['gates']['G-EVAL-03']
    assert adapter['environment_switch']['default'] is False and adapter['registered_synthetic_subject_required'] is True
    assert adapter['output']['state']=='ACTIVE_SYNTHETIC_ONLY'
    assert adapter['output']['production_usable'] is False and adapter['output']['writes_production_m11_plan_state'] is False
    invariant=adapter['production_guard_invariant']
    assert invariant['production_usable_true_still_required'] is True and invariant['modify_disable_drop_or_bypass_production_trigger'] is False
    mappings={x['mapping_id']:x for x in m['mappings']}
    assert set(mappings)=={'F01-MAP-0'+str(i) for i in range(1,7)}
    assert mappings['F01-MAP-01']['target']['authoritative_table_created'] is False
    assert mappings['F01-MAP-04']['target']['t0_delivery_creates_formal_active_plan'] is False
    assert mappings['F01-MAP-04']['target']['payment_grants_health_data_access'] is False
    assert mappings['F01-MAP-05']['target']['safety_hold_auto_restore_active'] is False
    assert mappings['F01-MAP-06']['target']['eligible_for_formal_rag'] is False
    for r in mappings['F01-MAP-02']['contextual_runtime_rules']:assert r['m04_runtime_state'] in core.PEV_EDGES
    for r in mappings['F01-MAP-03']['object_rules']:
        edges={'M04_TASK':core.PEV_EDGES,'M11_PLAN':PLAN_EDGES,'M17_REVIEW_WORK_ITEM':REVIEW_EDGES}[r['object']]
        assert r['target'] in edges
    return True

class GateRegistrationTests(unittest.TestCase):
    def test_registered_contract(self):self.assertTrue(validate(G,M))
    def test_no_production_upgrade(self):
        g=copy.deepcopy(G);g['production_usable']=True
        with self.assertRaises(AssertionError):validate(g,M)
    def test_no_judge_rls_bypass(self):
        g=copy.deepcopy(G);g['gates']['G-EVAL-02']['role']['bypassrls']=True
        with self.assertRaises(AssertionError):validate(g,M)
    def test_no_unbounded_database_scope(self):
        g=copy.deepcopy(G);g['gates']['G-EVAL-02']['applicable_database_pattern']='.*'
        with self.assertRaises(AssertionError):validate(g,M)
    def test_no_production_guard_weakening(self):
        g=copy.deepcopy(G);g['gates']['G-EVAL-03']['production_guard_invariant']['production_usable_true_still_required']=False
        with self.assertRaises(AssertionError):validate(g,M)
    def test_no_legacy_payment_authorization(self):
        m=copy.deepcopy(M);m['mappings'][3]['target']['payment_grants_health_data_access']=True
        with self.assertRaises(AssertionError):validate(G,m)
    def test_no_legacy_snapshot_authority(self):
        m=copy.deepcopy(M);m['mappings'][0]['target']['authoritative_table_created']=True
        with self.assertRaises(AssertionError):validate(G,m)
    def test_no_invented_runtime_enum(self):
        m=copy.deepcopy(M);m['mappings'][1]['contextual_runtime_rules'][0]['m04_runtime_state']='INTAKE'
        with self.assertRaises(AssertionError):validate(G,m)
    def test_no_synthetic_active_into_production(self):
        g=copy.deepcopy(G);g['gates']['G-EVAL-03']['output']['writes_production_m11_plan_state']=True
        with self.assertRaises(AssertionError):validate(g,M)

if __name__=='__main__':unittest.main(verbosity=2)
