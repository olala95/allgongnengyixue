"""Synthetic contract/reference tests. No PG16 or real MILP/CP-SAT execution."""
from pathlib import Path
import sys,unittest
from datetime import datetime,timedelta,timezone
from uuid import UUID
from decimal import Decimal
B=Path(__file__).resolve().parents[1];sys.path.insert(0,str(B.parents[1]/'00_权威合同_SingleSource'))
import core_schemas as c
import m07_m09_m11_m17_reference as r
U=lambda n:UUID(int=n)
NOW=datetime(2026,11,2,8,tzinfo=timezone.utc);LATER=NOW+timedelta(hours=12);H='a'*64

def food():
    return c.M07FoodNutritionCatalog(catalog_release_ref='SYN_CAT',food_code='SYN_FOOD_A',food_version=1,food_name='合成食材A',food_state='RAW',edible_fraction='0.8',nutrients=(c.M07NutrientPer100g(nutrient_code='ENERGY',unit='kcal',amount='100',data_state='ESTIMATED',source_ref='SYN_SOURCE'),),fodmap_level='UNKNOWN',source_ref='SYN_SOURCE',source_version_ref='SYN_V1')
def candidate():
    f=food();p=c.M07CookingProfile(cooking_profile_ref='SYN_BOIL',catalog_release_ref='SYN_CAT',food_code=f.food_code,food_version=1,method_code='BOIL',yield_cooked_over_raw_edible='0.5',retentions=(c.M07RetentionFactor(nutrient_code='ENERGY',rho_cook='1',source_ref='SYN_SOURCE'),),source_ref='SYN_SOURCE')
    return c.M09FoodCandidate(candidate_ref='CAN1',food=f,cooking_profile=p,batch_ref='SYN_BATCH',available_from=NOW-timedelta(days=1),expires_at=NOW+timedelta(days=2),available_raw_edible_g='100',gram_step=5,max_raw_edible_g_per_slot=20,price_per_raw_edible_kg_minor=1000,quality_release_ref='SYN_QUALITY')
def request(**kw):
    s=c.M09ContainerSlot(slot_ref='S1',meal_ref='LUNCH',day_index=1,container_ref='C1',row=1,column=1,fill_basis='RAW_EDIBLE_G',min_fill_g='10',max_fill_g='10',production_at=NOW,consume_by=LATER)
    fields=dict(request_ref=U(10),tenant_id=U(1),subject_person_id=U(2),task_plan_version_ref='M04_DRAFT',candidate_plan_ref='DRAFT_CANDIDATE',m07_target_receipt_ref=U(11),m08_rule_eval_receipt_ref='M08_SYN',safety_constraint_sha256=H,input_fact_version_refs=(U(3),),catalog_release_ref='SYN_CAT',constraints=(c.M09NutrientConstraint(constraint_id='ENERGY_HARD',nutrient_code='ENERGY',unit='kcal',day_index=1,lower='10',upper='10',preferred_value='10',owner='M07',source_receipt_ref='SYN_M07'),),slots=(s,),container_layouts=(c.M09ContainerLayout(container_ref='C1',layout_code='MEAL_STRUCTURE',rows=1,columns=1),),candidates=(candidate(),),budget_minor=20,currency='CNY',objective_policy_ref='SYN_OBJECTIVE',backend='EXHAUSTIVE_SYNTHETIC_ONLY',require_iis=False,solver_profile_ref='SYN_ENUM',as_of=NOW,authorization_epoch=1,dependency_valid_until=LATER)
    fields.update(kw);return c.SolverRequest(**fields)
def plan_fixture():
    sections=tuple(c.M11DomainSection(domain_code=d,applicability='IN_SCOPE' if d=='NUTRITION' else 'NOT_APPLICABLE',capability_contract_ref='SYN_DOMAIN_POLICY',action_refs=('NUTRITION_ACTION',) if d=='NUTRITION' else (),reason_code=None if d=='NUTRITION' else 'NOT_REQUESTED') for d in c.HEALTH_DOMAINS)
    p=c.HealthPlanVersion(tenant_id=U(1),subject_person_id=U(2),plan_id=U(20),plan_version_ref=U(21),version_no=1,goal_version_ref=U(22),source_task_plan_version_ref='M04_DRAFT',content_sha256=H,dependency_sha256=H,plan_content_snapshot_ref='SYN_PLAN_CONTENT',dependency_snapshot_ref='SYN_DEPENDENCIES',input_fact_version_refs=(U(3),),rule_release_refs=('M08_SYN',),domain_sections=sections,created_at=NOW)
    t=c.TechVerificationReceipt(receipt_ref=U(30),tenant_id=U(1),subject_person_id=U(2),plan_version_ref=p.plan_version_ref,plan_content_sha256=H,dependency_sha256=H,authorization_epoch=1,verifier_actor_ref=c.ActorRef(value='TECH'),planner_actor_ref=c.ActorRef(value='PLANNER'),implementation_release_ref='SYN_TECH_V1',independent_validation_evidence_ref='SYN_RECOMPUTE',domain_coverage=('NUTRITION',),m08_rule_eval_receipt_ref='M08_SYN',assertions=tuple(c.M17TechAssertion(assertion_code=a,status='PASS',policy_release_ref='SYN_POLICY') for a in c.M17_REQUIRED_ASSERTIONS),status='PASS',verified_at=NOW,valid_until=LATER)
    d=c.ProfessionalReviewDecision(decision_ref=U(40),tenant_id=U(1),subject_person_id=U(2),work_item_ref=U(41),decision_version=1,plan_version_ref=p.plan_version_ref,plan_content_sha256=H,dependency_sha256=H,authorization_epoch=1,tech_verification_receipt_ref=t.receipt_ref,reviewer_actor_ref=c.ActorRef(value='PROFESSIONAL'),qualified_roles=('REGISTERED_DIETITIAN',),domain_scope=('NUTRITION',),action_scope_codes=('NUTRITION_ACTION',),credential_verification_ref='SYN_CREDENTIAL',jurisdiction='SYN_JURISDICTION',coi_clear=True,decision='APPROVED',decided_at=NOW,valid_until=LATER)
    u=c.M11UserConfirmation(confirmation_ref=U(50),plan_version_ref=p.plan_version_ref,plan_content_sha256=H,dependency_sha256=H,professional_approval_set_sha256=r.digest([str(d.decision_ref)]),approved_decision_refs=(d.decision_ref,),subject_ref=c.SubjectRef(value='SYN_SUBJECT'),actor_ref=c.ActorRef(value='USER'),signer_kind='SUBJECT',authorization_epoch=1,confirmed_at=NOW,valid_until=LATER)
    ctx=dict(current_epoch=1,current_dependency_sha256=H,current_state='WAIT_USER_CONFIRMATION',verified_review_refs={d.decision_ref},verified_tech_ref=t.receipt_ref,verified_confirmation_ref=u.confirmation_ref,qualified_roles_current={'REGISTERED_DIETITIAN'},required_roles={'REGISTERED_DIETITIAN'},current_guard_valid=True,all_dependencies_current=True,no_safety_hold=True,coi_and_credential_checks_current=True,current_m08_pass_and_binding=True,as_of=NOW)
    return p,t,d,u,ctx

class CalculatorTests(unittest.TestCase):
    def calc(self,op,data):return r.derived_scalar(op,data,applicability_verified=True)
    def test_bmi_golden(self):self.assertEqual(self.calc('BMI',{'weight_kg':'70','height_m':'1.75'})['value'],'22.857142857143')
    def test_homa_golden(self):self.assertEqual(self.calc('HOMA1_IR',{'glucose_mmol_L':'5','insulin_uIU_mL':'10','fasting_confirmed':'true','same_sampling_context':'true','exogenous_insulin':'false'})['value'],'2.222222222222')
    def test_rmr_golden(self):self.assertEqual(self.calc('RMR_MIFFLIN_1990_SIMPLIFIED',{'weight_kg':'70','height_cm':'175','age_years':'40','equation_sex_parameter':'MALE'})['value'],'1598.75')
    def test_no_released_applicability(self):self.assertEqual(r.derived_scalar('BMI',{})['status'],'WAIT_RULE')
    def test_zero_ratio_not_zero_value(self):self.assertEqual(self.calc('METABOLITE_RATIO',{'numerator_or_new':'5','denominator_or_old':'0','comparable':'true'})['status'],'WAIT_INPUT')
    def test_noncomparable_ratio(self):self.assertEqual(self.calc('METABOLITE_RATIO',{'numerator_or_new':'5','denominator_or_old':'2','comparable':'false'})['status'],'WAIT_INPUT')
    def test_tdee(self):self.assertEqual(self.calc('TDEE',{'rmr_kcal_day':'1500','released_activity_factor':'1.2'})['value'],'1800')
    def test_float_rejected(self):
        with self.assertRaises(ValueError):self.calc('BMI',{'weight_kg':70.0,'height_m':'1.75'})
    def test_retention_and_yield_once(self):
        x=candidate();n=r.cook_nutrients(x.food,x.cooking_profile,'100');self.assertEqual(n['cooked'],50);self.assertEqual(n['gross'],125);self.assertEqual(n['nutrients']['ENERGY'][0],100)
    def test_yield_above_one_allowed(self):
        x=candidate();p=x.cooking_profile.model_copy(update={'yield_cooked_over_raw_edible':'2.5'});self.assertEqual(r.cook_nutrients(x.food,p,'100')['cooked'],250)
    def test_missing_retention_is_not_one(self):
        x=candidate()
        with self.assertRaisesRegex(ValueError,'WAIT_INPUT'):r.cook_nutrients(x.food,x.cooking_profile.model_copy(update={'retentions':()}),'100')
    def test_retention_above_one_rejected(self):
        with self.assertRaises(ValueError):c.M07RetentionFactor(nutrient_code='ENERGY',rho_cook='1.1',source_ref='SYN')
    def test_egfr_adult_vector(self):
        v=self.calc('EGFR_CKD_EPI_2021_CR',dict(age_years='40',scr_mg_dL='1',equation_sex_parameter='MALE',idms_traceable='true',steady_state='true',pregnant='false'));self.assertEqual(v['status'],'PASS');self.assertTrue(Decimal('97')<Decimal(v['value'])<Decimal('98'))
    def test_egfr_child_not_applicable(self):
        self.assertEqual(self.calc('EGFR_CKD_EPI_2021_CR',dict(age_years='17',scr_mg_dL='1',equation_sex_parameter='MALE',idms_traceable='true',steady_state='true',pregnant='false'))['status'],'NOT_APPLICABLE')
    def test_egfr_nonsteady_not_applicable(self):
        self.assertEqual(self.calc('EGFR_CKD_EPI_2021_CR',dict(age_years='40',scr_mg_dL='1',equation_sex_parameter='MALE',idms_traceable='true',steady_state='false',pregnant='false'))['status'],'NOT_APPLICABLE')
    def test_egfr_pregnant_not_applicable(self):
        self.assertEqual(self.calc('EGFR_CKD_EPI_2021_CR',dict(age_years='40',scr_mg_dL='1',equation_sex_parameter='FEMALE',idms_traceable='true',steady_state='true',pregnant='true'))['status'],'NOT_APPLICABLE')
    def test_change_rate_negative(self):self.assertEqual(self.calc('CHANGE_RATE',{'numerator_or_new':'8','denominator_or_old':'10','comparable':'true'})['value'],'-0.2')
    def test_female_rmr_vector(self):self.assertEqual(self.calc('RMR_MIFFLIN_1990_SIMPLIFIED',dict(weight_kg='70',height_cm='175',age_years='40',equation_sex_parameter='FEMALE'))['value'],'1432.75')
    def test_nonfinite_input(self):
        with self.assertRaises(ValueError):self.calc('BMI',dict(weight_kg='NaN',height_m='1.75'))
    def test_no_automatic_nutrient_policy(self):self.assertEqual(self.calc('DAILY_NUTRIENT_BOUNDS',{})['status'],'WAIT_RULE')

class SolverTests(unittest.TestCase):
    def test_complete_synthetic_positive(self):
        q=request();s=r.solve_synthetic(q,synthetic_switch=True);self.assertEqual(s.status,'OPTIMAL_CANDIDATE');self.assertEqual(r.independent_recalculate(q,s,authoritative_candidates=q.candidates).status,'RECALCULATED_FEASIBLE')
    def test_switch_off(self):self.assertEqual(r.solve_synthetic(request()).status,'WAIT_EXTENSION')
    def test_no_real_backend_claim(self):self.assertEqual(r.solve_synthetic(request(backend='MILP',require_iis=True),synthetic_switch=True).status,'WAIT_EXTENSION')
    def test_enumeration_cap_is_unknown(self):
        s=r.solve_synthetic(request(),synthetic_switch=True,max_states=1);self.assertEqual(s.status,'UNKNOWN');self.assertIsNone(s.infeasibility_certificate)
    def test_blacklist_infeasible_not_iis(self):
        s=r.solve_synthetic(request(forbidden_food_codes=('SYN_FOOD_A',)),synthetic_switch=True);self.assertEqual(s.status,'INFEASIBLE');self.assertEqual(s.infeasibility_certificate.certificate_type,'EXHAUSTIVE_SYNTHETIC_CERTIFICATE')
    def test_cpsat_cannot_promise_iis(self):
        with self.assertRaises(ValueError):request(backend='CP_SAT',require_iis=True)
    def test_unreserved_total_intake_not_solver_bound(self):
        q=request();data=dict(q.constraints[0]);data['intake_basis']='TOTAL_INTAKE'
        with self.assertRaises(ValueError):c.M09NutrientConstraint(**data)
    def test_four_compartments_explicit(self):
        with self.assertRaises(ValueError):request(container_layouts=(c.M09ContainerLayout(container_ref='C1',layout_code='TWO_BY_TWO',rows=2,columns=2),))
    def test_meal_share_rechecked(self):
        m=c.M09MealShareConstraint(constraint_id='LUNCH_SHARE',day_index=1,meal_ref='LUNCH',nutrient_code='ENERGY',unit='kcal',lower_fraction='0.3',upper_fraction='0.5',policy_receipt_ref='SYN_RATIO');s=r.solve_synthetic(request(meal_share_constraints=(m,)),synthetic_switch=True);self.assertEqual(s.status,'INFEASIBLE')
    def test_budget_never_relaxed(self):self.assertEqual(r.solve_synthetic(request(budget_minor=9),synthetic_switch=True).status,'INFEASIBLE')
    def test_batch_quantity_never_relaxed(self):
        x=candidate().model_copy(update={'available_raw_edible_g':'5'});self.assertEqual(r.solve_synthetic(request(candidates=(x,)),synthetic_switch=True).status,'INFEASIBLE')
    def test_expiry_exclusive(self):
        x=candidate().model_copy(update={'expires_at':LATER});self.assertEqual(r.solve_synthetic(request(candidates=(x,)),synthetic_switch=True).status,'INFEASIBLE')
    def test_allergen_block(self):
        x=candidate();x=x.model_copy(update={'food':x.food.model_copy(update={'allergen_codes':('NUT',)})});self.assertEqual(r.solve_synthetic(request(candidates=(x,),forbidden_allergen_codes=('NUT',)),synthetic_switch=True).status,'INFEASIBLE')
    def test_robust_nutrient_bounds(self):
        x=candidate();n=x.food.nutrients[0].model_copy(update={'lower_estimate':'90','upper_estimate':'110'});x=x.model_copy(update={'food':x.food.model_copy(update={'nutrients':(n,)})});self.assertEqual(r.solve_synthetic(request(candidates=(x,)),synthetic_switch=True).status,'INFEASIBLE')
    def test_forged_totals_fail(self):
        q=request();s=r.solve_synthetic(q,synthetic_switch=True).model_copy(update={'nutrient_totals':(c.M09NutrientTotal(day_index=1,nutrient_code='ENERGY',unit='kcal',amount='999'),)})
        with self.assertRaisesRegex(ValueError,'RECALCULATION'):r.independent_recalculate(q,s,authoritative_candidates=q.candidates)
    def test_forged_hash_fail(self):
        q=request();s=r.solve_synthetic(q,synthetic_switch=True).model_copy(update={'solution_sha256':'b'*64})
        with self.assertRaisesRegex(ValueError,'HASH'):r.independent_recalculate(q,s,authoritative_candidates=q.candidates)
    def test_tampered_catalog_fail(self):
        q=request();s=r.solve_synthetic(q,synthetic_switch=True);x=candidate();x=x.model_copy(update={'food':x.food.model_copy(update={'edible_fraction':'1'})})
        with self.assertRaisesRegex(ValueError,'TAMPERED'):r.independent_recalculate(q,s,authoritative_candidates=(x,))
    def test_render_positive(self):
        q=request();s=r.solve_synthetic(q,synthetic_switch=True);m=r.protected_render_manifest(s,{'SODIUM_MG':'1000'});self.assertEqual(r.verify_cooking_text(m,r.trusted_cooking_text(m)),r.digest(m))

class PlanTests(unittest.TestCase):
    def test_positive_same_version(self):
        p,t,d,u,k=plan_fixture();self.assertTrue(r.activation_guard(p,t,[d],u,**k)[0])
    def test_eight_domains_required(self):
        p,*_=plan_fixture();data=dict(p);data['domain_sections']=p.domain_sections[:1]
        with self.assertRaises(ValueError):c.HealthPlanVersion(**data)
    def test_guardian_evidence_required(self):
        *_,u,k=plan_fixture();data=dict(u);data['signer_kind']='LEGAL_REPRESENTATIVE'
        with self.assertRaises(ValueError):c.M11UserConfirmation(**data)
    def test_modified_approval_requires_amendment(self):
        _,_,d,_,_=plan_fixture();data=dict(d);data['decision']='MODIFIED_AND_APPROVED'
        with self.assertRaises(ValueError):c.ProfessionalReviewDecision(**data)
    def test_same_actor_tech_denied(self):
        _,t,_,_,_=plan_fixture();data=dict(t);data['verifier_actor_ref']=t.planner_actor_ref
        with self.assertRaises(ValueError):c.TechVerificationReceipt(**data)
    def test_role_conjunction(self):
        p,t,d,u,k=plan_fixture();k['required_roles']={'REGISTERED_DIETITIAN','PHYSICIAN'};self.assertFalse(r.activation_guard(p,t,[d],u,**k)[0])
    def test_duplicate_decision_denied(self):
        p,t,d,u,k=plan_fixture();self.assertFalse(r.activation_guard(p,t,[d,d],u,**k)[0])
    def test_closed_work_item_cannot_activate(self):
        with self.assertRaises(ValueError):r.assert_state_edge('DRAFT','ACTIVE')
    def test_hold_cannot_reactivate_directly(self):
        with self.assertRaises(ValueError):r.assert_state_edge('SAFETY_HOLD','ACTIVE')
    def test_payment_not_in_confirmation(self):
        *_,u,k=plan_fixture();data=dict(u);data['paid']=True
        with self.assertRaises(ValueError):c.M11UserConfirmation(**data)
    def test_missing_mandatory_assertion(self):
        _,t,_,_,_=plan_fixture();data=dict(t);data['assertions']=t.assertions[:1]
        with self.assertRaises(ValueError):c.TechVerificationReceipt(**data)
    def test_action_scope_blocks_activation(self):
        p,t,d,u,k=plan_fixture();d=d.model_copy(update={'action_scope_codes':('OTHER_ACTION',)});self.assertFalse(r.activation_guard(p,t,[d],u,**k)[0])
    def test_missing_meal_recalculation_blocks(self):
        p,t,d,u,k=plan_fixture();p=p.model_copy(update={'solver_solution_ref':U(88)});self.assertFalse(r.activation_guard(p,t,[d],u,**k)[0])
    def test_sql_guards_present(self):
        sql=(B.parents[1]/'00_权威合同_SingleSource/core_contracts.sql').read_text(encoding='utf-8')
        for token in ['M11_AUTHORIZATION_EPOCH_CHANGED','M11_EIGHT_DOMAIN_MANIFEST_REQUIRED','M17_PROFESSIONAL_INDEPENDENCE','M11_PROFESSIONAL_APPROVAL_NOT_CURRENT','a.transaction_id=pg_current_xact_id()','e.production_usable','M11_M08_CURRENT_RELEASE_REQUIRED']:self.assertIn(token,sql)

def guard_case(field,value):
    def test(self):
        p,t,d,u,k=plan_fixture();k[field]=value;self.assertFalse(r.activation_guard(p,t,[d],u,**k)[0])
    return test
for key,val in [('current_epoch',2),('current_dependency_sha256','b'*64),('current_state','ACTIVE'),('current_guard_valid',False),('all_dependencies_current',False),('no_safety_hold',False),('coi_and_credential_checks_current',False),('current_m08_pass_and_binding',False),('qualified_roles_current',set()),('verified_review_refs',set()),('verified_tech_ref',U(999)),('verified_confirmation_ref',U(999))]:setattr(PlanTests,'test_activation_blocks_'+key,guard_case(key,val))
def receipt_case(which,field,value):
    def test(self):
        p,t,d,u,k=plan_fixture();objects=[t,d,u];objects[which]=objects[which].model_copy(update={field:value});self.assertFalse(r.activation_guard(p,objects[0],[objects[1]],objects[2],**k)[0])
    return test
for which,field,value in [(0,'plan_version_ref',U(999)),(0,'valid_until',NOW),(0,'status','FAIL'),(0,'subject_person_id',U(999)),(1,'plan_version_ref',U(999)),(1,'valid_until',NOW),(1,'authorization_epoch',2),(1,'coi_clear',False),(1,'reviewer_actor_ref',c.ActorRef(value='TECH')),(1,'decision','MODIFIED_AND_APPROVED'),(1,'decision','RETURNED'),(1,'decision','REJECTED'),(1,'decision','CLINICAL_REFERRAL'),(2,'plan_version_ref',U(999)),(2,'valid_until',NOW),(2,'professional_approval_set_sha256','b'*64),(2,'approved_decision_refs',(U(999),)),(2,'authorization_epoch',2)]:setattr(PlanTests,f'test_receipt_{which}_{field}_{str(value)[:12]}',receipt_case(which,field,value))
def production_case(field):
    def test(self):
        fields=dict(plan_active=True,plan_version_matches=True,bom_matches_solution=True,entitlement_valid=True,reservation_valid=True,quality_current=True,expiry_valid=True,current_epoch_matches=True,no_safety_hold=True);self.assertTrue(r.production_guard(**fields));fields[field]=False;self.assertFalse(r.production_guard(**fields))
    return test
for field in ['plan_active','plan_version_matches','bom_matches_solution','entitlement_valid','reservation_valid','quality_current','expiry_valid','current_epoch_matches','no_safety_hold']:setattr(PlanTests,'test_k1_blocks_'+field,production_case(field))
def render_case(old,new):
    def test(self):
        s=r.solve_synthetic(request(),synthetic_switch=True);m=r.protected_render_manifest(s,{'SODIUM_MG':'1000'});text=r.trusted_cooking_text(m);changed=text.replace(old,new) if old else text+new
        with self.assertRaisesRegex(ValueError,'POST_RENDER'):r.verify_cooking_text(m,changed)
    return test
for name,old,new in [('food','SYN_FOOD_A','SYN_FOOD_B'),('raw','生可食克数=10','生可食克数=15'),('cooked','熟可食克数=5','熟可食克数=9'),('limit','1000','9999'),('extra','','\n另加一勺盐')]:setattr(SolverTests,'test_render_tamper_'+name,render_case(old,new))


class M17ReceiptConstraintTests(unittest.TestCase):
    def work_item(self, **overrides):
        data=dict(work_item_ref=U(60),tenant_id=U(1),subject_person_id=U(2),
                  plan_version_ref=U(21),tech_verification_receipt_ref=U(30),
                  state='QUEUED',work_item_version=1,required_roles=('REGISTERED_DIETITIAN',),
                  domain_scope=('NUTRITION',),requesting_organization_ref='SYN_ORG')
        data.update(overrides)
        return c.ReviewWorkItem(**data)

    def test_receipt_requires_nonempty_domain_coverage(self):
        _,t,_,_,_=plan_fixture()
        with self.assertRaises(ValueError):
            c.TechVerificationReceipt(**{**dict(t),'domain_coverage':()})

    def test_receipt_rejects_duplicate_domain_coverage(self):
        _,t,_,_,_=plan_fixture()
        with self.assertRaises(ValueError):
            c.TechVerificationReceipt(**{**dict(t),'domain_coverage':('NUTRITION','NUTRITION')})

    def test_receipt_rejects_empty_failure_blocking_path(self):
        _,t,_,_,_=plan_fixture()
        assertions=list(t.assertions)
        with self.assertRaises(ValueError):
            assertions[0]=c.M17TechAssertion(assertion_code='VERIFIER_IDENTITY',status='FAIL',
                blocking_path='',policy_release_ref='SYN_POLICY')
            c.TechVerificationReceipt(**{**dict(t),'assertions':tuple(assertions),'status':'FAIL'})

    def test_work_item_tech_status_is_fixed_pass(self):
        self.assertEqual(self.work_item().tech_status,'PASS')
        with self.assertRaises(ValueError):
            self.work_item(tech_status='FAIL')

    def test_assigned_work_item_requires_actor_and_credential(self):
        with self.assertRaises(ValueError):
            self.work_item(state='ASSIGNED')
        item=self.work_item(state='ASSIGNED',assigned_actor_ref=c.ActorRef(value='SYN_REVIEWER'),
                            credential_verification_ref='SYN_CREDENTIAL')
        self.assertEqual(item.state,'ASSIGNED')

    def test_assignment_identity_fields_must_be_paired(self):
        with self.assertRaises(ValueError):
            self.work_item(state='CLOSED',assigned_actor_ref=c.ActorRef(value='SYN_REVIEWER'))

    def test_generated_schema_and_python_agree_on_assignment_pairs(self):
        import json
        from jsonschema import Draft202012Validator
        schema=c.export_json_schema()
        validator=Draft202012Validator({'$ref':'#/$defs/ReviewWorkItem','$defs':schema['$defs']})
        base=self.work_item().model_dump(mode='json')
        states=('QUEUED','ASSIGNED','IN_REVIEW','WAITING_FOR_INFO','PAUSED','CLOSED','CANCELLED')
        pairs=((None,None),(None,'SYN_CREDENTIAL'),({'kind':'ACTOR','value':'SYN_REVIEWER'},None),
               ({'kind':'ACTOR','value':'SYN_REVIEWER'},'SYN_CREDENTIAL'))
        for state in states:
            for actor,credential in pairs:
                payload={**base,'state':state,'assigned_actor_ref':actor,'credential_verification_ref':credential}
                expected=(actor is not None)==(credential is not None)
                expected=expected and (state not in ('ASSIGNED','IN_REVIEW','WAITING_FOR_INFO','PAUSED') or actor is not None)
                with self.subTest(state=state,actor=actor,credential=credential):
                    self.assertEqual(validator.is_valid(payload),expected)
                    if expected:
                        c.ReviewWorkItem.model_validate_json(json.dumps(payload))
                    else:
                        with self.assertRaises(ValueError):
                            c.ReviewWorkItem.model_validate_json(json.dumps(payload))

    def test_work_item_rejects_invalid_role_reference(self):
        with self.assertRaises(ValueError):
            self.work_item(required_roles=('ROLE WITH SPACE',))

    def test_work_item_rejects_duplicate_roles_and_domains(self):
        with self.assertRaises(ValueError):
            self.work_item(required_roles=('ROLE_A','ROLE_A'))
        with self.assertRaises(ValueError):
            self.work_item(domain_scope=('NUTRITION','NUTRITION'))

if __name__=='__main__':unittest.main()
