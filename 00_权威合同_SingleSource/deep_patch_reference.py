"""Deterministic synthetic reference functions, not authenticated production Ports."""
from decimal import Decimal, localcontext
from datetime import timedelta
import core_schemas as c


def aggregate_cgm_tir(batches, *, window_from, window_until, low, high,
                      cadence_seconds, minimum_coverage, current_policy_verified):
    """Synthetic 24h CGM window operator; thresholds/cadence are released inputs.

    Duration-weighted sample hold is capped at one released cadence, including
    trailing coverage. No interpolation across missing data; no database writes.
    AUC, RR-RMSSD and critical detection require their registered operator adapters.
    """
    def wait(status,reason):return dict(status=status,value=None,reason_code=reason)
    if not current_policy_verified:return wait('WAIT_RULE','CURRENT_WINDOW_POLICY_REQUIRED')
    if not batches:return wait('WAIT_INPUT','NO_TELEMETRY')
    if window_from.tzinfo is None or window_until.tzinfo is None:raise ValueError('aware telemetry window required')
    if window_until-window_from!=timedelta(hours=24):raise ValueError('CGM_TIR_24H requires a 24h window')
    if not isinstance(cadence_seconds,int) or isinstance(cadence_seconds,bool) or cadence_seconds<=0:raise ValueError('positive released cadence required')
    if any(not isinstance(x,str) for x in (low,high,minimum_coverage)):raise ValueError('exact policy strings required')
    lo,hi,coverage=map(Decimal,(low,high,minimum_coverage))
    if not all(x.is_finite() for x in (lo,hi,coverage)) or lo>hi or not 0<coverage<=1:raise ValueError('invalid TIR policy')
    identity={(b.tenant_id,b.subject_person_id,b.device_stream_ref,b.metric_code,b.unit) for b in batches}
    if len(identity)!=1 or batches[0].metric_code!='CGM_GLUCOSE_RAW':raise ValueError('mixed subject/device/metric or unit')
    points=sorted((p for b in batches for p in b.points if window_from<=p.measured_at<window_until),key=lambda p:p.measured_at)
    if len({p.measured_at for p in points})!=len(points):raise ValueError('overlapping batches require source deduplication')
    def seconds(delta):return Decimal(delta.days*86400+delta.seconds)+Decimal(delta.microseconds)/1000000
    with localcontext() as dc:
        dc.prec=80;valid=Decimal(0);in_range=Decimal(0)
        for i,p in enumerate(points):
            if p.quality_flag!='VALID':continue
            end=min(window_until,p.measured_at+timedelta(seconds=cadence_seconds),points[i+1].measured_at if i+1<len(points) else window_until)
            duration=seconds(end-p.measured_at);valid+=duration
            if lo<=Decimal(p.value)<=hi:in_range+=duration
        if valid/Decimal(86400)<coverage:return wait('WAIT_INPUT','INSUFFICIENT_WINDOW_COVERAGE')
        return dict(status='PASS',metric_code='CGM_TIR_24H',value=format(100*in_range/valid,'f'),unit='percent',
                    coverage_fraction=format(valid/86400,'f'),valid_seconds=format(valid,'f'),
                    next_action='SUBMIT_AGGREGATE_PROPOSAL_TO_HFG')


def delivery_eligible(r: c.DeliveryEligibilityRequest):
    if not all((r.current_authorization,r.facts_current_conflict_free,r.source_and_confirmation_verified,r.policy_current)):
        return False, 'CURRENT_EVIDENCE_REQUIRED'
    if r.m08_status!='CLEAR':return False, 'M08_HOLD'
    allowed={x.value for x in c.SourceTier}
    if not set(r.source_tiers)<=allowed:return False, 'UNKNOWN_SOURCE_TIER'
    if 'TIER_2B_USER_CONFIRMED_REPORT' in r.source_tiers and r.requested_grade!='DELIVERY_GRADE_0_FOUNDATIONAL':
        return False, 'TIER2B_GRADE0_ONLY'
    return True, r.requested_grade


def longitudinal_change(r: c.LongitudinalChangeRequest, *, current_receipts_verified: bool):
    def receipt(**kw):
        refs=tuple(dict.fromkeys(x.fact_version_ref for x in (r.previous,r.current)+r.baseline))
        return c.LongitudinalChangeReceipt(input_fact_version_refs=refs,policy_release_ref=r.policy_release_ref,
            variation_source_ref=r.variation_source_ref,**kw).model_dump(mode='python')
    def blocked(status,reason):
        return receipt(status=status,reason_code=reason,change_fraction=None,baseline_mean=None,
                    baseline_sd=None,rcv_fraction=None,statistically_significant=None,
                    clinical_significance='REQUIRES_M08_RULE_EVAL',causal_inference=False)
    if not current_receipts_verified:return blocked('WAIT_RULE','CURRENT_COMPARABILITY_AND_POLICY_REQUIRED')
    points=(r.previous,r.current)+r.baseline
    key=lambda x:(x.unit,x.assay_method_code,x.physiological_context)
    ctx=r.current.physiological_context
    if ctx.menstrual_phase=='UNKNOWN' or ctx.fasting_state=='UNKNOWN' or any(key(x)!=key(r.current) for x in points):
        return blocked('NOT_COMPARABLE','PHYSIOLOGICAL_CONTEXT_UNIT_OR_ASSAY')
    if len(r.baseline)<r.minimum_baseline_points:return blocked('WAIT_INPUT','INSUFFICIENT_ROLLING_BASELINE')
    if any(x is None for x in (r.cv_a,r.cv_i,r.z_score,r.variation_source_ref)):
        return blocked('WAIT_RULE','MISSING_CVA_CVI_OR_POLICY')
    if r.rcv_model!='SYMMETRIC_GAUSSIAN':return blocked('WAIT_RULE','ASYMMETRIC_RCV_ADAPTER_REQUIRED')
    with localcontext() as dc:
        dc.prec=80
        old,new=Decimal(r.previous.value),Decimal(r.current.value)
        if old<=0:return blocked('NOT_APPLICABLE','RCV_REQUIRES_POSITIVE_PREVIOUS_VALUE')
        values=[Decimal(x.value) for x in r.baseline]
        mean=sum(values)/len(values)
        sd=(sum((x-mean)**2 for x in values)/(len(values)-1)).sqrt()
        cv_a,cv_i,z=map(Decimal,(r.cv_a,r.cv_i,r.z_score))
        rcv=z*(2*(cv_a**2+cv_i**2)).sqrt()
        change=(new-old)/abs(old)
        return receipt(status='PASS',reason_code='STATISTICAL_CHANGE_ONLY',change_fraction=format(change,'f'),
                    baseline_mean=format(mean,'f'),baseline_sd=format(sd,'f'),rcv_fraction=format(rcv,'f'),
                    statistically_significant=abs(change)>rcv,
                    clinical_significance='REQUIRES_M08_RULE_EVAL',causal_inference=False)


def select_investigation_items(*, hypotheses, missing_evidence_codes, released_rules):
    """Authenticated hypothesis-ID→code map and released rules, deterministic order.

    A panel is selected only by an explicit rule match; no universal screening set.
    Equivalent panel/method/protocol recommendations are merged with all reasons.
    """
    items={}
    for rule in sorted(released_rules,key=lambda x:x.rule_ref):
        matched=tuple(sorted((ref for ref,code in hypotheses.items() if code in rule.hypothesis_codes),key=str))
        gap=bool(set(missing_evidence_codes)&set(rule.missing_evidence_codes))
        if not matched or (rule.missing_evidence_codes and not gap):continue
        data=rule.model_dump(exclude={'rule_ref','hypothesis_codes','missing_evidence_codes'})
        key=(rule.panel_code,rule.assay_method_code,tuple(x.model_dump_json() for x in rule.sampling_requirements),rule.repeat_after_weeks,rule.repeat_anchor,rule.repeat_anchor_ref)
        if key in items:
            old=items[key];matched=tuple(sorted(set(old.hypothesis_refs)|set(matched),key=str))
            data['rationale_code']=old.rationale_code
        items[key]=c.InvestigationItem(**data,hypothesis_refs=matched,scheduling_state='NEEDS_ANCHOR')
    return tuple(items.values())


def schedule_investigation(item, *, repeat_anchor_at, physiological_windows):
    """Intersect lab-adapter physiological windows with the released repeat due time.

    Protocol adapters supply wake/cycle/fasting/washout-compliant timezone windows;
    absent/empty anchors retain NEEDS_ANCHOR. This function does not invent them.
    """
    reset=item.model_dump()|dict(scheduling_state='NEEDS_ANCHOR',scheduled_window_from=None,scheduled_window_until=None)
    if not physiological_windows or (item.repeat_after_weeks is not None and repeat_anchor_at is None):return c.InvestigationItem(**reset)
    if repeat_anchor_at is not None and repeat_anchor_at.tzinfo is None:raise ValueError('timezone-aware repeat anchor required')
    due=repeat_anchor_at+timedelta(weeks=item.repeat_after_weeks) if item.repeat_after_weeks is not None else None
    for start,end in sorted(physiological_windows):
        if start.tzinfo is None or end.tzinfo is None or end<=start:raise ValueError('invalid physiological window')
        if due is None or end>due:
            return c.InvestigationItem(**(reset|dict(scheduling_state='READY_TO_SCHEDULE',scheduled_window_from=max(start,due) if due is not None else start,scheduled_window_until=end)))
    return c.InvestigationItem(**reset)


def plan_investigations(*, tenant_id, subject_person_id, order_ref, task_ref,
                        hypothesis_refs, missing_evidence_codes, rule_release_ref,
                        m08_receipt_ref, released_items, current_rule_verified, m08_clear):
    """released_items come from deterministic hypothesis→test rules, not LLM text.

    Sampling windows must already be resolved by the lab protocol adapter. Missing
    wake/cycle/intervention anchors remain NEEDS_ANCHOR, never invented dates.
    """
    status='HOLD' if not m08_clear else 'WAIT_RULE'
    items=()
    if current_rule_verified and m08_clear and (len(hypothesis_refs)>1 or missing_evidence_codes):
        items=tuple(released_items)
        if items:status='DRAFT_RECOMMENDATION'
    return c.NextBestInvestigationOrder(tenant_id=tenant_id,subject_person_id=subject_person_id,
        order_ref=order_ref,task_ref=task_ref,hypothesis_refs=tuple(hypothesis_refs),
        missing_evidence_codes=tuple(missing_evidence_codes),rule_release_ref=rule_release_ref,
        m08_receipt_ref=m08_receipt_ref,status=status,items=items)


def adherence_strategy(a: c.AdherenceBarrierAssessment):
    if a.answer_state!='CONFIRMED':return 'WAIT_BARRIER','NO_AUTOMATIC_RECALCULATION'
    return {
        'PHYSIOLOGICAL_DISCOMFORT':('M08_ADR_HANDOFF','HOLD_AFFECTED_ACTION'),
        'TASTE_OR_COOKING_FRICTION':('MICROSTEP_PREPARATION','PREFERENCE_SUBSTITUTION_DRAFT'),
        'SOCIAL_DINING_OUT':('DINING_OUT_FALLBACK','M08_CHECKED_SUBSTITUTION_DRAFT'),
        'PSYCHOLOGICAL_STRESS_OVERLOAD':('MI_AUTONOMY_SUPPORT','ONE_USER_CHOSEN_MICROSTEP'),
    }[a.barrier_type]


def l1_budget_route(*, static_tokens, dynamic_tokens, safety_context_complete=True):
    if min(static_tokens,dynamic_tokens)<0:raise ValueError('negative token count')
    if not safety_context_complete:return 'DETERMINISTIC_OR_ASYNC','MISSING_SAFETY_CONTEXT'
    if static_tokens>2500:return 'DETERMINISTIC_OR_ASYNC','STATIC_PREFIX_OVER_BUDGET'
    if dynamic_tokens>2000:return 'COMPACT_AND_REVALIDATE','DYNAMIC_SUFFIX_OVER_BUDGET'
    return 'L1','SPLIT_BUDGET_SATISFIED'


def review_route(r: c.ReviewRoutingRequest, *, current_m08_receipt_verified: bool):
    if not current_m08_receipt_verified or r.safety_state!='CLEAR':
        return dict(status='HOLD',required_roles=(),mode='NO_RELEASE')
    roles=[r.primary_role]
    if r.special_population_match:roles.append('PHYSICIAN')
    if r.dssi_match or r.high_risk_supplement_match:roles.append('CLINICAL_PHARMACIST')
    return dict(status='WAIT_PROFESSIONAL',required_roles=tuple(roles),
                mode='PRIMARY_SINGLE_SIGNOFF' if len(roles)==1 else 'TARGETED_COSIGN')
