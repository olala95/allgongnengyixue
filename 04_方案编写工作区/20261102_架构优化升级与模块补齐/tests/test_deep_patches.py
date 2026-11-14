"""Synthetic regression for seven deep patches; never clinical or DB acceptance."""
from datetime import timedelta
from decimal import Decimal
from pathlib import Path
import sys,unittest,json
sys.path.insert(0,str(Path(__file__).resolve().parents[3]/'00_权威合同_SingleSource'))
import core_schemas as c
import deep_patch_models as m
import deep_patch_reference as r
from test_core_contracts import fact,A,B,NOW


def proof(**kw):
    d=dict(evidence_kind='REPORT_REGION',user_confirmation_receipt_ref='confirmed',confirmed_at=NOW,source_sha256='a'*64,
           ocr_check_receipt_ref='ocr',vlm_check_receipt_ref='vlm',source_region_ref='region')
    return m.Tier2BConfirmation(**(d|kw))


def context(**kw):
    return m.PhysiologicalContext(**(dict(menstrual_phase='FOLLICULAR',fasting_state='FASTING',specimen_code='SERUM',sampling_protocol_ref='synth')|kw))


def observation(n,value,**kw):
    from uuid import UUID
    d=dict(fact_version_ref=UUID(int=n),observed_at=NOW-timedelta(days=10-n),value=value,
           unit='SYNTHETIC_UNIT',assay_method_code='LC-MS/MS',physiological_context=context())
    return m.BaselineObservation(**(d|kw))


def change(**kw):
    d=dict(tenant_id=A,subject_person_id=B,previous=observation(2,'100'),current=observation(5,'150'),
      baseline=(observation(1,'98'),observation(2,'100'),observation(3,'102')),
      baseline_from=NOW-timedelta(days=10),baseline_until=NOW-timedelta(days=5),minimum_baseline_points=3,
      cv_a='0.02',cv_i='0.05',z_score='1.96',rcv_model='SYMMETRIC_GAUSSIAN',
      variation_source_ref='SYNTHETIC_ONLY',policy_release_ref='synth',comparability_receipt_ref='synth')
    return m.LongitudinalChangeRequest(**(d|kw))


def eligibility(**kw):
    d=dict(tenant_id=A,subject_person_id=B,fact_version_refs=(A,),requested_grade='DELIVERY_GRADE_0_FOUNDATIONAL',
      source_tiers=('TIER_2B_USER_CONFIRMED_REPORT',),action_codes=('FOUNDATIONAL_DIET',),current_authorization=True,
      facts_current_conflict_free=True,source_and_confirmation_verified=True,policy_current=True,m08_status='CLEAR',
      m08_receipt_ref='synth',policy_release_ref='synth')
    return m.DeliveryEligibilityRequest(**(d|kw))


def investigation_item(**kw):
    timing=m.SamplingTimingRequirement(requirement_code='WAKE_WINDOW',instruction='合成测试窗口，不是临床采样要求',
       lower='10',upper='20',unit='MINUTES_AFTER_WAKE',protocol_release_ref='SYNTHETIC_ONLY')
    d=dict(panel_code='SYNTHETIC_PANEL',hypothesis_refs=(A,),rationale_code='VERIFY_A',assay_method_code='LC-MS/MS',
      evidence_release_ref='synth',sampling_requirements=(timing,),repeat_after_weeks=8,repeat_anchor='INTERVENTION_STARTED',
      repeat_anchor_ref='intervention',scheduling_state='NEEDS_ANCHOR')
    return m.InvestigationItem(**(d|kw))


def order(**kw):
    d=dict(tenant_id=A,subject_person_id=B,order_ref=A,task_ref=B,hypothesis_refs=(A,B),missing_evidence_codes=(),
      rule_release_ref='synth',m08_receipt_ref='synth',released_items=(investigation_item(),),current_rule_verified=True,m08_clear=True)
    return r.plan_investigations(**(d|kw))


class DeepPatches(unittest.TestCase):
    def test_raw_points_rejected_by_health_facts(self):
        for metric in ('CGM_GLUCOSE_RAW','HEART_RATE_RAW','HRV_RAW'):
            with self.subTest(metric=metric),self.assertRaises(ValueError):fact(metric_code=metric)

    def test_raw_ingestion_cannot_hide_behind_metric_alias(self):
        with self.assertRaises(ValueError):fact(ingestion_method='HIGH_FREQUENCY_RAW')

    def test_aggregate_requires_receipt_and_derived_type(self):
        for kw in ({'metric_code':'CGM_TIR_24H'}, {'observation_granularity':'WINDOW_AGGREGATE'},
                   {'observation_granularity':'WINDOW_AGGREGATE','aggregation_receipt_ref':'r'}):
            with self.subTest(kw=kw),self.assertRaises(ValueError):fact(**kw)
        fact(metric_code='CGM_TIR_24H',observation_granularity='WINDOW_AGGREGATE',fact_type='DERIVED_VALUE',aggregation_receipt_ref='r')

    def test_telemetry_hfg_proposal_does_not_invent_fact_inputs(self):
        a=c.TelemetryAggregateProposal(tenant_id=A,subject_person_id=B,metric_code='CGM_TIR_24H',window_from=NOW,
          window_until=NOW+timedelta(days=1),telemetry_batch_refs=(A,),input_manifest_sha256='a'*64,
          algorithm_release_ref='SYN_ALG',m08_rule_eval_receipt_ref='SYN_M08',calculation_receipt_ref=A,
          result='95',unit='percent',valid_points=288,expected_points=288)
        kw=dict(tenant_id=A,subject_person_id=B,proposal_ref=B,metric_code='CGM_TIR_24H',normalized_value=Decimal('95'),
          normalized_unit='percent',calculation_receipt_ref=A,input_fact_version_refs=(),telemetry_aggregate=a,
          algorithm_release_ref='SYN_ALG',source_tier=c.SourceTier.TIER_3_WEARABLE_DEVICE,submitted_by_actor_ref=c.ActorRef(value='SYN_M07'),
          effective_time_policy_ref='SYN_TIME',purpose='SYNTHETIC_ONLY',idempotency_key='SYN_KEY',expected_version=0)
        self.assertFalse(c.M07DerivedValueProposal(**kw).input_fact_version_refs)
        with self.assertRaises(ValueError):c.M07DerivedValueProposal(**(kw|{'telemetry_aggregate':None}))
        with self.assertRaises(ValueError):c.M07DerivedValueProposal(**(kw|{'source_tier':c.SourceTier.TIER_1_CLINICIAN_VERIFIED}))

    def test_batch_accepts_full_cgm_day(self):
        points=tuple(m.TelemetryPoint(measured_at=NOW+timedelta(minutes=5*i),value='5.5') for i in range(288))
        batch=m.TelemetryBatch(tenant_id=A,subject_person_id=B,batch_ref=A,device_stream_ref='d',metric_code='CGM_GLUCOSE_RAW',unit='mmol/L',source_ref='d',points=points)
        self.assertEqual(len(batch.points),288)

    def test_batch_rejects_duplicate_measurement_times(self):
        p=m.TelemetryPoint(measured_at=NOW,value='1')
        with self.assertRaises(ValueError):m.TelemetryBatch(tenant_id=A,subject_person_id=B,batch_ref=A,device_stream_ref='d',metric_code='HRV_RAW',unit='ms',source_ref='d',points=(p,p))

    def test_cgm_window_duration_weighted_and_gap_coverage(self):
        points=tuple(m.TelemetryPoint(measured_at=NOW+timedelta(minutes=5*i),value='5') for i in range(288))
        kw=dict(tenant_id=A,subject_person_id=B,batch_ref=A,device_stream_ref='d',metric_code='CGM_GLUCOSE_RAW',unit='mmol/L',source_ref='d')
        batch=m.TelemetryBatch(**kw,points=points)
        args=dict(window_from=NOW,window_until=NOW+timedelta(days=1),low='4',high='6',cadence_seconds=300,minimum_coverage='0.9',current_policy_verified=True)
        # Values are synthetic arithmetic inputs, not target ranges for patients.
        x=r.aggregate_cgm_tir((batch,),**args)
        self.assertEqual(Decimal(x['value']),100);self.assertEqual(Decimal(x['coverage_fraction']),1)
        sparse=m.TelemetryBatch(**kw,points=points[:20])
        self.assertEqual(r.aggregate_cgm_tir((sparse,),**args)['status'],'WAIT_INPUT')
        self.assertEqual(r.aggregate_cgm_tir((batch,),**(args|{'current_policy_verified':False}))['status'],'WAIT_RULE')

    def test_cgm_aggregation_never_mixes_subjects(self):
        p=m.TelemetryPoint(measured_at=NOW,value='5')
        kw=dict(tenant_id=A,batch_ref=A,device_stream_ref='d',metric_code='CGM_GLUCOSE_RAW',unit='mmol/L',source_ref='d',points=(p,))
        a=m.TelemetryBatch(**kw,subject_person_id=A);b=m.TelemetryBatch(**kw,subject_person_id=B)
        with self.assertRaises(ValueError):r.aggregate_cgm_tir((a,b),window_from=NOW,window_until=NOW+timedelta(days=1),low='4',high='6',cadence_seconds=300,minimum_coverage='0.9',current_policy_verified=True)

    def test_panel_payload_preserves_genotype(self):
        x=fact(panel_group_ref='same-panel',assay_method_code='LC-MS/MS',lab_ref_low='0',lab_ref_high='2',
               functional_opt_low='0.5',functional_opt_high='1.5',abnormal_flag='NORMAL',structured_payload_json={'genotype':'CT'})
        self.assertEqual(x.structured_payload_json['genotype'],'CT')

    def test_inverted_or_nonfinite_reference_rejected(self):
        for kw in ({'lab_ref_low':'2','lab_ref_high':'1'},{'lab_ref_low':'NaN'},{'functional_opt_high':1.2}):
            with self.subTest(kw=kw),self.assertRaises(ValueError):fact(assay_method_code='ECLIA',**kw)

    def test_interval_requires_assay(self):
        with self.assertRaises(ValueError):fact(lab_ref_low='1')

    def test_ai_cannot_enter_structured_payload(self):
        with self.assertRaises(ValueError):fact(structured_payload_json={'ai_inference':'root-cause'})

    def test_no_critical_flag_fabrication_from_functional_optimum(self):
        self.assertIsNone(fact(assay_method_code='synth',functional_opt_low='2').abnormal_flag)

    def test_rcv_and_sample_baseline_sd(self):
        x=r.longitudinal_change(change(),current_receipts_verified=True)
        self.assertEqual(Decimal(x['baseline_mean']),100);self.assertEqual(Decimal(x['baseline_sd']),2)
        self.assertTrue(x['statistically_significant']);self.assertFalse(x['causal_inference'])

    def test_rcv_small_change_not_significant(self):
        self.assertFalse(r.longitudinal_change(change(current=observation(5,'101')),current_receipts_verified=True)['statistically_significant'])

    def test_rcv_requires_matching_menstrual_phase(self):
        x=r.longitudinal_change(change(current=observation(5,'150',physiological_context=context(menstrual_phase='LUTEAL'))),current_receipts_verified=True)
        self.assertEqual(x['status'],'NOT_COMPARABLE');self.assertIsNone(x['rcv_fraction'])

    def test_rcv_requires_matching_fasting_and_assay(self):
        for cur in (observation(5,'150',assay_method_code='ECLIA'),observation(5,'150',physiological_context=context(fasting_state='NONFASTING'))):
            self.assertEqual(r.longitudinal_change(change(current=cur),current_receipts_verified=True)['status'],'NOT_COMPARABLE')

    def test_rcv_missing_cvi_not_zero(self):
        self.assertEqual(r.longitudinal_change(change(cv_i=None),current_receipts_verified=True)['status'],'WAIT_RULE')

    def test_rcv_lognormal_not_forced_into_symmetric_formula(self):
        self.assertEqual(r.longitudinal_change(change(rcv_model='REQUIRES_LOG_ASYMMETRIC'),current_receipts_verified=True)['status'],'WAIT_RULE')

    def test_rcv_baseline_does_not_include_current(self):
        with self.assertRaises(ValueError):change(baseline=(observation(5,'150'),))

    def test_rcv_insufficient_baseline(self):
        self.assertEqual(r.longitudinal_change(change(baseline=()),current_receipts_verified=True)['status'],'WAIT_INPUT')

    def test_rcv_zero_denominator(self):
        self.assertEqual(r.longitudinal_change(change(previous=observation(2,'0')),current_receipts_verified=True)['status'],'NOT_APPLICABLE')

    def test_tier2b_report_requires_all_three_proofs(self):
        for field in ('ocr_check_receipt_ref','vlm_check_receipt_ref','source_region_ref'):
            with self.subTest(field=field),self.assertRaises(ValueError):proof(**{field:None})

    def test_tier2b_report_fact(self):
        fact(source_tier=c.SourceTier.TIER_2B_USER_CONFIRMED_REPORT,tier2b_confirmation=proof(),source_check_state='USER_CONFIRMED_REPORT_REGION')

    def test_tier2a_is_not_ocr_confirmed(self):
        with self.assertRaises(ValueError):fact(source_tier=c.SourceTier.TIER_2A_LAB_REPORT_VERIFIED,source_check_state='USER_CONFIRMED_REPORT_REGION')

    def test_month_history_no_fabricated_day(self):
        p=proof(evidence_kind='CHRONIC_HISTORY_PERIOD',ocr_check_receipt_ref=None,vlm_check_receipt_ref=None,source_region_ref=None)
        kw=dict(source_tier=c.SourceTier.TIER_2B_USER_CONFIRMED_REPORT,tier2b_confirmation=p,source_check_state='USER_CONFIRMED_HISTORY_PERIOD',
          fact_type='CONDITION_HISTORY',effective_time=None,effective_time_precision='MONTH',effective_period='2020-06')
        self.assertIsNone(fact(**kw).effective_date)
        with self.assertRaises(ValueError):fact(**(kw|{'effective_period':'2020-13'}))
        with self.assertRaises(ValueError):fact(**(kw|{'effective_time':NOW}))

    def test_day1_foundational_allowed_without_tier2a(self):
        self.assertTrue(r.delivery_eligible(eligibility())[0])

    def test_confirmation_freshness_is_grade0_only(self):
        from test_core_contracts import policy
        p=policy(source_tier=c.SourceTier.TIER_2B_USER_CONFIRMED_REPORT,purpose='DELIVERY_GRADE_0_FOUNDATIONAL',time_basis='USER_CONFIRMATION')
        self.assertEqual(c.freshness(p,NOW,NOW),'FRESH')
        with self.assertRaises(ValueError):policy(time_basis='USER_CONFIRMATION')
        with self.assertRaises(ValueError):policy(source_tier=c.SourceTier.TIER_2B_USER_CONFIRMED_REPORT,time_basis='USER_CONFIRMATION')

    def test_missing_telemetry_point_is_not_zero(self):
        self.assertIsNone(m.TelemetryPoint(measured_at=NOW,value=None,quality_flag='MISSING').value)
        with self.assertRaises(ValueError):m.TelemetryPoint(measured_at=NOW,value='0',quality_flag='MISSING')

    def test_sql_confirmation_age_cannot_fabricate_sample_time(self):
        s=(Path(__file__).resolve().parents[3]/'00_权威合同_SingleSource'/'core_contracts.sql').read_text(encoding='utf-8')
        self.assertIn("IF p.time_basis='USER_CONFIRMATION'",s)
        self.assertIn("basis_time:=(NEW.tier2b_confirmation->>'confirmed_at')::timestamptz",s)
        self.assertNotIn('NEW.effective_time=basis_time',s)

    def test_investigation_selects_only_matching_rules(self):
        item=investigation_item()
        template=item.model_dump(exclude={'hypothesis_refs','scheduling_state','scheduled_window_from','scheduled_window_until'})
        rule=m.InvestigationRule(**template,rule_ref='R1',hypothesis_codes=('HYP_A',),missing_evidence_codes=('GAP',))
        self.assertFalse(r.select_investigation_items(hypotheses={A:'UNRELATED'},missing_evidence_codes=('GAP',),released_rules=(rule,)))
        self.assertFalse(r.select_investigation_items(hypotheses={A:'HYP_A'},missing_evidence_codes=(),released_rules=(rule,)))
        result=r.select_investigation_items(hypotheses={A:'HYP_A',B:'UNRELATED'},missing_evidence_codes=('GAP',),released_rules=(rule,))
        self.assertEqual(result[0].hypothesis_refs,(A,));self.assertEqual(result[0].scheduling_state,'NEEDS_ANCHOR')

    def test_schedule_uses_eight_week_anchor_and_physiological_window(self):
        item=investigation_item()
        due=NOW+timedelta(weeks=8)
        x=r.schedule_investigation(item,repeat_anchor_at=NOW,physiological_windows=((due-timedelta(hours=1),due+timedelta(hours=1)),))
        self.assertEqual(x.scheduled_window_from,due);self.assertEqual(x.scheduling_state,'READY_TO_SCHEDULE')
        self.assertEqual(r.schedule_investigation(item,repeat_anchor_at=None,physiological_windows=()).scheduling_state,'NEEDS_ANCHOR')

    def test_initial_investigation_needs_no_fabricated_prior_sample(self):
        item=investigation_item(repeat_after_weeks=None,repeat_anchor=None,repeat_anchor_ref=None)
        scheduled=r.schedule_investigation(item,repeat_anchor_at=None,physiological_windows=((NOW,NOW+timedelta(hours=1)),))
        self.assertEqual(scheduled.scheduling_state,'READY_TO_SCHEDULE')
        self.assertEqual(scheduled.scheduled_window_from,NOW)

    def test_tier2b_cannot_use_standard_plan(self):
        self.assertFalse(r.delivery_eligible(eligibility(requested_grade='DELIVERY_GRADE_1_STANDARD',action_codes=('STANDARD_PLAN',)))[0])

    def test_grade0_cannot_hide_standard_actions(self):
        with self.assertRaises(ValueError):eligibility(action_codes=('STANDARD_PLAN',))

    def test_day1_redflags_and_unknown_safety_block(self):
        for state in ('RED_FLAG','ABSOLUTE_CONTRAINDICATION','UNKNOWN'):
            self.assertFalse(r.delivery_eligible(eligibility(m08_status=state))[0])

    def test_day1_revoked_conflicted_or_unverified_block(self):
        for field in ('current_authorization','facts_current_conflict_free','source_and_confirmation_verified','policy_current'):
            self.assertFalse(r.delivery_eligible(eligibility(**{field:False}))[0])

    def test_investigation_rule_generates_draft(self):
        x=order();self.assertEqual(x.status,'DRAFT_RECOMMENDATION');self.assertFalse(x.executable_lab_order)
        self.assertEqual(x.items[0].repeat_after_weeks,8)

    def test_investigation_no_rule_no_orders(self):
        x=order(current_rule_verified=False);self.assertEqual(x.status,'WAIT_RULE');self.assertFalse(x.items)

    def test_investigation_safety_hold(self):
        self.assertEqual(order(m08_clear=False).status,'HOLD')

    def test_investigation_must_bind_real_hypotheses(self):
        with self.assertRaises(ValueError):order(hypothesis_refs=(B,),missing_evidence_codes=('GAP',))

    def test_investigation_missing_evidence_can_trigger_one_hypothesis(self):
        self.assertEqual(order(hypothesis_refs=(A,),missing_evidence_codes=('GAP',)).status,'DRAFT_RECOMMENDATION')

    def test_investigation_no_invented_schedule(self):
        with self.assertRaises(ValueError):investigation_item(scheduled_window_from=NOW,scheduled_window_until=NOW+timedelta(hours=1))
        with self.assertRaises(ValueError):investigation_item(scheduling_state='READY_TO_SCHEDULE')

    def test_washout_requires_substance_and_clinician(self):
        with self.assertRaises(ValueError):m.SamplingTimingRequirement(requirement_code='SUPPLEMENT_WASHOUT',instruction='synth',lower='1',upper='2',unit='DAY',protocol_release_ref='synth')

    def test_all_four_adherence_barriers(self):
        expected=('M08_ADR_HANDOFF','MICROSTEP_PREPARATION','DINING_OUT_FALLBACK','MI_AUTONOMY_SUPPORT')
        for barrier,target in zip(('PHYSIOLOGICAL_DISCOMFORT','TASTE_OR_COOKING_FRICTION','SOCIAL_DINING_OUT','PSYCHOLOGICAL_STRESS_OVERLOAD'),expected):
            a=m.AdherenceBarrierAssessment(plan_version_ref=A,assessment_ref=B,barrier_type=barrier,answer_state='CONFIRMED',evidence_receipt_ref='synth',question_rounds=1,response_mode='GENTLE_QUESTION')
            self.assertEqual(r.adherence_strategy(a)[0],target)

    def test_adherence_unknown_does_not_recalculate(self):
        a=m.AdherenceBarrierAssessment(plan_version_ref=A,assessment_ref=B,barrier_type=None,answer_state='DECLINED',evidence_receipt_ref='synth',question_rounds=1,response_mode='MICRO_CARD')
        self.assertEqual(r.adherence_strategy(a)[0],'WAIT_BARRIER')

    def test_adherence_second_round_rejected(self):
        with self.assertRaises(ValueError):m.AdherenceBarrierAssessment(plan_version_ref=A,assessment_ref=B,barrier_type=None,answer_state='NO_RESPONSE',evidence_receipt_ref='synth',question_rounds=2,response_mode='GENTLE_QUESTION')

    def test_l1_4500_is_allowed_even_on_cache_miss(self):
        for state in ('HIT','MISS','UNSUPPORTED'):
            b=m.L1PromptBudget(static_cached_prefix_tokens=2500,dynamic_active_suffix_tokens=2000,prefix_release_ref='synth',prefix_sha256='a'*64,model_tokenizer_ref='synth',cache_state=state)
            self.assertEqual(r.l1_budget_route(static_tokens=b.static_cached_prefix_tokens,dynamic_tokens=b.dynamic_active_suffix_tokens)[0],'L1')

    def test_l1_overflow_and_missing_safety(self):
        self.assertEqual(r.l1_budget_route(static_tokens=2500,dynamic_tokens=2001)[0],'COMPACT_AND_REVALIDATE')
        self.assertEqual(r.l1_budget_route(static_tokens=2501,dynamic_tokens=100)[0],'DETERMINISTIC_OR_ASYNC')
        self.assertEqual(r.l1_budget_route(static_tokens=100,dynamic_tokens=100,safety_context_complete=False)[0],'DETERMINISTIC_OR_ASYNC')

    def test_routine_single_reviewer_and_targeted_escalation(self):
        base=dict(plan_version_ref=A,m08_receipt_ref='synth',policy_release_ref='synth',primary_role='HEALTH_MANAGER',special_population_match=False,dssi_match=False,high_risk_supplement_match=False,safety_state='CLEAR')
        x=r.review_route(m.ReviewRoutingRequest(**base),current_m08_receipt_verified=True)
        self.assertEqual(x['required_roles'],('HEALTH_MANAGER',));self.assertEqual(x['mode'],'PRIMARY_SINGLE_SIGNOFF')
        for flag,role in [('special_population_match','PHYSICIAN'),('dssi_match','CLINICAL_PHARMACIST'),('high_risk_supplement_match','CLINICAL_PHARMACIST')]:
            y=r.review_route(m.ReviewRoutingRequest(**(base|{flag:True})),current_m08_receipt_verified=True)
            self.assertIn(role,y['required_roles']);self.assertEqual(y['mode'],'TARGETED_COSIGN')
        self.assertEqual(r.review_route(m.ReviewRoutingRequest(**base),current_m08_receipt_verified=False)['status'],'HOLD')

    def test_sbar_noise_limit_and_required_evidence(self):
        base=dict(plan_version_ref=A,dependency_sha256='a'*64,m08_receipt_ref='synth',situation='现状',background='背景',assessment='评估',recommendation='建议',evidence_refs=('synth',),blocking_reason_codes=())
        m.SBARReviewCard(**base)
        with self.assertRaises(ValueError):m.SBARReviewCard(**(base|{'background':'长'*241}))
        with self.assertRaises(ValueError):m.SBARReviewCard(**(base|{'evidence_refs':()}))

    def test_sql_telemetry_has_no_hfg_or_outbox_trigger(self):
        s=(Path(__file__).resolve().parents[3]/'00_权威合同_SingleSource'/'core_contracts.sql').read_text(encoding='utf-8')
        section=s[s.index('CREATE TABLE fm_v14.m02_timeseries_telemetry'):s.index('CREATE TABLE fm_v14.m02_panel_groups')]
        self.assertNotIn('fact_emit_event',section);self.assertNotIn('hfg_decision',section)
        self.assertIn('FORCE ROW LEVEL SECURITY',section);self.assertIn('TO fm_v14_m07',section)
        self.assertIn("WHERE source_tier<>'TIER_2B_USER_CONFIRMED_REPORT'",s)

    def test_generated_schema_contains_all_patch_contracts(self):
        schema=c.export_json_schema()
        for name in ('TelemetryBatch','TelemetryAggregateProposal','LongitudinalChangeRequest','DeliveryEligibilityRequest','NextBestInvestigationOrder','AdherenceBarrierAssessment','L1PromptBudget','SBARReviewCard','ReviewRoutingRequest'):
            self.assertIn(name,schema['$defs'])

    def test_archived_docx_snapshots_and_current_markdown_are_preserved(self):
        import hashlib, zipfile, xml.etree.ElementTree as ET
        root=Path(__file__).resolve().parents[3]
        snapshots=root/'90_归档与历史/20261102_交付包_DOCX快照'
        sources=[
            ('01_项目总控与唯一架构基线裁决清单_V1.4候选版', '01_项目总控'),
            ('02_M02健康事实双时态主库与假设物理分表工程规格_V1.2候选版', '03_模块方案/M02_健康事实与HFG'),
            ('03_M04复杂度三级路由与核心自主运行PEV架构设计_V1.2候选版', '03_模块方案/M04_动态决策与领域能力'),
        ]
        # DOCX is frozen historical evidence. Current candidate Markdown evolves.
        expected={'01_项目总控与唯一架构基线裁决清单_V1.4候选版': '954b9ce396ab9dab99b6cc1e66d0224fd9e13ceba1d5b6f52afa1726566bc9ff', '02_M02健康事实双时态主库与假设物理分表工程规格_V1.2候选版': 'd3cb294e343e56686b1b09dfb6552e7f4cec9e66d2b152f9f398a56205e223e5', '03_M04复杂度三级路由与核心自主运行PEV架构设计_V1.2候选版': '4b7ab53be1d8b097a0f874a18ad49ba1259655630cdad600c6494f9e4baba76d'}
        for stem, directory in sources:
            source=snapshots/(stem+'.docx')
            self.assertEqual(hashlib.sha256(source.read_bytes()).hexdigest(), expected[stem])
            with zipfile.ZipFile(source) as archive:
                body=ET.fromstring(archive.read('word/document.xml'))
            self.assertTrue(list(body.iter('{http://schemas.openxmlformats.org/wordprocessingml/2006/main}t')))
            self.assertTrue((root/directory/(stem+'.md')).is_file())


if __name__=='__main__':unittest.main(verbosity=2)
