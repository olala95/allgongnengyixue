"""Validate imported public P1 design continuity without loading Judge inputs."""
from pathlib import Path
import json

ROOT=Path(__file__).resolve().parents[1]
PACKAGE=ROOT/'04_方案编写工作区/20261104_P1开发准入规格与Codex任务包'


def load(prefix):
    paths=list(PACKAGE.glob(prefix+'_*.json'))
    assert len(paths)==1,(prefix,len(paths))
    return json.loads(paths[0].read_text(encoding='utf-8'))


def main():
    original=load('13')['actions']
    current=load('20')['actions']
    source={row['source_action']['id']:row['source_action'] for row in original}
    mapped={row['action_id']:row for row in current}
    assert len(source)==len(mapped)==47 and source.keys()==mapped.keys()
    for key,row in mapped.items():
        assert row['source_detail']==source[key]['source_detail'],key
        assert row['candidate_input_fields']==source[key]['candidate_input_fields'],key
        assert row['owner_port_status']!='APPROVED',key
        assert row['execution_status']=='NOT_RUN',key
    routes=load('22')['routes']
    assert len(routes)==20
    pairs={(row['scenario_id'],row['variant_id']) for row in routes}
    assert len(pairs)==20 and len({row['scenario_id'] for row in routes})==10
    for row in routes:
        assert row['owner_review_required'] is True
        assert row['route_status']=='CANDIDATE_STATIC_ROUTE_NOT_APPROVED'
        assert row['execution_status']=='NOT_RUN'
        assert row['scope_grant_refs']==row['owner_approval_refs']==[]
    coverage=load('25')
    assert len(coverage['scenarios'])==24
    assert len({row['scenario_id'] for row in coverage['scenarios']})==24
    assert len(coverage['existing_assertion_crosswalk'])==23
    assert len(coverage['supplemental_assertions'])==17 and len(coverage['gap_assertions'])==2
    matrix=load('29')
    assert len(matrix['work_packages'])==6 and len(matrix['review_remediation_checks'])==27
    for key in ('product_code_writing_authorized','real_user_testing_allowed','patient_data_allowed','production_database_access_allowed','production_ddl_allowed'):
        assert matrix[key] is False,key
    assert not list(PACKAGE.glob('17_*.json'))
    assert not list(PACKAGE.glob('31_*.json')) and not list(PACKAGE.glob('32_*.json'))
    print(json.dumps({'status':'PASS_PUBLIC_P1_SPEC_CONTINUITY_ONLY','actions_preserved':47,
                      'static_routes':20,'scenarios':24,'official_registration_verified':False,
                      'private_oracle_loaded':False,'production_authorized':False}))


if __name__=='__main__':
    main()
