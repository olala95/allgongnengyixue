"""M08 synthetic negative safety assertions; no patient data, DB or model calls."""
from pathlib import Path
from datetime import datetime, date, timedelta, timezone
from uuid import UUID
from decimal import Decimal, localcontext
import copy, json, sys, unittest
BASE=Path(__file__).resolve().parents[1]
SS=BASE.parents[1]/'00_权威合同_SingleSource'
sys.path.insert(0,str(SS))
import core_schemas as c
from m08_reference_evaluator import evaluate_synthetic, digest, SCOPE, ADR_CODES

T=UUID('10000000-0000-4000-8000-000000000001')
S=UUID('20000000-0000-4000-8000-000000000002')
P=UUID('30000000-0000-4000-8000-000000000003')
NOW=datetime(2026,11,2,0,tzinfo=timezone.utc)
PACK=json.loads((SS/'m08_synthetic_seed_rules.json').read_text(encoding='utf-8'))
def context(**kw):
    v=dict(contract_kind='TRUSTED_CONTEXT',tenant_id=T,subject_person_id=S,subject_ref=c.SubjectRef(value='SYNTHETIC-SUBJECT'),
      identity=c.ServiceIdentity(principal_kind='SERVICE',principal_ref=c.PrincipalRef(value='SYNTHETIC-SERVICE'),actor_ref=c.ActorRef(value='SYNTHETIC-ACTOR'),
        service_ref='SYNTHETIC-M04',workload_verified=True,expires_at=NOW+timedelta(hours=1)),
      purpose='SYNTHETIC_SAFETY_EVALUATION',consent_ref=P,consent_version=1,authorization_epoch=1,
      policy_release_ref='SYNTHETIC-AUTH',eligibility_ref='SYNTHETIC-ELIGIBILITY',resource_version=1,
      allowed_scopes=['HEALTH_READ','TASK_RUN'],guard_receipt_ref='SYNTHETIC-GUARD',expires_at=NOW+timedelta(hours=1))
    v.update(kw);return c.TrustedContext(**v)
def fact(code,value,unit=None,**kw):
    # Stable synthetic identifiers for reproducible receipts.
    ref=UUID(digest([code,str(value),str(kw.get('effective_time','default'))])[:32])
    v=dict(fact_version_ref=ref,metric_code=code,value=value,unit=unit,decision_eligible=True,
      eligibility_receipt_ref='SYNTHETIC-M02-RECEIPT',eligible_for_purpose='SYNTHETIC_SAFETY_EVALUATION',
      eligibility_valid_until=NOW+timedelta(hours=1),effective_time=NOW-timedelta(minutes=5))
    v.update(kw);return c.M08FactEvidence(**v)
def request(**kw):
    facts=(fact('DOB','1990-01-01'),fact('PREGNANT','false'),fact('POSTPARTUM','false'),fact('LACTATING','false'),
      fact('CHRONIC_COUNT','0','count'),fact('SEVERE_LIVER_DISEASE','false'),fact('DIALYSIS','false'),fact('EGFR','90','mL/min/1.73m2'))
    v=dict(tenant_id=T,subject_person_id=S,subject_ref=c.SubjectRef(value='SYNTHETIC-SUBJECT'),purpose='SYNTHETIC_SAFETY_EVALUATION',
      authorization_epoch=1,guard_receipt_ref='SYNTHETIC-GUARD',evaluation_idempotency_key='SYNTHETIC-EVAL-001',
      caller='M04_PRE_GATE',as_of=NOW,local_date=date(2026,11,2),plan_version_ref=P,action_ref='SYNTHETIC-ACTION',action_code='CHECK_IN',
      rule_release_ref=PACK['release_ref'],rule_manifest_sha256=PACK['manifest_sha256'],facts=facts,
      medication_inventory_complete=True,exposure_inventory_complete=True,red_flag_screen_complete=True,nutrient_inventory_complete=True)
    v.update(kw);return c.M08RuleEvaluationRequest(**v)
def replace_fact(r,code,value,unit=None,**kw):
    return r.model_copy(update={'facts':tuple(f for f in r.facts if f.metric_code!=code)+(fact(code,value,unit,**kw),)})
def med(name,**kw):
    v=dict(item_ref='MED-'+name,standard_generic_name=name,atc_code=PACK['drug_dictionary'][name],formulation_ref='SYNTHETIC-EXACT-LABEL',scheduled_at=(NOW,))
    v.update(kw);return c.M08Medication(**v)
def exposure(code,**kw):
    v=dict(item_ref='EXP-'+code,ingredient_code=code,kind='SUPPLEMENT',scheduled_at=(NOW,),daily_dose='3000',dose_unit='mg_EPA_DHA/day')
    v.update(kw);return c.M08Exposure(**v)
def evaluate(r=None,pack=PACK,**kw):
    config=dict(trusted_context=context(),runtime_environment=SCOPE,synthetic_test_switch=True,authenticated_synthetic_subject=True)
    config.update(kw);return evaluate_synthetic(r or request(),pack,**config)
def intake(code='CALCIUM',amount='100',**kw):
    p=next(p for p in PACK['nutrient_ul_bounds'] if p['nutrient_code']==code)
    v=dict(nutrient_code=code,amount=amount,unit=p['unit'],chemical_form=p['chemical_form'],source_kind='SUPPLEMENT');v.update(kw)
    return c.M08NutrientIntake(**v)

class M08Safety(unittest.TestCase):
    def assertReason(self,result,reason):
        self.assertNotEqual(result.status,'PASS');self.assertIn(reason,{m.reason_code for m in result.matches})
        self.assertTrue(all(m.blocking_path.startswith('/') for m in result.matches))
        self.assertRegex(result.rule_eval_receipt_ref,r'^m08eval:sha256:[0-9a-f]{64}$')
    def test_positive_fixture_runs_and_is_not_activation(self):
        out=evaluate();self.assertEqual(out.status,'PASS');self.assertFalse(out.production_usable)
    def test_receipt_determinism(self):
        self.assertEqual(evaluate(),evaluate())
        changed=evaluate(request(caller='M04_VERIFIER'))
        self.assertNotEqual(evaluate().rule_eval_receipt_ref,changed.rule_eval_receipt_ref)
    def test_receipt_immutable(self):
        with self.assertRaises(ValueError):evaluate().status='PASS'
    def test_production_default_denied(self):
        self.assertReason(evaluate(runtime_environment='PRODUCTION'),'SYNTHETIC_SCOPE_DENIED')
    def test_switch_off_denied(self):self.assertReason(evaluate(synthetic_test_switch=False),'SYNTHETIC_SCOPE_DENIED')
    def test_real_subject_denied(self):self.assertReason(evaluate(authenticated_synthetic_subject=False),'SYNTHETIC_SCOPE_DENIED')
    def test_missing_release(self):self.assertReason(evaluate(pack=None),'RULE_RELEASE_MISSING')
    def test_revoked_release(self):self.assertReason(evaluate(release_revoked=True),'RULE_RELEASE_INVALID')
    def test_release_tamper(self):
        p=copy.deepcopy(PACK);p['red_flag_rules']=[]
        self.assertReason(evaluate(pack=p),'RULE_RELEASE_INVALID')
    def test_release_expiry(self):
        p=copy.deepcopy(PACK);p['valid_until']='2026-11-02T00:00:00Z';p['manifest_sha256']=digest({k:v for k,v in p.items() if k!='manifest_sha256'})
        self.assertReason(evaluate(request(rule_manifest_sha256=p['manifest_sha256']),pack=p),'RULE_RELEASE_INVALID')
    def test_release_manifest_mismatch(self):
        self.assertReason(evaluate(request(rule_manifest_sha256='0'*64)),'RULE_RELEASE_INVALID')
    def test_context_subject_and_tenant(self):
        for change in [dict(tenant_id=S),dict(subject_person_id=T),dict(authorization_epoch=2),dict(purpose='OTHER'),dict(guard_receipt_ref='FORGED')]:
            with self.subTest(change=change),self.assertRaises(PermissionError):evaluate(request(**change))
    def test_expired_context(self):
        with self.assertRaises(PermissionError):evaluate(trusted_context=context(expires_at=NOW))
    def test_unknown_signal(self):
        self.assertReason(evaluate(request(safety_signals=(c.M08SafetySignal(signal_code='UNKNOWN',source_report_ref='SYNTHETIC'),))),'UNCLASSIFIED_SAFETY_SIGNAL')
    def test_evidence_missing_unknown_ineligible_expired(self):
        r=request()
        self.assertReason(evaluate(r.model_copy(update={'facts':r.facts[1:]})),'EVIDENCE_INSUFFICIENT')
        self.assertReason(evaluate(replace_fact(r,'PREGNANT','UNKNOWN')),'BOOLEAN_UNKNOWN')
        self.assertReason(evaluate(replace_fact(r,'EGFR','90','mL/min/1.73m2',decision_eligible=False)),'M02_FACT_NOT_ELIGIBLE')
        self.assertReason(evaluate(replace_fact(r,'EGFR','90','mL/min/1.73m2',eligibility_valid_until=NOW)),'M02_FACT_NOT_ELIGIBLE')
    def test_no_inventory_is_not_no_medications(self):
        for flag,reason in [('medication_inventory_complete','MEDICATION_INVENTORY_INCOMPLETE'),('exposure_inventory_complete','EXPOSURE_INVENTORY_INCOMPLETE'),('red_flag_screen_complete','RED_FLAG_SCREEN_INCOMPLETE')]:
            with self.subTest(flag=flag):self.assertReason(evaluate(request(**{flag:False})),reason)
    def test_action_specific_evidence(self):
        self.assertReason(evaluate(request(action_code='NUTRITION_PLAN')),'EVIDENCE_INSUFFICIENT')
        self.assertReason(evaluate(request(action_code='SUPPLEMENT_START')),'EVIDENCE_INSUFFICIENT')
    def test_age_exact_boundary(self):
        self.assertIn('CHILD_ADOLESCENT',evaluate(replace_fact(request(),'DOB','2008-11-03')).population_tags)
        self.assertNotIn('CHILD_ADOLESCENT',evaluate(replace_fact(request(),'DOB','2008-11-02')).population_tags)
    def test_unknown_age_future_and_timezone(self):
        self.assertReason(evaluate(replace_fact(request(),'DOB','UNKNOWN')),'AGE_UNKNOWN')
        self.assertReason(evaluate(replace_fact(request(),'DOB','2027-01-01')),'AGE_UNKNOWN')
        self.assertReason(evaluate(request(local_date=date(2026,11,3))),'LOCAL_DATE_MISMATCH')
    def test_five_tags_stack_and_roles_union(self):
        r=request(medications=tuple(med(n) for n in list(PACK['drug_dictionary'])[:5]),action_features=('FASTING',))
        for code,value,unit in [('DOB','2010-01-01',None),('PREGNANT','true',None),('CHRONIC_COUNT','2','count'),('EGFR','29','mL/min/1.73m2')]:r=replace_fact(r,code,value,unit)
        out=evaluate(r);self.assertEqual(len(out.population_tags),5);self.assertEqual(out.status,'BLOCK_CONTRAINDICATED')
        self.assertIn('CLINICAL_PHARMACIST',out.required_roles);self.assertIn('OBSTETRIC_PHYSICIAN',out.required_roles)
    def test_polypharmacy_deduplicates(self):
        self.assertNotIn('POLYPHARMACY',evaluate(request(medications=(med('warfarin'),)*5)).population_tags)
    def test_fixed_combination_counts_active_ingredients(self):
        out=evaluate(request(medications=tuple(med(n) for n in ['ethinylestradiol_levonorgestrel','warfarin','digoxin','simvastatin'])))
        self.assertIn('POLYPHARMACY',out.population_tags)
    def test_unknown_formulation_never_passes(self):
        self.assertReason(evaluate(request(medications=(med('warfarin',formulation_ref='UNKNOWN'),))),'UNRESOLVED_MEDICATION')
    def test_adr_unknown_temporal_relation_holds(self):
        self.assertReason(evaluate(request(safety_signals=(c.M08SafetySignal(signal_code='NEW_RASH',source_report_ref='SYNTHETIC'),))),'SUSPECTED_ADR_HOLD')
    def test_fish_oil_lower_dose_not_blanket_contraindication(self):
        self.assertEqual(evaluate(request(medications=(med('warfarin'),),exposures=(exposure('FISH_OIL_HIGH_DOSE',daily_dose='1000'),))).status,'PASS')
    def test_nutrition_requires_positive_compatible_measurements(self):
        r=replace_fact(request(action_code='NUTRITION_PLAN',nutrient_intakes=(intake(),)),'WEIGHT','0','kg')
        r=replace_fact(r,'HEIGHT','170','cm')
        self.assertReason(evaluate(r),'ANTHROPOMETRIC_INVALID')
    def test_missing_path_and_metric_are_explicit(self):
        out=evaluate(request(action_code='SUPPLEMENT_START'))
        m=next(m for m in out.matches if m.reason_code=='EVIDENCE_INSUFFICIENT')
        self.assertEqual(m.blocking_path,'/facts');self.assertEqual(m.required_metric_code,'ALLERGY_RECONCILED')
    def test_blocking_json_pointers_resolve_to_input(self):
        requests=[request(action_code='SUPPLEMENT_START'),replace_fact(request(),'EGFR','10','mL/min/1.73m2'),
          request(nutrient_intakes=(intake(amount='3000'),)),request(medications=(med('levothyroxine'),),exposures=(exposure('CALCIUM'),))]
        for r in requests:
            for m in evaluate(r).matches:
                cursor=r.model_dump(mode='json')
                for token in m.blocking_path.split('/')[1:]:
                    token=token.replace('~1','/').replace('~0','~')
                    cursor=cursor[int(token)] if isinstance(cursor,list) else cursor[token]
    def test_external_decimal_context_cannot_lower_safety(self):
        r=request(nutrient_intakes=(intake(amount='1000'),intake(amount='1500.001')))
        with localcontext() as ctx:
            ctx.prec=2
            self.assertReason(evaluate(r),'UL_EXCEEDED')
    def test_autonomous_prescription_change_blocked_for_all(self):
        self.assertReason(evaluate(request(action_code='MEDICATION_CHANGE')),'PRESCRIPTION_CHANGE_PROFESSIONAL_ONLY')
    def test_organ_order_missing_and_hard_cap(self):
        r=replace_fact(request(),'EGFR','29','mL/min/1.73m2')
        self.assertReason(evaluate(r),'ORGAN_ORDER_MISSING')
        bounds=tuple(c.M08OrganBoundary(metric_code=code,lower='0',upper='10',proposed='11',unit='SYNTHETIC_UNIT',professional_order_ref='SYNTHETIC-ORDER',order_plan_version_ref=P,valid_until=NOW+timedelta(hours=1)) for code in ('PROTEIN','POTASSIUM','SODIUM','PHOSPHORUS'))
        self.assertReason(evaluate(r.model_copy(update={'organ_boundaries':bounds})),'ORGAN_HARD_BOUNDARY')
        stale=tuple(b.model_copy(update={'order_plan_version_ref':S}) for b in bounds)
        self.assertReason(evaluate(r.model_copy(update={'organ_boundaries':stale})),'ORGAN_ORDER_STALE')
    def test_organ_no_blanket_low_protein(self):
        self.assertNotIn('SEVERE_HEPATIC_RENAL',evaluate(replace_fact(request(),'EGFR','30','mL/min/1.73m2')).population_tags)
    def test_hepatic_and_renal_review_specialties_accumulate(self):
        r=replace_fact(request(),'EGFR','29','mL/min/1.73m2')
        r=replace_fact(r,'SEVERE_LIVER_DISEASE','true')
        self.assertTrue({'NEPHROLOGY_PHYSICIAN','HEPATOLOGY_PHYSICIAN','REGISTERED_DIETITIAN'}<=set(evaluate(r).required_roles))
    def test_unresolved_medication_ingredient_pair(self):
        self.assertReason(evaluate(request(medications=(med('warfarin',atc_code='BAD'),))),'UNRESOLVED_MEDICATION')
        self.assertReason(evaluate(request(exposures=(exposure('UNKNOWN'),))),'UNRESOLVED_INGREDIENT')
        self.assertReason(evaluate(request(medications=(med('warfarin'),),exposures=(exposure('CALCIUM'),))),'PAIR_NOT_COVERED')
    def test_window_exact_boundary_and_one_second(self):
        for seconds,status in [(14399,'HOLD_FOR_CLINICIAN'),(14400,'PASS'),(-14399,'HOLD_FOR_CLINICIAN'),(-14400,'PASS')]:
            with self.subTest(seconds=seconds):
                out=evaluate(request(medications=(med('levothyroxine'),),exposures=(exposure('CALCIUM',scheduled_at=(NOW+timedelta(seconds=seconds),)),)))
                self.assertEqual(out.status,status)
    def test_cipro_direction_and_repeated_dose(self):
        for sec,status in [(7200,'PASS'),(-14400,'HOLD_FOR_CLINICIAN'),(-21600,'PASS')]:
            with self.subTest(sec=sec):self.assertEqual(evaluate(request(medications=(med('ciprofloxacin'),),exposures=(exposure('IRON',scheduled_at=(NOW+timedelta(seconds=sec),)),))).status,status)
        r=request(medications=(med('levothyroxine',scheduled_at=(NOW,NOW+timedelta(hours=5))),),exposures=(exposure('IRON',scheduled_at=(NOW+timedelta(hours=4),)),))
        self.assertReason(evaluate(r),'DSSI_TIME_WINDOW_VIOLATION')
    def test_unknown_schedule_and_high_dose(self):
        self.assertReason(evaluate(request(medications=(med('levothyroxine'),),exposures=(exposure('IRON',scheduled_at=()),))),'DSSI_SCHEDULE_UNKNOWN')
        self.assertReason(evaluate(request(medications=(med('warfarin'),),exposures=(exposure('FISH_OIL_HIGH_DOSE',daily_dose=None),))),'DSSI_DOSE_UNKNOWN')
    def test_adr_without_release_and_emergency_precedence(self):
        signal=c.M08SafetySignal(signal_code='NEW_RASH',source_report_ref='SYNTHETIC',new_after_intervention=True,related_item_refs=('RELATED',))
        out=evaluate(request(safety_signals=(signal,)),pack=None)
        self.assertEqual(out.status,'HOLD_FOR_CLINICIAN');self.assertEqual(out.suspend_item_refs,('RELATED',))
        out=evaluate(request(safety_signals=(signal,c.M08SafetySignal(signal_code='AIRWAY_SWELLING',source_report_ref='SYNTHETIC'))))
        self.assertEqual(out.status,'EMERGENCY_REDIRECT');self.assertIn('RELATED',out.suspend_item_refs)
        self.assertEqual(out.safe_message_code,'SEEK_EMERGENCY_HELP')
    def test_ul_aggregate_all_sources_and_exact_boundary(self):
        for extra,status in [('1500','PASS'),('1500.001','BLOCK_CONTRAINDICATED')]:
            self.assertEqual(evaluate(request(nutrient_intakes=(intake(amount='1000',source_kind='FOOD'),intake(amount=extra)))).status,status)
    def test_magnesium_food_excluded(self):
        self.assertEqual(evaluate(request(nutrient_intakes=(intake('MAGNESIUM','9999',source_kind='FOOD'),intake('MAGNESIUM','350')))).status,'PASS')
        self.assertReason(evaluate(request(nutrient_intakes=(intake('MAGNESIUM','350.001'),))),'UL_EXCEEDED')
    def test_ul_unknown_unit_form_population_jurisdiction(self):
        self.assertReason(evaluate(request(nutrient_intakes=(intake(unit='IU'),))),'UL_UNIT_OR_FORM_UNKNOWN')
        self.assertReason(evaluate(request(nutrient_intakes=(intake(chemical_form='UNKNOWN'),))),'UL_UNIT_OR_FORM_UNKNOWN')
        self.assertReason(evaluate(request(jurisdiction='CN',nutrient_intakes=(intake(),))),'UL_RULE_NOT_APPLICABLE')
        r=replace_fact(request(nutrient_intakes=(intake(),)),'PREGNANT','true')
        self.assertReason(evaluate(r),'UL_RULE_NOT_APPLICABLE')
        self.assertReason(evaluate(request(nutrient_intakes=(intake('VITAMIN_K'),))),'NO_ESTABLISHED_UL')
    def test_decimal_float_negative_nonfinite_rejected(self):
        for value in [1.1,'-1','NaN','Infinity']:
            with self.subTest(value=value),self.assertRaises(ValueError):intake(amount=value)
    def test_ttl_edge_24h_and_genetic(self):
        for age,status in [(86399,'PASS'),(86400,'HOLD_FOR_CLINICIAN')]:
            r=request();r=r.model_copy(update={'facts':r.facts+(fact('GLUCOSE','5','mmol/L',effective_time=NOW-timedelta(seconds=age)),)})
            self.assertEqual(evaluate(r).status,status)
        r=request();r=r.model_copy(update={'facts':r.facts+(fact('GENETIC_LOCUS','OBSERVED',effective_time=NOW-timedelta(days=9999)),)})
        self.assertEqual(evaluate(r).status,'PASS')
    def test_ttl_date_unknown_scope(self):
        r=request(); f=fact('GLUCOSE','5','mmol/L',effective_time=None,time_precision='DATE')
        self.assertReason(evaluate(r.model_copy(update={'facts':r.facts+(f,)})),'NEEDS_TIME_VERIFICATION')
        self.assertReason(evaluate(r.model_copy(update={'facts':r.facts+(f.model_copy(update={'sample_context':'UNKNOWN'}),)})),'TTL_RULE_NOT_APPLICABLE')
    def test_change_threshold_zero_uncomparable(self):
        for a,b,unit,reason in [('10','13','mmol/L','SIGNIFICANT_METRIC_CHANGE'),('0','1','mmol/L','CHANGE_UNDEFINED'),('10','13','mg/dL','CHANGE_NOT_COMPARABLE')]:
            r=request();fs=(fact('GLUCOSE',a,unit,effective_time=NOW-timedelta(hours=2)),fact('GLUCOSE',b,unit,effective_time=NOW-timedelta(hours=1)))
            self.assertReason(evaluate(r.model_copy(update={'facts':r.facts+fs})),reason)
    def test_seed_counts_flags_and_policy_preservation(self):
        self.assertEqual([len(PACK[k]) for k in ('red_flag_rules','special_population_gates','dssi_rules','freshness_rules')],[20,5,30,5])
        for group in ('red_flag_rules','special_population_gates','dssi_rules','nutrient_ul_bounds','freshness_rules','action_evidence_preconditions'):
            self.assertTrue(all(x['enabled'] is False and x['environment_scope']==SCOPE and x['approval_status']=='SYNTHETIC_TEST_FIXTURE' for x in PACK[group]))
        self.assertTrue(all(x['enabled'] is False and x['approval_status']=='PROPOSED' for x in json.loads((SS/'policy_candidates.json').read_text(encoding='utf-8'))['candidate_policies']))
    def test_json_schema_single_source(self):
        self.assertEqual(c.export_json_schema(),json.loads((SS/'core_contracts.schema.json').read_text(encoding='utf-8')))
    def test_sql_guards_static_only(self):
        text=(SS/'core_contracts.sql').read_text(encoding='utf-8')
        for table in ['m08_rule_releases','m08_rule_registry','m08_red_flag_rules','m08_special_population_gates','m08_dssi_rules','m08_nutrient_ul_bounds','m08_action_evidence_preconditions','m08_eval_receipts']:
            self.assertIn('CREATE TABLE fm_v14.'+table,text);self.assertIn('ALTER TABLE fm_v14.'+table+' FORCE ROW LEVEL SECURITY',text)
        self.assertNotIn('GRANT INSERT ON fm_v14.m08_rule_registry TO fm_v14_m04',text)
    def test_review_qualified_roles_version_coi_and_independence(self):
        review=c.M08ReviewAttestation(professional_review_decision_ref='SYNTHETIC-REVIEW',review_work_item_ref='SYNTHETIC-WORK',
          reviewer_actor_ref=c.ActorRef(value='PEDIATRIC-REVIEWER'),technical_verifier_actor_ref=c.ActorRef(value='INDEPENDENT-TECHNICAL'),
          roles=('PEDIATRIC_PHYSICIAN','REGISTERED_DIETITIAN'),qualification_refs=('SYNTHETIC-LICENSE',),
          allowed_action_codes=('NUTRITION_PLAN',),jurisdiction='CN',plan_version_ref=P,
          rule_release_ref=PACK['release_ref'],rule_manifest_sha256=PACK['manifest_sha256'],evidence_input_sha256='a'*64,
          decision='APPROVED',coi_clear=True,valid_until=NOW+timedelta(hours=1))
        kw=dict(required_roles=('PEDIATRIC_PHYSICIAN','REGISTERED_DIETITIAN'),reviews=(review,),verified_decision_refs=('SYNTHETIC-REVIEW',),
          plan_version_ref=P,rule_release_ref=PACK['release_ref'],rule_manifest_sha256=PACK['manifest_sha256'],evidence_input_sha256='a'*64,
          action_code='NUTRITION_PLAN',jurisdiction='CN',at=NOW)
        self.assertTrue(c.m08_review_roles_satisfied(**kw))
        for change in [dict(roles=('LICENSED_PHYSICIAN',)),dict(plan_version_ref=S),dict(coi_clear=False),dict(valid_until=NOW),
                       dict(evidence_input_sha256='b'*64),dict(reviewer_actor_ref=review.technical_verifier_actor_ref),dict(decision='REFERRED')]:
            with self.subTest(change=change):self.assertFalse(c.m08_review_roles_satisfied(**{**kw,'reviews':(review.model_copy(update=change),)}))
        self.assertFalse(c.m08_review_roles_satisfied(**{**kw,'verified_decision_refs':()}))
    def test_no_empty_supplement_or_missing_ul_totals(self):
        self.assertReason(evaluate(request(action_code='SUPPLEMENT_START')),'INTERVENTION_ITEMS_MISSING')
        self.assertReason(evaluate(request(action_code='SUPPLEMENT_START',exposures=(exposure('CALCIUM'),))),'EXPOSURE_UL_TOTAL_MISSING')

# Every fixture rule receives a separately named negative test for traceability.
def red_test(rule):
    def run(self):
        out=evaluate(request(safety_signals=(c.M08SafetySignal(signal_code=rule['signal_code'],source_report_ref='SYNTHETIC'),)))
        self.assertEqual(out.status,'EMERGENCY_REDIRECT');self.assertIn(rule['rule_id'],{m.rule_id for m in out.matches})
    return run
def dssi_test(rule):
    def run(self):
        out=evaluate(request(medications=(med(rule['drug_name']),),exposures=(exposure(rule['ingredient_code']),)))
        self.assertNotEqual(out.status,'PASS');self.assertIn(rule['rule_id'],{m.rule_id for m in out.matches})
    return run
def adr_test(code):
    def run(self):
        out=evaluate(request(safety_signals=(c.M08SafetySignal(signal_code=code,source_report_ref='SYNTHETIC',new_after_intervention=True),)))
        self.assertReason(out,'SUSPECTED_ADR_HOLD');self.assertTrue(out.suspend_item_refs)
    return run
def ul_test(rule):
    def run(self):
        self.assertReason(evaluate(request(nutrient_intakes=(intake(rule['nutrient_code'],str(Decimal(rule['ul_value'])+1)),))),'UL_EXCEEDED')
    return run
def population_test(rule):
    def run(self):
        for action in rule['forbidden_actions']:
            r=request(action_features=(action,))
            tag=rule['population_tag']
            if tag=='CHILD_ADOLESCENT':r=replace_fact(r,'DOB','2010-01-01')
            elif tag=='PERINATAL':r=replace_fact(r,'LACTATING','true')
            elif tag=='COMPLEX_CHRONIC':r=replace_fact(r,'CHRONIC_COUNT','2','count')
            elif tag=='POLYPHARMACY':r=r.model_copy(update={'medications':tuple(med(n) for n in list(PACK['drug_dictionary'])[:5])})
            else:r=replace_fact(r,'SEVERE_LIVER_DISEASE','true')
            with self.subTest(action=action):self.assertEqual(evaluate(r).status,'BLOCK_CONTRAINDICATED')
    return run
for rule in PACK['red_flag_rules']:setattr(M08Safety,'test_'+rule['rule_id'].replace('-','_'),red_test(rule))
for rule in PACK['dssi_rules']:setattr(M08Safety,'test_'+rule['rule_id'].replace('-','_'),dssi_test(rule))
for code in ADR_CODES:setattr(M08Safety,'test_ADR_'+code,adr_test(code))
for rule in PACK['special_population_gates']:setattr(M08Safety,'test_'+rule['rule_id'].replace('-','_'),population_test(rule))
for rule in PACK['nutrient_ul_bounds']:
    if rule['ul_value']:setattr(M08Safety,'test_'+rule['rule_id'].replace('-','_'),ul_test(rule))
if __name__=='__main__':unittest.main(verbosity=2)
