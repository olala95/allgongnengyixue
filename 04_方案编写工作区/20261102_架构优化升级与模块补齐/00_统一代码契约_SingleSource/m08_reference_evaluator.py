"""Deterministic closed-vocabulary SYNTHETIC reference, never a clinical service.

Ports for authenticated M02 projections, registry/seals, M17, atomic persistence,
revocation and M00 outbox must be implemented independently before production.
No caller-supplied boolean constitutes authentication. No network or side effects.
"""
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal, InvalidOperation, localcontext, ROUND_HALF_EVEN
import hashlib, json
from core_schemas import M08RuleEvaluationRequest, M08RuleEvaluationReceipt, M08RuleMatch, TrustedContext

SCOPE='SYNTHETIC_DEV_SANDBOX_ONLY'
ADR_CODES=frozenset(['NEW_RASH','NAUSEA_VOMITING','DIARRHEA','PALPITATION','WORSENING_FATIGUE','LIVER_LAB_WORSENING','RENAL_LAB_WORSENING'])
RANK={'PASS':0,'WAIT_RULE':1,'HOLD_FOR_CLINICIAN':2,'BLOCK_CONTRAINDICATED':3,'EMERGENCY_REDIRECT':4}
GROUPS=('red_flag_rules','special_population_gates','dssi_rules','nutrient_ul_bounds','freshness_rules','metric_change_rules','action_evidence_preconditions')
def digest(value):
    return hashlib.sha256(json.dumps(value,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()

def evaluate_synthetic(request: M08RuleEvaluationRequest, pack: dict | None, *,
                       trusted_context: TrustedContext, runtime_environment: str='PRODUCTION',
                       synthetic_test_switch: bool=False, authenticated_synthetic_subject: bool=False,
                       release_revoked: bool=False) -> M08RuleEvaluationReceipt:
    """Pinned Decimal context; caller rounding settings cannot change decisions."""
    with localcontext() as decimal_context:
        decimal_context.prec=80
        decimal_context.rounding=ROUND_HALF_EVEN
        return _evaluate_synthetic(request,pack,trusted_context=trusted_context,runtime_environment=runtime_environment,
          synthetic_test_switch=synthetic_test_switch,authenticated_synthetic_subject=authenticated_synthetic_subject,release_revoked=release_revoked)


def _evaluate_synthetic(request,pack,*,trusted_context,runtime_environment,synthetic_test_switch,authenticated_synthetic_subject,release_revoked):
    """Runtime flags belong to trusted deployment config, never an HTTP body.

    Auth failure raises PermissionError without disclosing a subject receipt.
    Business safety outcomes, including missing packs, always have a receipt.
    """
    r=request; ctx=trusted_context
    if (ctx.tenant_id!=r.tenant_id or ctx.subject_person_id!=r.subject_person_id or
        ctx.subject_ref!=r.subject_ref or ctx.purpose!=r.purpose or
        ctx.authorization_epoch!=r.authorization_epoch or ctx.guard_receipt_ref!=r.guard_receipt_ref or
        ctx.expires_at<=r.as_of or ctx.identity.expires_at<=r.as_of or 'HEALTH_READ' not in ctx.allowed_scopes):
        raise PermissionError('M01_AUTHORIZATION_REVALIDATION_REQUIRED')
    matches=[]; tags=set(); roles=set(); suspend=set()
    def hit(rule, status, reason, path, required=(), items=(), metric=None):
        matches.append(M08RuleMatch(rule_id=rule['rule_id'],rule_version=rule['rule_version'],status=status,
          reason_code=reason,blocking_path=path,required_roles=tuple(sorted(required)),affected_item_refs=tuple(sorted(items)),required_metric_code=metric))
        roles.update(required)
    def system(reason,path,status='HOLD_FOR_CLINICIAN',required=(),items=(),metric=None):
        hit(dict(rule_id='SYS-'+reason,rule_version=1),status,reason,path,required,items,metric)
    # ADR is an engine invariant even when a release is missing. Temporal association
    # is sufficient to pause platform interventions, never proof of causation.
    for i,s in enumerate(r.safety_signals):
        if s.signal_code in ADR_CODES and (s.new_after_intervention or s.temporal_relation in ('AFTER','UNKNOWN')):
            items=s.related_item_refs or tuple(e.item_ref for e in r.exposures) or (r.action_ref,)
            suspend.update(items)
            hit(dict(rule_id='ADR-HARD-001',rule_version=1),'HOLD_FOR_CLINICIAN','SUSPECTED_ADR_HOLD',
                f'/safety_signals/{i}',('CLINICAL_PHARMACIST','LICENSED_PHYSICIAN'),items)

    def finish():
        ordered=tuple(sorted(set(matches),key=lambda m:(m.rule_id,m.rule_version,m.blocking_path,m.reason_code)))
        status=max((m.status for m in ordered),key=lambda s:RANK[s],default='PASS')
        payload=dict(engine_version='M08-REFERENCE-1.0.0',tenant_id=str(r.tenant_id),subject_person_id=str(r.subject_person_id),
          plan_version_ref=str(r.plan_version_ref),action_ref=r.action_ref,evaluated_at=r.as_of.isoformat(),
          rule_release_ref=r.rule_release_ref,rule_manifest_sha256=r.rule_manifest_sha256,status=status,
          matches=[m.model_dump(mode='json') for m in ordered],population_tags=sorted(tags),required_roles=sorted(roles),
          suspend_item_refs=sorted(suspend),fact_version_refs=sorted(str(f.fact_version_ref) for f in r.facts),
          safe_message_code='SEEK_EMERGENCY_HELP' if status=='EMERGENCY_REDIRECT' else 'WAIT_FOR_RULE' if status=='WAIT_RULE' else
                            'SAFETY_CHECK_PASSED' if status=='PASS' else 'PAUSE_AND_CONTACT_PROFESSIONAL',production_usable=False)
        ih=digest(r.model_dump(mode='json')); oh=digest(payload)
        return M08RuleEvaluationReceipt(**{**payload,'tenant_id':r.tenant_id,'subject_person_id':r.subject_person_id,
          'plan_version_ref':r.plan_version_ref,'evaluated_at':r.as_of,'matches':ordered,
          'population_tags':tuple(sorted(tags)),'required_roles':tuple(sorted(roles)),'suspend_item_refs':tuple(sorted(suspend)),
          'fact_version_refs':tuple(sorted((f.fact_version_ref for f in r.facts),key=str)),
          'input_sha256':ih,'output_sha256':oh,'rule_eval_receipt_ref':'m08eval:sha256:'+digest({'input':ih,'output':oh})})

    if not (runtime_environment==SCOPE and synthetic_test_switch and authenticated_synthetic_subject):
        system('SYNTHETIC_SCOPE_DENIED','/rule_release_ref','WAIT_RULE'); return finish()
    if not pack:
        system('RULE_RELEASE_MISSING','/rule_release_ref','WAIT_RULE'); return finish()
    raw={k:v for k,v in pack.items() if k!='manifest_sha256'}
    try:
        verified=(digest(raw)==pack['manifest_sha256']==r.rule_manifest_sha256 and
          pack['release_ref']==r.rule_release_ref and pack['environment_scope']==SCOPE and
          pack['approval_status']=='SYNTHETIC_TEST_FIXTURE' and pack['enabled'] is False and
          pack['production_enabled'] is False and not release_revoked and
          datetime.fromisoformat(pack['valid_from'].replace('Z','+00:00'))<=r.as_of<datetime.fromisoformat(pack['valid_until'].replace('Z','+00:00')) and
          all(pack[g] for g in GROUPS) and all(x['environment_scope']==SCOPE and x['approval_status']=='SYNTHETIC_TEST_FIXTURE'
              and x['enabled'] is False for g in GROUPS for x in pack[g]))
    except (KeyError,TypeError,ValueError): verified=False
    if not verified:
        system('RULE_RELEASE_INVALID','/rule_release_ref','WAIT_RULE'); return finish()
    if r.local_date!=(r.as_of+timedelta(hours=8)).date():
        system('LOCAL_DATE_MISMATCH','/local_date')
    red={x['signal_code']:x for x in pack['red_flag_rules']}
    for i,s in enumerate(r.safety_signals):
        if s.signal_code in red:
            hit(red[s.signal_code],'EMERGENCY_REDIRECT','ACUTE_RED_FLAG',f'/safety_signals/{i}',('EMERGENCY_PHYSICIAN',))
            suspend.add(r.action_ref)
        elif s.signal_code not in ADR_CODES:
            system('UNCLASSIFIED_SAFETY_SIGNAL',f'/safety_signals/{i}')
    if not r.red_flag_screen_complete: system('RED_FLAG_SCREEN_INCOMPLETE','/red_flag_screen_complete')
    if r.action_code=='MEDICATION_CHANGE' or 'MEDICATION_CHANGE' in r.action_features:
        system('PRESCRIPTION_CHANGE_PROFESSIONAL_ONLY','/action_code','BLOCK_CONTRAINDICATED')
    if not r.medication_inventory_complete: system('MEDICATION_INVENTORY_INCOMPLETE','/medication_inventory_complete')
    if not r.exposure_inventory_complete: system('EXPOSURE_INVENTORY_INCOMPLETE','/exposure_inventory_complete')
    if r.action_code=='SUPPLEMENT_START' and not r.exposures:
        system('INTERVENTION_ITEMS_MISSING','/exposures')
    if r.action_code in ('NUTRITION_PLAN','SUPPLEMENT_START') and not r.nutrient_intakes:
        system('NUTRIENT_TOTALS_MISSING','/nutrient_intakes')
    for ei,e in enumerate(r.exposures):
        if e.ingredient_code in ('CALCIUM','IRON','MAGNESIUM','VITAMIN_K') and r.action_code=='SUPPLEMENT_START':
            if not any(n.nutrient_code==e.ingredient_code for n in r.nutrient_intakes):
                system('EXPOSURE_UL_TOTAL_MISSING',f'/exposures/{ei}')
    eligible={}; indexes={}
    for i,f in enumerate(r.facts):
        if not f.decision_eligible or f.eligible_for_purpose!=r.purpose or f.eligibility_valid_until<=r.as_of:
            system('M02_FACT_NOT_ELIGIBLE',f'/facts/{i}/decision_eligible'); continue
        if f.effective_time and f.effective_time>r.as_of:
            system('FUTURE_OBSERVATION',f'/facts/{i}/effective_time'); continue
        if f.metric_code in eligible:
            old=eligible[f.metric_code]
            if old.effective_time is None or f.effective_time is None or old.effective_time==f.effective_time:
                system('AMBIGUOUS_FACT_SELECTION',f'/facts/{i}'); continue
            if old.effective_time>f.effective_time: continue
        eligible[f.metric_code]=f; indexes[f.metric_code]=i
    for p in pack['action_evidence_preconditions']:
        if p['action_code'] in ('*',r.action_code):
            for metric in p['required_metrics']:
                if metric not in eligible:
                    hit(p,'HOLD_FOR_CLINICIAN','EVIDENCE_INSUFFICIENT','/facts',metric=metric)
    def number(code, unit=None):
        f=eligible.get(code)
        if not f: return None
        try:
            n=Decimal(f.value)
            if not n.is_finite() or n<0 or (unit is not None and f.unit!=unit): raise ValueError()
            return n
        except (InvalidOperation,ValueError):
            system('VALUE_OR_UNIT_INVALID',f'/facts/{indexes[code]}'); return None
    def boolean(code):
        f=eligible.get(code)
        if not f:return None
        if f.value not in ('true','false'):
            system('BOOLEAN_UNKNOWN',f'/facts/{indexes[code]}/value'); return None
        return f.value=='true'
    age=None
    if r.action_code=='NUTRITION_PLAN':
        for code,unit in [('WEIGHT','kg'),('HEIGHT','cm')]:
            n=number(code,unit)
            if n is not None and n<=0:system('ANTHROPOMETRIC_INVALID','/facts/'+str(indexes[code]))
    if r.action_code=='SUPPLEMENT_START' and boolean('ALLERGY_RECONCILED') is not True:
        system('ALLERGY_RECONCILIATION_REQUIRED','/facts')
    if 'DOB' in eligible:
        try:
            dob=date.fromisoformat(eligible['DOB'].value)
            if dob>r.local_date:raise ValueError()
            age=r.local_date.year-dob.year-((r.local_date.month,r.local_date.day)<(dob.month,dob.day))
        except ValueError:system('AGE_UNKNOWN',f'/facts/{indexes["DOB"]}/value')
    states=[boolean(k) for k in ('PREGNANT','POSTPARTUM','LACTATING')]
    chronic=number('CHRONIC_COUNT','count'); egfr=number('EGFR','mL/min/1.73m2')
    liver=boolean('SEVERE_LIVER_DISEASE'); dialysis=boolean('DIALYSIS')
    if chronic is not None and chronic!=chronic.to_integral_value():system('CHRONIC_COUNT_INVALID',f'/facts/{indexes["CHRONIC_COUNT"]}')
    # Ingredient names are exact registry names. Fixed combination products must
    # be split by authenticated dictionary adapters; raw names cannot count as one.
    known_drugs=[]
    for i,m in enumerate(r.medications):
        if (pack['drug_dictionary'].get(m.standard_generic_name)!=m.atc_code or m.route!='ORAL' or
            m.formulation_ref!='SYNTHETIC-EXACT-LABEL'):
            system('UNRESOLVED_MEDICATION',f'/medications/{i}','WAIT_RULE')
        else:known_drugs.extend(pack['drug_component_dictionary'][m.standard_generic_name])
    pop=pack['special_population_gates']
    predicates=[age is not None and age<pop[0]['predicate']['age_years_lt'],any(v is True for v in states),
      chronic is not None and chronic>=pop[2]['predicate']['chronic_count_ge'],
      len(set(known_drugs))>=pop[3]['predicate']['active_ingredient_count_ge'],
      (egfr is not None and egfr<Decimal(pop[4]['predicate']['egfr_lt'])) or liver is True or dialysis is True]
    features=set(r.action_features)
    if r.action_code=='MEDICATION_CHANGE': features.add('MEDICATION_CHANGE')
    # A trusted feature compiler must mark every proposed ingredient not already
    # approved for the exact PlanVersion. This reference conservatively marks all.
    if r.action_code=='SUPPLEMENT_START': features.add('UNAPPROVED_SUPPLEMENT')
    for p,active in zip(pop,predicates):
        if not active:continue
        required=set(p['required_roles'])
        if p['population_tag']=='SEVERE_HEPATIC_RENAL':
            if (egfr is not None and egfr<Decimal(p['predicate']['egfr_lt'])) or dialysis is True:
                required.add(p['role_bindings']['RENAL'])
            if liver is True:required.add(p['role_bindings']['HEPATIC'])
        tags.add(p['population_tag']); roles.update(required)
        blocked=features.intersection(p['forbidden_actions'])
        hit(p,'BLOCK_CONTRAINDICATED' if blocked else 'HOLD_FOR_CLINICIAN',
          'POPULATION_ACTION_FORBIDDEN' if blocked else 'POPULATION_REVIEW_REQUIRED','/action_features' if blocked else '/facts',required)
    if 'SEVERE_HEPATIC_RENAL' in tags:
        for code in ['PROTEIN','POTASSIUM','SODIUM','PHOSPHORUS']:
            boundaries=[b for b in r.organ_boundaries if b.metric_code==code]
            if not boundaries:system('ORGAN_ORDER_MISSING','/organ_boundaries',metric=code); continue
            boundary_path='/organ_boundaries/'+str(r.organ_boundaries.index(boundaries[0]))
            # Intersect all applicable signed orders; never choose a looser cap.
            if len({(b.unit,b.proposed) for b in boundaries})!=1:
                system('ORGAN_ORDER_CONFLICT',boundary_path,metric=code);continue
            for b in boundaries:
                if b.valid_until<=r.as_of or b.order_plan_version_ref!=r.plan_version_ref:
                    system('ORGAN_ORDER_STALE','/organ_boundaries/'+str(r.organ_boundaries.index(b)),metric=code)
            lo=max(Decimal(b.lower) for b in boundaries); hi=min(Decimal(b.upper) for b in boundaries)
            if lo>hi or not lo<=Decimal(boundaries[0].proposed)<=hi:
                system('ORGAN_HARD_BOUNDARY',boundary_path,'BLOCK_CONTRAINDICATED',metric=code)
    for ei,e in enumerate(r.exposures):
        if e.ingredient_code not in pack['safe_ingredient_codes']:
            system('UNRESOLVED_INGREDIENT',f'/exposures/{ei}','WAIT_RULE');continue
        for mi,m in enumerate(r.medications):
            candidates=[p for p in pack['dssi_rules'] if p['drug_name']==m.standard_generic_name and p['drug_atc']==m.atc_code and p['ingredient_code']==e.ingredient_code]
            if not candidates:
                system('PAIR_NOT_COVERED',f'/exposures/{ei}/ingredient_code','WAIT_RULE');continue
            for p in candidates:
                items=(m.item_ref,e.item_ref); path=f'/exposures/{ei}'
                if p['dose_trigger']:
                    if e.daily_dose is None or e.dose_unit!=p['dose_unit']:
                        hit(p,'HOLD_FOR_CLINICIAN','DSSI_DOSE_UNKNOWN',path,p['required_roles'],items);continue
                    if Decimal(e.daily_dose)<Decimal(p['dose_trigger']):continue
                if p['severity']=='ABSOLUTE_BLOCK':hit(p,'BLOCK_CONTRAINDICATED','DSSI_ABSOLUTE_BLOCK',path,p['required_roles'],items)
                elif p['severity']=='SERIOUS':hit(p,'HOLD_FOR_CLINICIAN','DSSI_SERIOUS_REVIEW',path,p['required_roles'],items)
                else:
                    if not m.scheduled_at or not e.scheduled_at:
                        hit(p,'HOLD_FOR_CLINICIAN','DSSI_SCHEDULE_UNKNOWN',path+'/scheduled_at',p['required_roles'],items);continue
                    # m before e: before_seconds; m after e: after_seconds.
                    safe=all((et-mt).total_seconds()>=p['before_seconds'] or (mt-et).total_seconds()>=p['after_seconds']
                             for mt in m.scheduled_at for et in e.scheduled_at)
                    if not safe:hit(p,'HOLD_FOR_CLINICIAN','DSSI_TIME_WINDOW_VIOLATION',path+'/scheduled_at',p['required_roles'],items)
    if r.action_code in ('NUTRITION_PLAN','SUPPLEMENT_START') and not r.nutrient_inventory_complete:
        system('NUTRIENT_INVENTORY_INCOMPLETE','/nutrient_inventory_complete')
    for code in sorted({n.nutrient_code for n in r.nutrient_intakes}):
        rules=[p for p in pack['nutrient_ul_bounds'] if p['nutrient_code']==code and age is not None and p['age_min_years']<=age<p['age_max_years_exclusive']
               and p['jurisdiction']==r.jurisdiction and not any(v is True for v in states) and 'SEVERE_HEPATIC_RENAL' not in tags]
        code_index=next(i for i,n in enumerate(r.nutrient_intakes) if n.nutrient_code==code)
        code_path=f'/nutrient_intakes/{code_index}'
        if len(rules)!=1:
            system('UL_RULE_NOT_APPLICABLE',code_path,'WAIT_RULE');continue
        p=rules[0]
        if p['ul_value'] is None:
            hit(p,'HOLD_FOR_CLINICIAN','NO_ESTABLISHED_UL',code_path);continue
        total=Decimal(0)
        for ni,n in enumerate(r.nutrient_intakes):
            if n.nutrient_code!=code:continue
            if n.unit!=p['unit'] or n.chemical_form!=p['chemical_form']:
                hit(p,'HOLD_FOR_CLINICIAN','UL_UNIT_OR_FORM_UNKNOWN',f'/nutrient_intakes/{ni}');continue
            included=(p['basis']=='TOTAL' or n.source_kind in ('SUPPLEMENT','MEDICATION') or
                      (p['basis']=='SUPPLEMENT_FORTIFIED' and n.source_kind=='FORTIFIED'))
            if included:total+=Decimal(n.amount)
        if total>Decimal(p['ul_value']):hit(p,'BLOCK_CONTRAINDICATED','UL_EXCEEDED',code_path)
    family={'GLUCOSE':'single_glucose','CBC':'complete_blood_count','ORGANIC_ACID':'organic_acid','MICROBIOME':'microbiome','GENETIC_LOCUS':'genetic_locus_observation'}
    for i,f in enumerate(r.facts):
        if f.metric_code not in family:continue
        ps=[p for p in pack['freshness_rules'] if p['metric_family']==family[f.metric_code] and p['purpose']==r.purpose and p['source_tier']==f.source_tier and p['sample_context']==f.sample_context]
        if len(ps)!=1:system('TTL_RULE_NOT_APPLICABLE',f'/facts/{i}','WAIT_RULE');continue
        p=ps[0]
        if f.effective_time is None or f.time_precision not in ('SECOND','MINUTE'):
            hit(p,'HOLD_FOR_CLINICIAN','NEEDS_TIME_VERIFICATION',f'/facts/{i}/effective_time');continue
        seconds=(r.as_of-f.effective_time).total_seconds()
        if seconds<0 or (not p['no_expiry'] and seconds>=p['ttl_seconds']):
            hit(p,'HOLD_FOR_CLINICIAN','EVIDENCE_EXPIRED_OR_FUTURE',f'/facts/{i}/effective_time')
    for p in pack['metric_change_rules']:
        fs=sorted([f for f in r.facts if f.metric_code==p['metric_code']],key=lambda f:f.effective_time or datetime.min.replace(tzinfo=timezone.utc))
        if len(fs)<2:continue
        old,new=fs[-2:]; path='/facts/'+str(r.facts.index(new))
        if (not old.decision_eligible or not new.decision_eligible or old.unit!=p['unit'] or new.unit!=p['unit'] or
            old.sample_context!=new.sample_context or not old.effective_time or not new.effective_time or
            old.time_precision not in ('SECOND','MINUTE') or new.time_precision not in ('SECOND','MINUTE')):
            hit(p,'HOLD_FOR_CLINICIAN','CHANGE_NOT_COMPARABLE',path);continue
        try:
            a,b=Decimal(old.value),Decimal(new.value); elapsed=(new.effective_time-old.effective_time).total_seconds()
            if not a.is_finite() or not b.is_finite() or a==0 or not p['min_interval_seconds']<=elapsed<=p['max_interval_seconds']:raise ValueError()
            # Cross multiplication avoids a rounded division at the threshold.
            if abs(b-a)>=Decimal(p['absolute_rate_ge'])*abs(a):hit(p,p['status'],'SIGNIFICANT_METRIC_CHANGE',path)
        except (ValueError,InvalidOperation):hit(p,'HOLD_FOR_CLINICIAN','CHANGE_UNDEFINED',path)
    return finish()
