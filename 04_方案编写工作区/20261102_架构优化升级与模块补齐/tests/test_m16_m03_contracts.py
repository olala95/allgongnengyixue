"""Synthetic boundary checks; no PG, embedding provider or clinical approval."""
from pathlib import Path
from datetime import datetime,timedelta,timezone
from decimal import Decimal,localcontext
from uuid import UUID
import copy,json,sys,unittest
B=Path(__file__).resolve().parents[1];SS=B.parents[1]/'00_权威合同_SingleSource';sys.path.insert(0,str(SS))
import core_schemas as c
import m16_m03_reference as ref
T=UUID('10000000-0000-4000-8000-000000000001');S=UUID('20000000-0000-4000-8000-000000000002')
NOW=datetime(2026,11,2,tzinfo=timezone.utc)
PACK=json.loads((SS/'m16_synthetic_pathway_seed.json').read_text(encoding='utf-8'))
def query(**kw):
    v=dict(release_ref=PACK['release_ref'],start_node_code='HOMOCYSTEINE',pathway_code='ONE_CARBON',direction='DOWNSTREAM',
      allowed_relations=('SUBSTRATE_OF','PRODUCES','CONVERTS_TO'),max_depth=6,max_rows=200);v.update(kw);return c.M16PathQuery(**v)
def paths(q=None,**kw):return ref.graph_paths(PACK,q or query(),synthetic_switch=True,runtime_scope='SYNTHETIC_DEV_SANDBOX_ONLY',**kw)
def point(index=1,**kw):
    v=dict(fact_id=UUID(int=index),fact_version_ref=UUID(int=100+index),version_no=1,metric_code='WEIGHT',value=Decimal('60'),unit='kg',
      effective_time=NOW-timedelta(days=3-index),time_precision='SECOND',recorded_time=NOW-timedelta(hours=2),
      sample_context='SYNTHETIC-COMPARABLE',decision_eligible=True,historical_display_allowed=True,current_lifecycle_state='ACCEPTED')
    v.update(kw);return c.M03TrendPoint(**v)
def trend_request(**kw):
    v=dict(subject_ref=c.SubjectRef(value='SYNTHETIC-SUBJECT'),purpose='SYNTHETIC',metric_code='WEIGHT',
      effective_from=NOW-timedelta(days=10),effective_until=NOW,known_at=NOW,as_of=NOW,mode='HISTORICAL_DISPLAY',m02_read_receipt_ref='SYNTHETIC-M02')
    v.update(kw);return c.M03TrendRequest(**v)
class GraphBoundaries(unittest.TestCase):
    def test_six_pathways_and_all_node_schema(self):
        self.assertEqual(len(PACK['pathways']),6)
        for n in PACK['nodes']:
            c.M16KGNode.model_validate_json(json.dumps(dict(tenant_id=str(T),release_ref=PACK['release_ref'],**n)))
    def test_all_edges_resolve_same_graph_and_types(self):
        nodes={n['canonical_code']:n for n in PACK['nodes']};sources={s['source_ref'] for s in PACK['sources']}
        for e in PACK['edges']:
            self.assertIn(e['from_code'],nodes);self.assertIn(e['to_code'],nodes);self.assertIn(e['evidence_source_ref'],sources)
            self.assertIn(e['pathway_code'],nodes[e['from_code']]['pathway_codes']);self.assertIn(e['pathway_code'],nodes[e['to_code']]['pathway_codes'])
            data={k:v for k,v in e.items() if k not in ('from_code','to_code','enzyme_code')}
            data.update(tenant_id=str(T),release_ref=PACK['release_ref'],from_node_id=nodes[e['from_code']]['node_id'],to_node_id=nodes[e['to_code']]['node_id'],
               enzyme_node_id=nodes[e['enzyme_code']]['node_id'] if e['enzyme_code'] else None)
            c.M16KGEdge.model_validate_json(json.dumps(data))
    def test_graph_has_no_subject_or_diagnosis_values(self):
        for row in PACK['nodes']+PACK['edges']:
            self.assertFalse(set(row)&{'subject_ref','subject_person_id','patient_id','fact_version_ref','dose','diagnosis','confidence'})
        self.assertTrue(all(e['clinical_causality_claim'] is False for e in PACK['edges']))
    def test_synthetic_disabled_in_production(self):
        self.assertEqual(ref.graph_paths(PACK,query(),synthetic_switch=True)['status'],'WAIT_RELEASE')
        self.assertFalse(PACK['enabled'])
    def test_tampered_pack_waits(self):
        pack=copy.deepcopy(PACK);pack['edges'][0]['relation_type']='TAMPERED'
        self.assertEqual(ref.graph_paths(pack,query(),synthetic_switch=True,runtime_scope='SYNTHETIC_DEV_SANDBOX_ONLY')['status'],'WAIT_RELEASE')
    def test_cycle_cut_and_max_depth(self):
        out=paths()
        self.assertTrue(out['paths'])
        for p in out['paths']:
            self.assertLessEqual(p['depth'],6);self.assertEqual(len(p['node_codes']),len(set(p['node_codes'])))
    def test_upstream_is_not_reverse_causality(self):
        out=paths(query(start_node_code='METHIONINE',direction='UPSTREAM'))
        self.assertTrue(out['paths']);self.assertTrue(any('MTR_REACTION' in p['node_codes'] for p in out['paths']))
    def test_truncation_is_explicit(self):
        for out in (
            paths(query(max_rows=1)),
            paths(query(max_expansions=1)),
            paths(query(max_frontier=1))
        ):
            self.assertEqual(out['status'],'TRUNCATED')
            self.assertFalse(out['complete'])
            self.assertTrue(out['truncation_reason'])
    def test_query_budget_rejects_escalation(self):
        for kw in [dict(max_depth=7),dict(max_rows=201),dict(max_expansions=5001),dict(max_frontier=1001),dict(statement_timeout_ms=1501)]:
            with self.subTest(kw=kw),self.assertRaises(ValueError):query(**kw)
    def test_missing_node_not_clinical_clear(self):self.assertEqual(paths(query(start_node_code='NO_SUCH_NODE'))['status'],'NOT_FOUND')
    def test_detox_dependency_is_action_not_biological_order(self):
        es=[e for e in PACK['edges'] if e['relation_type']=='REQUIRES_BEFORE']
        self.assertEqual(len(es),2);self.assertTrue(all(e['edge_semantics']=='ACTION_PREREQUISITE' and e['m08_rule_binding_ref'] for e in es))
    def test_kynurenine_and_gi_safety_bindings_are_pending(self):
        es=[e for e in PACK['edges'] if e['relation_type']=='RESTRICTS_UNREVIEWED_ACTION']
        self.assertEqual(len(es),4)
        self.assertTrue(all(b['resolution_status']=='WAIT_RULE_NOT_IN_CURRENT_M08_RELEASE' for b in PACK['m08_safety_bindings']))
    def test_constraints_cannot_be_generic_biochemistry(self):
        q=query(start_node_code='METRIC_KYN_TRP_RATIO',pathway_code='TRYPTOPHAN',allowed_relations=('RESTRICTS_UNREVIEWED_ACTION',))
        self.assertFalse(paths(q)['paths'])
        blocked=paths(q.model_copy(update={'include_action_constraints':True}))
        self.assertEqual(blocked['status'],'REJECTED')
        self.assertEqual(blocked['truncation_reason'],'M08_RECEIPT_BOUND_PORT_REQUIRED')

    def test_unknown_relation_is_rejected(self):
        out=paths(query(allowed_relations=('UNKNOWN_RELATION',)))
        self.assertEqual(out['status'],'REJECTED')
        self.assertEqual(out['truncation_reason'],'RELATION_NOT_IN_RELEASE')

    def test_timeout_has_no_usable_partial_paths(self):
        out=paths(timeout_occurred=True)
        self.assertEqual(out['status'],'TIMEOUT')
        self.assertFalse(out['complete'])
        self.assertEqual(out['paths'],())

    def test_query_and_result_hash_are_stable_and_tenant_bound(self):
        a=paths(tenant_ref='SYNTHETIC-TENANT-A')
        b=paths(tenant_ref='SYNTHETIC-TENANT-A')
        other=paths(tenant_ref='SYNTHETIC-TENANT-B')
        self.assertEqual(a['query_sha256'],b['query_sha256'])
        self.assertEqual(a['result_sha256'],b['result_sha256'])
        self.assertNotEqual(a['query_sha256'],other['query_sha256'])
        self.assertNotEqual(a['result_sha256'],other['result_sha256'])
        self.assertEqual([p['path_sha256'] for p in a['paths']],
                         [p['path_sha256'] for p in other['paths']])

    def test_path_order_is_deterministic(self):
        out=paths()
        keys=[
            (p['depth'], ('\x1f'.join(p['node_codes'])+'\x1e'+'\x1f'.join(p['edge_ids'])).encode('utf-8'))
            for p in out['paths']
        ]
        self.assertEqual(keys,sorted(keys))
        self.assertTrue(all(len(p['path_sha256'])==64 for p in out['paths']))
    def test_rrf_ties_dedup_and_not_probability(self):
        self.assertEqual(ref.reciprocal_rank_fusion(['a','b'],['b','a']),('a','b'))
        self.assertEqual(len(ref.reciprocal_rank_fusion(['a','a'],['a'])),1)
    def test_sql_boundaries_static_only(self):
        sql=(SS/'core_contracts.sql').read_text(encoding='utf-8')
        for name in ['m16_kg_nodes','m16_kg_edges','m16_kb_canonical_chunks','m16_kb_staging_quarantine']:
            self.assertIn('CREATE TABLE fm_v14.'+name,sql)
        self.assertIn('REVOKE INSERT,UPDATE,DELETE ON fm_v14.kg_nodes',sql)
        self.assertNotIn('CREATE TABLE fm_v14.m03_person',sql)
        bfs=(SS/'m16_recursive_path_contract.sql').read_text(encoding='utf-8')
        for token in [
            'CREATE OR REPLACE FUNCTION fm_v14.m16_bounded_bfs',
            'WHILE v_head <= cardinality(v_queue)',
            'MAX_FRONTIER','MAX_EXPANSIONS',
            'ORDER BY n.canonical_code COLLATE "C",e.edge_id',
            'M16_CONSTRAINT_QUERY_REQUIRES_M08_RECEIPT_BOUND_PORT',
            'statement_timeout'
        ]:
            self.assertIn(token,bfs)
        self.assertNotIn('WITH RECURSIVE',bfs)
        ext=(SS/'m16_retrieval_extensions.sql').read_text(encoding='utf-8')
        self.assertIn('USING hnsw',ext);self.assertIn('USING paradedb',ext)
        self.assertNotIn('staging_quarantine USING',ext)

class QuarantineAndEvidence(unittest.TestCase):
    def test_high_or_unknown_risk_never_external(self):
        for risk in ['HIGH','UNKNOWN','UNREGISTERED']:
            self.assertEqual(ref.out_of_kb_next_action(risk_class=risk,internal_hit=False,version_covered=False,extensions_ready=True,export_scrubbed=True),'HOLD_FOR_M17')
    def test_missing_extension_is_not_outside_search_fallback(self):
        self.assertEqual(ref.out_of_kb_next_action(risk_class='LOW',internal_hit=False,version_covered=False,extensions_ready=False,export_scrubbed=True),'WAIT_EXTENSION')
    def test_medium_low_miss_scrubbed_and_versioned(self):
        self.assertEqual(ref.out_of_kb_next_action(risk_class='LOW',internal_hit=True,version_covered=True,extensions_ready=True,export_scrubbed=False),'COMPLETED_INTERNAL')
        self.assertEqual(ref.out_of_kb_next_action(risk_class='MEDIUM',internal_hit=True,version_covered=False,extensions_ready=True,export_scrubbed=True),'EXTERNAL_SOURCE_AUTHORIZED')
        self.assertEqual(ref.out_of_kb_next_action(risk_class='MEDIUM',internal_hit=False,version_covered=False,extensions_ready=True,export_scrubbed=False),'HOLD_FOR_M17')
    def test_exact_whitelist_and_no_ssrf_host_tricks(self):
        self.assertTrue(ref.external_source_allowed('https://ods.od.nih.gov/factsheets/Folate-HealthProfessional/','NIH_ODS'))
        for url in ['http://ods.od.nih.gov/factsheets/x','https://ods.od.nih.gov.evil.test/factsheets/x','https://ods.od.nih.gov@evil.test/factsheets/x',
          'https://127.0.0.1/factsheets/x','https://ods.od.nih.gov:8443/factsheets/x','https://ods.od.nih.gov/factsheets/../admin']:
            self.assertFalse(ref.external_source_allowed(url,'NIH_ODS'))
        self.assertFalse(ref.external_source_allowed('https://www.ncbi.nlm.nih.gov/books/NBK11111/','LIVERTOX'))
        self.assertTrue(ref.external_source_allowed('https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi?db=pubmed&term=folate','PUBMED_ENTREZ'))
        self.assertFalse(ref.external_source_allowed('https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi?db=gene','PUBMED_ENTREZ'))
    def test_cannot_jump_from_quarantine_to_rag(self):
        with self.assertRaises(ValueError):ref.assert_kb_transition('PENDING_EXPERT_CURATION','PUBLISHED_NEW_RELEASE')
        with self.assertRaises(ValueError):ref.assert_kb_transition('PROVENANCE_VALIDATED','EXPERT_APPROVED')
        with self.assertRaises(ValueError):ref.assert_kb_transition('EXPERT_APPROVED','PUBLISHED_NEW_RELEASE')
        ref.assert_kb_transition('PROVENANCE_VALIDATED','EXPERT_APPROVED',verified_expert_decision=True)
        ref.assert_kb_transition('EXPERT_APPROVED','PUBLISHED_NEW_RELEASE',verified_publication=True)
    def test_quarantine_cannot_be_marked_eligible(self):
        kw=dict(quarantine_id=T,source_url='https://ods.od.nih.gov/factsheets/',content_sha256='a'*64,retrieval_policy_ref='p',scrubber_receipt_ref='s',fetched_at=NOW)
        with self.assertRaises(ValueError):c.M16QuarantineEntry(**kw,eligible_for_rag=True)
    def test_mechanistic_chunk_cannot_claim_guideline_tier(self):
        kw=dict(tenant_id=T,release_ref='SYNTHETIC',chunk_id=S,source_ref='s',source_version='v',content='Synthetic mechanism',
          content_sha256='a'*64,study_design='BIOCHEMICAL_MECHANISM',evidence_tier='EVIDENCE_TIER_C',grade_level='NOT_ASSESSED',
          population_scope_codes=('SYNTHETIC',),claim_scope_code='MECHANISM',jurisdiction='SYNTHETIC',language='zh-CN',
          curation_decision_ref='SYNTHETIC-CURATION',excerpt_locator='paragraph-1',non_personal_content=True)
        c.M16CanonicalChunk(**kw)
        with self.assertRaises(ValueError):c.M16CanonicalChunk(**{**kw,'evidence_tier':'EVIDENCE_TIER_A'})
    def test_retrieval_hit_cannot_have_quarantine_origin(self):
        with self.assertRaises(ValueError):c.M16RetrievalHit(chunk_id=T,release_ref='r',source_ref='s',source_version='v',study_design='HUMAN_RCT',grade_level='HIGH',evidence_tier='EVIDENCE_TIER_B',population_match_receipt_ref='p',excerpt_locator='e',source_kind='QUARANTINE')
    def test_m07_zero_units_comparability_and_context(self):
        kw=dict(same_molar_unit=True,same_sampling_context=True,decision_eligible=True)
        self.assertEqual(ref.normalized_ratio('1','0',**kw)[1],'ZERO_DENOMINATOR')
        self.assertEqual(ref.normalized_ratio('1','2',**{**kw,'same_molar_unit':False})[1],'NOT_COMPARABLE')
        self.assertEqual(ref.normalized_ratio(1.1,'2',**kw)[1],'INVALID_VALUE')
        with localcontext() as dc:
            dc.prec=2;self.assertEqual(ref.normalized_ratio('1','8',**kw)[0],'0.125')
    def test_m07_ratio_contract_keeps_exact_provenance(self):
        kw=dict(ratio_receipt_ref='SYNTHETIC',operator_code='KYN_TRP',operator_version='v1',fact_version_refs=(T,S),
          unit_dictionary_release_ref='u1',sampling_comparability_receipt_ref='s',normalized_unit='mol/mol',result='0.125',missing_reason=None)
        c.M07PathwayRatioReceipt(**kw)
        for changes in [dict(scale_factor='0'),dict(fact_version_refs=(T,T)),dict(result=None)]:
            with self.subTest(changes=changes),self.assertRaises(ValueError):c.M07PathwayRatioReceipt(**{**kw,**changes})
    def test_m04_single_mild_cannot_be_high_or_diagnosis(self):
        kw=dict(record_kind='HYPOTHESIS',tenant_id=T,subject_person_id=S,hypothesis_id=T,task_id=S,hypothesis_version=1,hypothesis_code='SYNTHETIC',
          evidence_version_refs=[T],knowledge_release_refs=['synthetic'],rule_release_ref='M08-synthetic',status='PROPOSED',created_at=NOW,
          pathway_code='ONE_CARBON',graph_path_edge_refs=(T,),retrieval_receipt_ref='r',m08_rule_eval_receipt_ref='m',evidence_tier='EVIDENCE_TIER_C',
          grade_level='NOT_ASSESSED',independent_observation_groups=1,abnormality_severity='MILD',confidence_band='LOW',intervention_target='SUPPLEMENT_CANDIDATE',alternative_explanation_refs=('RENAL_CLEARANCE',))
        c.M04PathwayHypothesisProposal(**kw)
        for changes in [dict(confidence_band='HIGH'),dict(is_diagnosis=True),dict(evidence_tier='EVIDENCE_TIER_B',confidence_band='HIGH')]:
            with self.subTest(changes=changes),self.assertRaises(ValueError):c.M04PathwayHypothesisProposal(**{**kw,**changes})

class ProfileAndTrends(unittest.TestCase):
    def field(self,**kw):
        v=dict(field_code='latest_weight',source_owner='M02',source_field_path=c.M03_FIELD_SOURCES['latest_weight'][1],source_ref='SYNTHETIC',
          source_version_ref='FACT-V1',fact_version_refs=(T,),value='60',unit='kg',purpose='SYNTHETIC',freshness='CURRENT')
        v.update(kw);return c.M03ProjectedField(**v)
    def test_wrong_owner_hypothesis_unknown_field_rejected(self):
        for changes in [dict(source_owner='M11'),dict(source_field_path='m04_clinical_hypotheses'),dict(field_code='root_cause'),dict(fact_version_refs=())]:
            with self.subTest(changes=changes),self.assertRaises(ValueError):self.field(**changes)
    def test_unknown_is_not_false_or_zero(self):
        with self.assertRaises(ValueError):self.field(missing_reason='UNKNOWN')
        self.field(value=None,missing_reason='UNKNOWN',fact_version_refs=())
    def test_missing_source_does_not_require_invented_reference(self):
        self.field(value=None,missing_reason='SOURCE_UNAVAILABLE',fact_version_refs=(),source_ref=None,source_version_ref=None)
        with self.assertRaises(ValueError):self.field(source_ref=None)
    def test_profile_not_writable_or_second_authority(self):
        kw=dict(projection_ref='p',tenant_id=T,subject_ref=c.SubjectRef(value='SYNTHETIC'),purpose='SYNTHETIC',authorization_epoch=1,
          guard_receipt_ref='g',as_of=NOW,known_at=NOW,expires_at=NOW+timedelta(minutes=1),source_version_vector=('M02:v1',),fields=(self.field(),))
        c.M03PersonProfileProjection(**kw)
        for changes in [dict(writable=True),dict(fields=(self.field(),self.field())),dict(expires_at=NOW),dict(fields=(self.field(purpose='OTHER'),))]:
            with self.subTest(changes=changes),self.assertRaises(ValueError):c.M03PersonProfileProjection(**{**kw,**changes})
    def test_m01_registry_has_no_birth_date(self):
        self.assertEqual(c.M03_FIELD_SOURCES['date_of_birth'][0],'M02')
        with self.assertRaises(ValueError):self.field(field_code='date_of_birth',source_owner='M01',source_field_path='m01_subjects.date_of_birth')
    def test_fact_only_trend_schema(self):
        with self.assertRaises(ValueError):point(record_kind='HYPOTHESIS')
    def test_trend_response_points_match_exact_source_manifest(self):
        pt=point()
        kw=dict(summary_ref='SYNTHETIC',subject_ref=c.SubjectRef(value='SYNTHETIC'),purpose='SYNTHETIC',m02_read_receipt_ref='SYNTHETIC-M02',
          authorization_epoch=1,known_at=NOW,as_of=NOW,source_fact_version_refs=(pt.fact_version_ref,),points=(pt,),
          status='INSUFFICIENT',direction_code='UNDETERMINED',change_rate_decimal=None)
        c.M03TrendSummary(**kw)
        with self.assertRaises(ValueError):c.M03TrendSummary(**{**kw,'source_fact_version_refs':(S,)})
    def test_descriptive_change_never_causality(self):
        out=ref.trend_summary(trend_request(),(point(1),point(2,value=Decimal('66'))))
        self.assertEqual(out['change_rate'],'0.1');self.assertFalse(out['causal_inference']);self.assertEqual(out['clinical_significance'],'REQUIRES_M08_RULE_EVAL')
    def test_late_report_uses_sampling_not_recording(self):
        out=ref.trend_summary(trend_request(),(point(1,value=Decimal('60'),recorded_time=NOW),point(2,value=Decimal('66'),recorded_time=NOW-timedelta(hours=5))))
        self.assertEqual(out['change_rate'],'0.1')
    def test_known_at_selects_then_revisions_dont_double_count(self):
        old=point(1);new=point(1,version_no=2,fact_version_ref=S,value=Decimal('70'),recorded_time=NOW-timedelta(hours=1))
        early=ref.trend_summary(trend_request(known_at=NOW-timedelta(minutes=90)),(old,new,point(2,value=Decimal('66'))))
        self.assertEqual(early['change_rate'],'0.1')
        late=ref.trend_summary(trend_request(),(old,new,point(2,value=Decimal('77'))))
        self.assertEqual(late['change_rate'],'0.1');self.assertEqual(len(late['fact_version_refs']),2)
    def test_expired_historical_not_decision_ready(self):
        ps=(point(1,decision_eligible=False),point(2,decision_eligible=False))
        self.assertEqual(ref.trend_summary(trend_request(),ps)['status'],'DESCRIPTIVE_ONLY')
        self.assertEqual(ref.trend_summary(trend_request(mode='CURRENT_DECISION'),ps)['status'],'INSUFFICIENT')
    def test_superseded_version_can_be_historical_but_not_current(self):
        ps=(point(1,current_lifecycle_state='SUPERSEDED'),point(2,value=Decimal('66')))
        self.assertEqual(ref.trend_summary(trend_request(),ps)['status'],'DESCRIPTIVE_ONLY')
        self.assertEqual(ref.trend_summary(trend_request(mode='CURRENT_DECISION'),ps)['status'],'INSUFFICIENT')
    def test_future_observation_never_enters_trend(self):
        req=trend_request(effective_until=NOW+timedelta(days=2))
        out=ref.trend_summary(req,(point(1),point(2,effective_time=NOW+timedelta(days=1))))
        self.assertEqual(out['status'],'INSUFFICIENT')
    def test_conflict_withdrawal_or_permission_denies_trend(self):
        for changes in [dict(current_lifecycle_state='WITHDRAWN'),dict(current_lifecycle_state='CONFLICT_PENDING'),dict(historical_display_allowed=False)]:
            self.assertEqual(ref.trend_summary(trend_request(),(point(1,**changes),point(2)))['status'],'INSUFFICIENT')
    def test_date_unknown_zero_and_unit_mismatch(self):
        for changes in [dict(effective_time=None,time_precision='DATE'),dict(effective_time=None,time_precision='UNKNOWN')]:
            self.assertEqual(ref.trend_summary(trend_request(),(point(1,**changes),point(2)))['status'],'INSUFFICIENT')
        self.assertEqual(ref.trend_summary(trend_request(),(point(1,value=Decimal(0)),point(2)))['status'],'NOT_COMPARABLE')
        self.assertEqual(ref.trend_summary(trend_request(),(point(1),point(2,unit='g')))['status'],'NOT_COMPARABLE')
    def test_field_crosswalk_matches_python(self):
        data=json.loads((SS/'m03_projection_field_map.json').read_text(encoding='utf-8'))
        self.assertEqual({f['field_code']:(f['source_owner'],f['source_field_path']) for f in data['fields']},c.M03_FIELD_SOURCES)
    def test_export_single_source(self):self.assertEqual(c.export_json_schema(),json.loads((SS/'core_contracts.schema.json').read_text(encoding='utf-8')))

if __name__=='__main__':unittest.main(verbosity=2)
