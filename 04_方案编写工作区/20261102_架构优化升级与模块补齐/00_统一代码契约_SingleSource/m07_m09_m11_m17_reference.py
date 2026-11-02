"""Bounded synthetic contracts only; no production calculator/solver/workflow service.

The exhaustive fixture is not MILP or CP-SAT. Authentication, current source reads,
independent verifier deployment, DB transactions and signatures require real Ports.
"""
from decimal import Decimal,localcontext,ROUND_HALF_EVEN,ROUND_CEILING
from itertools import product
from uuid import uuid5,NAMESPACE_URL
import hashlib,json
import core_schemas as c

PLAN_EDGES={
 'DRAFT':{'TECH_VERIFYING','CANCELLED'},'TECH_VERIFYING':{'WAIT_PROFESSIONAL','TECH_FAILED','SAFETY_HOLD','CANCELLED'},
 'WAIT_PROFESSIONAL':{'WAIT_USER_CONFIRMATION','REVISION_REQUIRED','RETURNED','REJECTED','CLINICAL_REFERRAL','SAFETY_HOLD','CANCELLED'},
 'WAIT_USER_CONFIRMATION':{'ACTIVE','SAFETY_HOLD','CANCELLED','SUPERSEDED'},
 'ACTIVE':{'SAFETY_HOLD','SUPERSEDED','COMPLETED','CANCELLED'},
 'SAFETY_HOLD':{'TECH_VERIFYING','CLINICAL_REFERRAL','CANCELLED','SUPERSEDED'},
 'TECH_FAILED':set(),'REVISION_REQUIRED':set(),'RETURNED':set(),'REJECTED':set(),'CLINICAL_REFERRAL':set(),
 'SUPERSEDED':set(),'COMPLETED':set(),'CANCELLED':set(),
}
REVIEW_EDGES={'QUEUED':{'ASSIGNED','CANCELLED'},'ASSIGNED':{'IN_REVIEW','QUEUED','CANCELLED'},
 'IN_REVIEW':{'WAITING_FOR_INFO','PAUSED','CLOSED','CANCELLED'},'WAITING_FOR_INFO':{'IN_REVIEW','CANCELLED'},
 'PAUSED':{'IN_REVIEW','CANCELLED'},'CLOSED':set(),'CANCELLED':set()}
def assert_state_edge(old,new,kind='PLAN'):
    if new not in (PLAN_EDGES if kind=='PLAN' else REVIEW_EDGES).get(old,set()):raise ValueError('ILLEGAL_STATE_EDGE')
def digest(x):
    return hashlib.sha256(json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()
def uid(x):return uuid5(NAMESPACE_URL,'fm-v14/nutrition-plan-fixture/'+x)
def fmt(x,up=False):
    with localcontext() as dc:
        dc.prec=80
        return format(Decimal(x).quantize(Decimal('0.000000000001'),rounding=ROUND_CEILING if up else ROUND_HALF_EVEN),'f').rstrip('0').rstrip('.') or '0'

def derived_scalar(operator,inputs,*,applicability_verified=False):
    """Exact-decimal arithmetic fixture. Values require authenticated M02 inputs."""
    if not applicability_verified:return dict(status='WAIT_RULE',value=None,reason='M08_APPLICABILITY_REQUIRED')
    if any(isinstance(v,(float,bool)) for v in inputs.values()):raise ValueError('NO_FLOAT_AUTHORITY_VALUES')
    with localcontext() as dc:
        dc.prec=80;dc.rounding=ROUND_HALF_EVEN
        def d(key):
            v=Decimal(inputs[key])
            if not v.is_finite():raise ValueError('NONFINITE')
            return v
        if operator=='BMI':
            w,h=d('weight_kg'),d('height_m')
            if w<=0 or h<=0:raise ValueError('ANTHROPOMETRY')
            value=w/(h*h);unit='kg/m2'
        elif operator=='HOMA1_IR':
            if inputs.get('fasting_confirmed')!='true' or inputs.get('same_sampling_context')!='true' or inputs.get('exogenous_insulin')!='false':
                return dict(status='NOT_APPLICABLE',value=None,reason='FASTING_METHOD_OR_EXOGENOUS_INSULIN')
            g,i=d('glucose_mmol_L'),d('insulin_uIU_mL')
            if g<=0 or i<=0:raise ValueError('INVALID_FASTING_VALUES')
            value=g*i/Decimal('22.5');unit='index'
        elif operator=='RMR_MIFFLIN_1990_SIMPLIFIED':
            age,w,h=d('age_years'),d('weight_kg'),d('height_cm');sex=inputs.get('equation_sex_parameter')
            if age<18 or sex not in ('MALE','FEMALE') or w<=0 or h<=0:
                return dict(status='NOT_APPLICABLE',value=None,reason='ADULT_FORMULA_SCOPE')
            value=10*w+Decimal('6.25')*h-5*age+(5 if sex=='MALE' else -161);unit='kcal/day'
            if value<=0:raise ValueError('UNPHYSIOLOGICAL_FORMULA_INPUT')
        elif operator=='EGFR_CKD_EPI_2021_CR':
            age,scr=d('age_years'),d('scr_mg_dL');sex=inputs.get('equation_sex_parameter')
            if age<18 or scr<=0 or sex not in ('MALE','FEMALE') or inputs.get('idms_traceable')!='true' or inputs.get('steady_state')!='true' or inputs.get('pregnant')!='false':
                return dict(status='NOT_APPLICABLE',value=None,reason='EGFR_SCOPE_OR_ASSAY')
            k=Decimal('0.7') if sex=='FEMALE' else Decimal('0.9');a=Decimal('-0.241') if sex=='FEMALE' else Decimal('-0.302')
            ratio=scr/k
            value=Decimal(142)*(min(ratio,Decimal(1))**a)*(max(ratio,Decimal(1))**Decimal('-1.200'))*(Decimal('0.9938')**age)*(Decimal('1.012') if sex=='FEMALE' else 1)
            unit='mL/min/1.73m2'
        elif operator=='TDEE':
            rmr,pal=d('rmr_kcal_day'),d('released_activity_factor')
            if rmr<=0 or pal<=0:raise ValueError('MISSING_RELEASED_ACTIVITY_FACTOR')
            value=rmr*pal;unit='kcal/day'
        elif operator in ('CHANGE_RATE','METABOLITE_RATIO'):
            a,b=d('numerator_or_new'),d('denominator_or_old')
            if inputs.get('comparable')!='true':return dict(status='WAIT_INPUT',value=None,reason='NOT_COMPARABLE')
            if b==0:return dict(status='WAIT_INPUT',value=None,reason='ZERO_DENOMINATOR')
            value=(a-b)/abs(b) if operator=='CHANGE_RATE' else a/b;unit='dimensionless'
        else:return dict(status='WAIT_RULE',value=None,reason='UNKNOWN_OPERATOR')
        return dict(status='PASS',value=fmt(value),unit=unit,clinical_interpretation='REQUIRES_M08_OR_PROFESSIONAL_REVIEW')

def cook_nutrients(food,profile,raw_g):
    """Total retained amount, not per-100g concentration. Never multiply by yield twice."""
    if food.food_state!='RAW' or (food.food_code,food.food_version,food.catalog_release_ref)!=(profile.food_code,profile.food_version,profile.catalog_release_ref):raise ValueError('FOOD_PROFILE_BASIS_MISMATCH')
    if isinstance(raw_g,(float,bool)):raise ValueError('NO_FLOAT_GRAMS')
    with localcontext() as dc:
        dc.prec=80
        r=Decimal(raw_g)
        if not r.is_finite() or r<0:raise ValueError('INVALID_GRAMS')
        factors={x.nutrient_code:Decimal(x.rho_cook) for x in profile.retentions}
        amounts={}
        for n in food.nutrients:
            if n.amount is None or n.nutrient_code not in factors:raise ValueError('WAIT_INPUT_NUTRIENT_OR_RETENTION')
            f=r/100*factors[n.nutrient_code]
            amounts[n.nutrient_code]=(Decimal(n.amount)*f,n.unit,Decimal(n.lower_estimate or n.amount)*f,Decimal(n.upper_estimate or n.amount)*f)
        return dict(raw=r,cooked=r*Decimal(profile.yield_cooked_over_raw_edible),gross=r/Decimal(food.edible_fraction),nutrients=amounts)

def _check_lines(req,lines,authoritative_candidates):
    sources={(x.food.food_code,x.food.food_version,x.batch_ref,x.cooking_profile.cooking_profile_ref):x for x in authoritative_candidates}
    declared={(x.food.food_code,x.food.food_version,x.batch_ref,x.cooking_profile.cooking_profile_ref):x for x in req.candidates}
    if len(sources)!=len(authoritative_candidates):raise ValueError('DUPLICATE_AUTHORITATIVE_CANDIDATE')
    slots={s.slot_ref:s for s in req.slots};fills={s:Decimal(0) for s in slots};foodsets={s:set() for s in slots}
    inventory={};totals={};meal_totals={};cost=Decimal(0);seen=set();line_keys=set()
    with localcontext() as dc:
        dc.prec=80
        for line in lines:
            key=(line.food_code,line.food_version,line.batch_ref,line.cooking_profile_ref)
            if key not in sources or key not in declared:raise ValueError('UNDECLARED_FOOD_OR_BATCH')
            x=sources[key]
            if x.food!=declared[key].food or x.cooking_profile!=declared[key].cooking_profile:raise ValueError('CATALOG_OR_RETENTION_TAMPERED')
            if line.slot_ref not in slots or line.line_ref in seen or (line.slot_ref,key) in line_keys:raise ValueError('DUPLICATE_OR_UNKNOWN_LINE')
            seen.add(line.line_ref);line_keys.add((line.slot_ref,key));s=slots[line.slot_ref]
            if line.meal_ref!=s.meal_ref or line.day_index!=s.day_index:raise ValueError('WRONG_MEAL_OR_DAY')
            r=Decimal(line.raw_edible_g)
            if r<=0 or r%Decimal(x.gram_step)!=0 or r>x.max_raw_edible_g_per_slot:raise ValueError('GRAM_STEP_OR_LIMIT')
            if line.food_code in req.forbidden_food_codes or set(x.food.allergen_codes)&set(req.forbidden_allergen_codes):raise ValueError('M08_BLACKLIST')
            if s.required_food_tag and s.required_food_tag not in x.food.food_group_tags:raise ValueError('COMPARTMENT_FOOD_GROUP')
            if not (x.available_from<=s.production_at and s.production_at<=s.consume_by<x.expires_at):raise ValueError('BATCH_TIME_WINDOW')
            nutrition=cook_nutrients(x.food,x.cooking_profile,line.raw_edible_g)
            if Decimal(line.cooked_edible_g)!=Decimal(fmt(nutrition['cooked'])) or Decimal(line.gross_purchase_g)!=Decimal(fmt(nutrition['gross'],up=True)):
                raise ValueError('RAW_COOKED_GROSS_MISMATCH')
            fills[line.slot_ref]+=r if s.fill_basis=='RAW_EDIBLE_G' else nutrition['cooked'];foodsets[line.slot_ref].add(line.food_code)
            inventory[x.batch_ref]=inventory.get(x.batch_ref,Decimal(0))+r
            cost+=r/1000*x.price_per_raw_edible_kg_minor
            for code,(value,unit,lo,hi) in nutrition['nutrients'].items():
                tk=(s.day_index,code,unit);old=totals.get(tk,(Decimal(0),Decimal(0),Decimal(0)))
                totals[tk]=(old[0]+value,old[1]+lo,old[2]+hi)
                mk=(s.day_index,s.meal_ref,code,unit);mo=meal_totals.get(mk,(Decimal(0),Decimal(0),Decimal(0)))
                meal_totals[mk]=(mo[0]+value,mo[1]+lo,mo[2]+hi)
        for key,s in slots.items():
            if not Decimal(s.min_fill_g)<=fills[key]<=Decimal(s.max_fill_g) or not s.min_food_count<=len(foodsets[key])<=s.max_food_count:raise ValueError('COMPARTMENT_HARD_CONSTRAINT')
        for batch,q in inventory.items():
            cap=min(Decimal(x.available_raw_edible_g) for x in sources.values() if x.batch_ref==batch)
            if q>cap:raise ValueError('BATCH_QUANTITY')
        if cost>req.budget_minor:raise ValueError('BUDGET_HARD_CONSTRAINT')
        for m in req.meal_share_constraints:
            day=totals.get((m.day_index,m.nutrient_code,m.unit));meal=meal_totals.get((m.day_index,m.meal_ref,m.nutrient_code,m.unit))
            if not day or not meal or day[0]<=0:raise ValueError('WAIT_INPUT_MEAL_SHARE')
            # Conservative interval check; production adapter may retain correlated coefficients.
            if meal[1]<Decimal(m.lower_fraction)*day[2] or meal[2]>Decimal(m.upper_fraction)*day[1]:raise ValueError('MEAL_SHARE_HARD_CONSTRAINT')
        deviations={}
        for target in req.constraints:
            key=(target.day_index,target.nutrient_code,target.unit)
            if key not in totals:raise ValueError('WAIT_INPUT_NUTRIENT_UNIT')
            val,lo,hi=totals[key]
            if lo<Decimal(target.lower) or hi>Decimal(target.upper):raise ValueError('HARD_NUTRIENT_INTERVAL')
            deviations[target.constraint_id]=fmt(abs(val-Decimal(target.preferred_value))) if target.preferred_value is not None else '0'
        return totals,cost,deviations

def independent_recalculate(req,solution,*,authoritative_candidates):
    """Re-read supplied trusted M07 snapshot; ignore solver's claimed nutrient totals."""
    if solution.request_ref!=req.request_ref:raise ValueError('WRONG_REQUEST')
    if solution.status not in ('OPTIMAL_CANDIDATE','FEASIBLE_CANDIDATE'):raise ValueError('NOT_A_FEASIBLE_CANDIDATE')
    if solution.model_sha256!=digest(req.model_dump(mode='json')):raise ValueError('MODEL_HASH_MISMATCH')
    expected_hash=digest({'model':solution.model_sha256,'status':solution.status,'lines':[x.model_dump(mode='json') for x in solution.lines]})
    if solution.solution_sha256!=expected_hash:raise ValueError('SOLUTION_HASH_MISMATCH')
    totals,cost,deviations=_check_lines(req,solution.lines,authoritative_candidates)
    expected=tuple(c.M09NutrientTotal(day_index=d,nutrient_code=n,unit=u,amount=fmt(v[0])) for (d,n,u),v in sorted(totals.items()))
    if expected!=solution.nutrient_totals or Decimal(solution.cost_minor_decimal or '-1')!=cost or solution.soft_deviation_by_constraint!=deviations:
        raise ValueError('M07_RECALCULATION_MISMATCH')
    receipt=uid('M07_RECALC:'+digest({'request':req.model_dump(mode='json'),'solution':solution.solution_sha256,'totals':[x.model_dump(mode='json') for x in expected]}))
    return solution.model_copy(update={'status':'RECALCULATED_FEASIBLE','m07_recalculation_receipt_ref':receipt})

def solve_synthetic(req:c.SolverRequest,*,synthetic_switch=False,max_states=10000):
    """Complete finite enumeration for small fixtures, never a MILP/IIS substitute."""
    modelhash=digest(req.model_dump(mode='json'));sid=uid(modelhash)
    def result(status,**kw):
        sh=digest({'model':modelhash,'status':status,'lines':[x.model_dump(mode='json') for x in kw.get('lines',())]})
        return c.SolverSolution(solution_ref=sid,request_ref=req.request_ref,model_sha256=modelhash,solution_sha256=sh,status=status,**kw)
    if not synthetic_switch or req.backend!='EXHAUSTIVE_SYNTHETIC_ONLY':return result('WAIT_EXTENSION',reason_code='NO_REVIEWED_MILP_OR_CP_SAT_BACKEND')
    axes=[];combinations=1
    for s in req.slots:
        for x in req.candidates:
            opts=tuple(range(x.max_raw_edible_g_per_slot//x.gram_step+1))
            if x.food.food_code in req.forbidden_food_codes or set(x.food.allergen_codes)&set(req.forbidden_allergen_codes):opts=(0,)
            axes.append((s,x,opts));combinations*=len(opts)
            if combinations>max_states:return result('UNKNOWN',reason_code='SYNTHETIC_ENUMERATION_BUDGET')
    best=None
    for values in product(*(a[2] for a in axes)):
        lines=[]
        try:
            for (s,x,_),q in zip(axes,values):
                if q==0:continue
                raw=q*x.gram_step;n=cook_nutrients(x.food,x.cooking_profile,str(raw))
                lines.append(c.M09SolutionLine(line_ref='L'+str(len(lines)+1),slot_ref=s.slot_ref,meal_ref=s.meal_ref,day_index=s.day_index,
                   food_code=x.food.food_code,food_version=x.food.food_version,batch_ref=x.batch_ref,cooking_profile_ref=x.cooking_profile.cooking_profile_ref,
                   raw_edible_g=str(raw),cooked_edible_g=fmt(n['cooked']),gross_purchase_g=fmt(n['gross'],up=True)))
            totals,cost,deviations=_check_lines(req,tuple(lines),req.candidates)
        except ValueError as err:
            if str(err).startswith(('WAIT_INPUT','FOOD_PROFILE','CATALOG')):return result('WAIT_INPUT',reason_code=str(err))
            continue
        # Lexicographic reference objective: deviations then cost then preference
        # score, with stable quantity-vector tie-breaking. Production uses a released
        # normalization/weight/lexicographic profile, not uncalibrated mixed units.
        score=sum(q*x.gram_step*(req.preference_weight*x.preference_score+req.pathway_weight*x.pathway_score) for (_,x,_),q in zip(axes,values))
        objective=(sum(Decimal(v) for v in deviations.values()),cost,-score,values)
        if best is None or objective<best[0]:best=(objective,tuple(lines),totals,cost,deviations)
    if best is None:
        cert=c.M09InfeasibilityCertificate(certificate_type='EXHAUSTIVE_SYNTHETIC_CERTIFICATE',model_sha256=modelhash,
          conflicting_constraint_ids=tuple(t.constraint_id for t in req.constraints)+tuple('SLOT:'+s.slot_ref for s in req.slots)+('BUDGET','M08_BLACKLIST','BATCH_WINDOW_QUANTITY'),
          irreducible_verified=False,independent_verification_ref=None,artifact_ref='SYNTHETIC_ENUMERATED_STATES:'+str(combinations))
        return result('INFEASIBLE',infeasibility_certificate=cert,reason_code='COMPLETE_SMALL_FIXTURE_ENUMERATION_NOT_IIS')
    _,lines,totals,cost,dev=best
    out=tuple(c.M09NutrientTotal(day_index=d,nutrient_code=n,unit=u,amount=fmt(v[0])) for (d,n,u),v in sorted(totals.items()))
    return result('OPTIMAL_CANDIDATE',lines=lines,nutrient_totals=out,cost_minor_decimal=fmt(cost),soft_deviation_by_constraint=dev)

def protected_render_manifest(solution,hard_limits):
    return {'solution_sha256':solution.solution_sha256,'lines':[x.model_dump(mode='json') for x in solution.lines],
            'hard_limits':hard_limits,'template_release':'CONTROLLED_COOKING_TEMPLATE_V1'}
def trusted_cooking_text(manifest):
    rows=[f"{x['food_code']}|{x['slot_ref']}|生可食克数={x['raw_edible_g']}|熟可食克数={x['cooked_edible_g']}" for x in manifest['lines']]
    return '\n'.join(rows+['安全硬边界='+json.dumps(manifest['hard_limits'],ensure_ascii=False,sort_keys=True,separators=(',',':'))])
def verify_cooking_text(manifest,rendered_text):
    if rendered_text!=trusted_cooking_text(manifest):raise ValueError('M07_M17_POST_RENDER_NUMERIC_GATE_FAIL')
    return digest(manifest)

def activation_guard(plan,tech,reviews,confirmation,*,current_epoch,current_dependency_sha256,
                     current_state,verified_review_refs,verified_tech_ref,verified_confirmation_ref,
                     qualified_roles_current,required_roles,current_guard_valid,all_dependencies_current,
                     no_safety_hold,coi_and_credential_checks_current,current_m08_pass_and_binding,as_of):
    """Synthetic projection checker. Inputs must be freshly authenticated Owner reads."""
    if not (current_state=='WAIT_USER_CONFIRMATION' and current_guard_valid and all_dependencies_current and no_safety_hold and coi_and_credential_checks_current and current_m08_pass_and_binding):return False,'CURRENT_GUARDS'
    if current_dependency_sha256!=plan.dependency_sha256:return False,'DEPENDENCY_VERSION_CHANGED'
    if (tech.receipt_ref!=verified_tech_ref or tech.plan_version_ref!=plan.plan_version_ref or tech.plan_content_sha256!=plan.content_sha256 or
        tech.tenant_id!=plan.tenant_id or tech.subject_person_id!=plan.subject_person_id or
        tech.dependency_sha256!=plan.dependency_sha256 or tech.authorization_epoch!=current_epoch or tech.status!='PASS' or tech.valid_until<=as_of):return False,'TECH_VERSION_OR_STATUS'
    needed={s.domain_code for s in plan.domain_sections if s.applicability=='IN_SCOPE'}
    if not set(c.M17_REQUIRED_ASSERTIONS)<={a.assertion_code for a in tech.assertions if a.status=='PASS'} or any(a.status=='FAIL' for a in tech.assertions):return False,'TECH_ASSERTIONS'
    if plan.solver_solution_ref is not None and (tech.m07_recalculation_receipt_ref is None or not {'M07_RECALC','POST_RENDER_MANIFEST'}<={a.assertion_code for a in tech.assertions if a.status=='PASS'}):return False,'MEAL_RECALC_OR_RENDER'
    if not needed<=set(tech.domain_coverage):return False,'TECH_DOMAIN_COVERAGE'
    approved=[];domains=set();roles=set()
    for r in reviews:
        if (r.decision_ref in verified_review_refs and r.decision=='APPROVED' and r.plan_version_ref==plan.plan_version_ref and
          r.tenant_id==plan.tenant_id and r.subject_person_id==plan.subject_person_id and
          r.plan_content_sha256==plan.content_sha256 and r.dependency_sha256==plan.dependency_sha256 and
          r.authorization_epoch==current_epoch and r.tech_verification_receipt_ref==tech.receipt_ref and r.valid_until>as_of and
          r.coi_clear and r.reviewer_actor_ref not in (tech.verifier_actor_ref,tech.planner_actor_ref)):
            approved.append(r);domains.update(r.domain_scope);roles.update(r.qualified_roles)
    if len(approved)!=len(reviews) or not approved or len({r.decision_ref for r in approved})!=len(approved):return False,'PROFESSIONAL_VERSION_DECISION_OR_INDEPENDENCE'
    if not needed<=domains or not set(required_roles)<=roles.intersection(qualified_roles_current):return False,'PROFESSIONAL_SCOPE_OR_QUALIFICATION'
    if any(not any(s.domain_code in d.domain_scope and action in d.action_scope_codes for d in approved) for s in plan.domain_sections for action in s.action_refs):return False,'ACTION_SCOPE_GAP'
    approvalhash=digest(sorted(str(r.decision_ref) for r in approved))
    if (confirmation.confirmation_ref!=verified_confirmation_ref or confirmation.plan_version_ref!=plan.plan_version_ref or
      confirmation.plan_content_sha256!=plan.content_sha256 or confirmation.dependency_sha256!=plan.dependency_sha256 or
      set(confirmation.approved_decision_refs)!={r.decision_ref for r in approved} or
      confirmation.professional_approval_set_sha256!=approvalhash or confirmation.authorization_epoch!=current_epoch or confirmation.valid_until<=as_of):return False,'USER_CONFIRMATION_VERSION'
    return True,'SAME_VERSION_T1_GUARDS_PASSED'

def production_guard(*,plan_active,plan_version_matches,bom_matches_solution,entitlement_valid,
                     reservation_valid,quality_current,expiry_valid,current_epoch_matches,no_safety_hold):
    # Payment is deliberately absent. Plan activation and fulfillment are separate.
    return all([plan_active,plan_version_matches,bom_matches_solution,entitlement_valid,reservation_valid,
                quality_current,expiry_valid,current_epoch_matches,no_safety_hold])
