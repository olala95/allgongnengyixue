"""Synthetic contract checks, never production/integration acceptance."""
from datetime import datetime, timedelta, timezone
from decimal import Decimal
import importlib.util
import json
from pathlib import Path
import sys
import unittest
from uuid import UUID

BASE = Path(__file__).resolve().parents[1]
CONTRACTS = BASE.parents[1] / '00_权威合同_SingleSource'
sys.path.insert(0,str(CONTRACTS))
import core_schemas as c

A=UUID('00000000-0000-4000-8000-000000000001')
B=UUID('00000000-0000-4000-8000-000000000002')
NOW=datetime(2026,11,2,0,0,tzinfo=timezone.utc)

def fact(**changes):
    v=dict(contract_kind='FACT_VERSION',record_kind='FACT',tenant_id=A,subject_person_id=B,
    fact_id=A,fact_version_id=B,version_no=1,fact_type='LAB_RESULT',metric_code='SYNTHETIC_METRIC',
    source_ref='synthetic-report',source_context_ref='synthetic-sample',source_tier=c.SourceTier.TIER_4_USER_SELF_REPORTED,
    source_origin='USER_INPUT',ingestion_method='FORM_SUBMISSION',source_check_state='UNVERIFIED',
    asserted_by_actor_ref=c.ActorRef(value='synthetic-actor'),recorded_by_actor_ref=c.ActorRef(value='synthetic-recorder'),
    submitted_by_actor_ref=c.ActorRef(value='synthetic-adapter'),effective_time=NOW,effective_time_precision='SECOND',
    recorded_time=NOW,valid_from=None,valid_until=None,ttl_policy_ref=None,
    raw_value='1.25',raw_unit='synthetic-unit',normalized_value=Decimal('1.25'),normalized_unit='synthetic-unit',
    unit_dictionary_version='synthetic-units-v1',hfg_decision_ref=A,payload_schema_ref='synthetic-payload-v1')
    v.update(changes)
    return c.FactVersion(**v)

def router(**changes):
    v=dict(contract_kind='ROUTER_INPUT',intent='GENERAL',mode='T0_PUBLIC',safety_status='CLEAR',
        authorization_current=False,rules_available=False,dependency_conflict=False,special_population=False)
    v.update(changes)
    return c.RouterInput(**v)

def policy(**changes):
    v=dict(contract_kind='FRESHNESS_POLICY',policy_id=A,purpose='SYNTHETIC_TEST',metric_code='SYNTHETIC_METRIC',
           source_tier=c.SourceTier.TIER_4_USER_SELF_REPORTED,approval_status='APPROVED',enabled=True,
           ttl_seconds=60,professional_approval_ref='SYNTHETIC_ONLY_NOT_CLINICAL')
    v.update(changes)
    return c.FreshnessPolicy(**v)

class IdentityAndFacts(unittest.TestCase):
    def test_fact_keeps_decimal_zero(self):
        self.assertEqual(fact(normalized_value=Decimal('0')).normalized_value,Decimal('0'))
    def test_source_context_kind_defaults_to_unknown(self):
        self.assertEqual(fact().source_context_kind,'UNKNOWN')

    def test_source_context_kind_accepts_registered_values(self):
        for value in ['REPORT_FIELD','SPECIMEN','COLLECTION_EVENT','DEVICE_SESSION','SELF_REPORTED_EVENT','OTHER_VERIFIED','UNKNOWN']:
            with self.subTest(value=value): self.assertEqual(fact(source_context_kind=value).source_context_kind,value)

    def test_source_context_kind_rejects_unregistered_value(self):
        with self.assertRaises(ValueError): fact(source_context_kind='PANEL_GROUP')
    def test_fact_rejects_hypothesis_discriminator(self):
        with self.assertRaises(ValueError):fact(record_kind='HYPOTHESIS')
    def test_fact_rejects_ai_extension(self):
        with self.assertRaises(ValueError):fact(hypothesis='synthetic-inference')
    def test_reject_float_as_authority_value(self):
        with self.assertRaises(ValueError):fact(normalized_value=1.25)
    def test_reject_nan(self):
        with self.assertRaises(ValueError):fact(normalized_value=Decimal('NaN'))
    def test_unknown_is_not_zero(self):
        with self.assertRaises(ValueError):fact(normalized_value=None)
        self.assertIsNone(fact(normalized_value=None,missing_reason='UNKNOWN').normalized_value)
    def test_unknown_and_actual_zero_cannot_coexist(self):
        with self.assertRaises(ValueError):fact(normalized_value=Decimal('0'),missing_reason='UNKNOWN')
    def test_unit_is_required(self):
        with self.assertRaises(ValueError):fact(normalized_unit=None)
    def test_tier1_requires_professional_ref(self):
        with self.assertRaises(ValueError):fact(source_tier=c.SourceTier.TIER_1_CLINICIAN_VERIFIED)
    def test_ocr_does_not_get_tier2(self):
        with self.assertRaises(ValueError):fact(source_tier=c.SourceTier.TIER_2_LAB_REPORT_VERIFIED,source_check_state='USER_CONFIRMED')
    def test_date_precision_no_invented_midnight(self):
        with self.assertRaises(ValueError):fact(effective_time_precision='DATE',effective_date=NOW.date())
        self.assertIsNone(fact(effective_time_precision='DATE',effective_date=NOW.date(),effective_time=None).effective_time)
    def test_aware_timestamp(self):
        with self.assertRaises(ValueError):fact(effective_time=NOW.replace(tzinfo=None))
    def test_reversed_interval(self):
        with self.assertRaises(ValueError):fact(ttl_policy_ref=A,valid_from=NOW,valid_until=NOW-timedelta(seconds=1))
    def test_ttl_requires_policy(self):
        with self.assertRaises(ValueError):fact(valid_from=NOW,valid_until=NOW+timedelta(seconds=60))
    def test_ref_kind_cannot_substitute_account(self):
        with self.assertRaises(ValueError):c.SubjectRef(kind='ACCOUNT',value='synthetic-ref')
    def test_public_does_not_accept_subject(self):
        with self.assertRaises(ValueError):c.PublicIntent(contract_kind='PUBLIC_T0',intent_code='GREETING',subject_ref='synthetic-subject')
    def test_service_does_not_forge_account_session(self):
        with self.assertRaises(ValueError):c.ServiceIdentity(principal_kind='SERVICE',principal_ref=c.PrincipalRef(value='p'),actor_ref=c.ActorRef(value='a'),service_ref='s',workload_verified=True,expires_at=NOW,session_ref='fake')

class BoundedRuntime(unittest.TestCase):
    def test_public_general_fast(self):self.assertEqual(c.route_request(router())[0],'L1')
    def test_public_cannot_read_status(self):self.assertEqual(c.route_request(router(intent='STATUS_QUERY'))[0],'DENY')
    def test_safety_precedes_low_complexity(self):self.assertEqual(c.route_request(router(safety_status='RED_FLAG'))[0],'STOP_AND_ROUTE')
    def test_adverse_event_not_blindly_slow(self):self.assertEqual(c.route_request(router(intent='ADVERSE_EVENT',mode='T1_PERSONALIZED',safety_status='POTENTIAL',authorization_current=True,rules_available=True))[0],'HOLD')
    def test_no_auth_is_denied(self):self.assertEqual(c.route_request(router(mode='T1_PERSONALIZED',intent='NEW_PLAN',rules_available=True))[0],'DENY')
    def test_no_rule_wait(self):self.assertEqual(c.route_request(router(mode='T1_PERSONALIZED',intent='NEW_PLAN',authorization_current=True))[0],'WAIT_RULE')
    def test_report_slow(self):self.assertEqual(c.route_request(router(mode='T0_AUTHORIZED_SUMMARY',intent='NEW_REPORT',authorization_current=True))[0],'L3')
    def test_l2_does_not_claim_activation(self):self.assertEqual(c.route_request(router(mode='T1_PERSONALIZED',intent='LOCAL_SUBSTITUTION',authorization_current=True,rules_available=True))[0],'L2')
    def test_unknown_dependency_holds(self):self.assertEqual(c.route_request(router(mode='T1_PERSONALIZED',authorization_current=True,rules_available=True,dependency_conflict=True))[0],'HOLD')
    def test_budget_edges(self):
        for field,value in [('max_steps_per_turn',7),('max_tool_calls_per_node',4),('max_semantic_repairs',2),('max_natural_language_question_rounds',4),('steps_used',7)]:
            with self.subTest(field=field),self.assertRaises(ValueError):
                c.RuntimeBudget(contract_kind='RUNTIME_BUDGET',turn_id=A,budget_version=1,**{field:value})
    def test_zero_remaining_is_valid_but_not_extra_step(self):
        b=c.RuntimeBudget(contract_kind='RUNTIME_BUDGET',turn_id=A,budget_version=1,steps_used=6)
        with self.assertRaises(ValueError):c.RuntimeBudget(**{**b.model_dump(),'steps_used':7})
    def test_terminal_state_cannot_restart(self):
        for s in ['SUCCEEDED','DENIED','CANCELLED']:
            with self.assertRaises(ValueError):c.assert_transition(s,'EXECUTING')
    def test_wait_rechecks_guard(self):
        c.assert_transition('WAIT_PROFESSIONAL','GUARDED')
        with self.assertRaises(ValueError):c.assert_transition('WAIT_PROFESSIONAL','EXECUTING')
    def test_dedup_canonical_key_order(self):
        kw=dict(tenant_id=A,subject_person_id=B,task_id=A,turn_id=B,tool_name='synthetic-tool',tool_version='1')
        self.assertEqual(c.canonical_tool_hash(**kw,canonical_args={'b':2,'a':'1'}),c.canonical_tool_hash(**kw,canonical_args={'a':'1','b':2}))
        self.assertNotEqual(c.canonical_tool_hash(**kw,canonical_args={'a':'1'}),c.canonical_tool_hash(**{**kw,'tenant_id':B},canonical_args={'a':'1'}))
    def test_dedup_rejects_nonfinite_float(self):
        with self.assertRaises(ValueError):c.canonical_tool_hash(tenant_id=A,subject_person_id=B,task_id=A,turn_id=B,tool_name='x',tool_version='1',canonical_args={'n':float('nan')})

class PolicyAndOutbound(unittest.TestCase):
    def test_unapproved_policy_cannot_enable(self):
        with self.assertRaises(ValueError):policy(approval_status='PROPOSED')
    def test_disabled_policy_waits(self):self.assertEqual(c.freshness(policy(approval_status='PROPOSED',enabled=False),NOW,NOW),'WAIT_RULE')
    def test_ttl_half_open_boundary(self):
        p=policy();self.assertEqual(c.freshness(p,NOW,NOW+timedelta(seconds=59)),'FRESH')
        self.assertEqual(c.freshness(p,NOW,NOW+timedelta(seconds=60)),'EXPIRED')
    def test_future_time_unknown(self):self.assertEqual(c.freshness(policy(),NOW+timedelta(seconds=1),NOW),'UNKNOWN')
    def test_explicit_no_expiry(self):self.assertEqual(c.freshness(policy(no_expiry=True,ttl_seconds=None),NOW,NOW+timedelta(days=1000)),'FRESH')
    def test_outbound_blocks_direct_identifiers_and_free_text(self):
        kw=dict(contract_kind='OUTBOUND_PROMPT',subject_alias=A,intent_code='SYNTHETIC',export_consent_ref=B,guard_receipt_ref='g',scrubber_release_ref='s',unstructured_text_present=False)
        for slots in [{'name':'synthetic-name'},{'metric_code':'13800000000'},{'metric_code':'合成姓名与精确地址'}]:
            with self.subTest(slots=slots),self.assertRaises(ValueError):c.OutboundPrompt(**kw,allowed_slots=slots)
        c.OutboundPrompt(**kw,allowed_slots={'metric_code':'SYNTHETIC_METRIC','normalized_value':'1.25'})
        with self.assertRaises(ValueError):c.OutboundPrompt(**{**kw,'unstructured_text_present':True},allowed_slots={})
    def test_t1_requires_same_version_and_all_gates(self):
        kw=dict(contract_kind='T1_ACTIVATION_EVIDENCE',current_plan_version_ref=A,verified_plan_version_ref=A,
            reviewed_plan_version_ref=A,confirmed_plan_version_ref=A,authorization_current=True,
            deterministic_verification_passed=True,professional_approved=True,reviewer_scope_and_credentials_current=True,
            conflict_of_interest_clear=True,user_or_guardian_confirmed=True,dependency_versions_current=True,safety_holds_clear=True)
        self.assertTrue(c.T1ActivationEvidence(**kw).may_activate())
        for field in ['authorization_current','professional_approved','user_or_guardian_confirmed','safety_holds_clear']:
            self.assertFalse(c.T1ActivationEvidence(**{**kw,field:False}).may_activate())
        self.assertFalse(c.T1ActivationEvidence(**{**kw,'reviewed_plan_version_ref':B}).may_activate())
    def test_json_schema_is_single_generated_source(self):
        exported=json.loads((CONTRACTS/'core_contracts.schema.json').read_text(encoding='utf-8'))
        self.assertEqual(exported,c.export_json_schema())
        self.assertEqual(exported['$schema'],'https://json-schema.org/draft/2020-12/schema')
    def test_llm_cannot_be_safety_calculator_solver_or_idempotency_engine(self):
        for code in ['RED_FLAG_SCREEN','POPULATION_GATE','DSSI_CHECK','DRI_UL_CHECK',
                     'NUTRIENT_ARITHMETIC','MEAL_SOLVER','EVENT_IDEMPOTENCY']:
            with self.subTest(action=code),self.assertRaises(ValueError):
                c.ActionExecutionContract(contract_kind='ACTION_EXECUTION',action_code=code,
                    executor_kind='CONTROLLED_LLM',implementation_release_ref='synthetic-engine')
        with self.assertRaises(ValueError):
            c.ActionExecutionContract(contract_kind='ACTION_EXECUTION',action_code='DSSI_CHECK',
                executor_kind='DETERMINISTIC_RULE',implementation_release_ref='synthetic-engine')
        c.ActionExecutionContract(contract_kind='ACTION_EXECUTION',action_code='NUTRIENT_ARITHMETIC',
            executor_kind='DETERMINISTIC_CALCULATOR',implementation_release_ref='synthetic-engine')

if __name__=='__main__': unittest.main(verbosity=2)
