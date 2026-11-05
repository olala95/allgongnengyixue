"""Seven-patch candidate contracts; validation is not authentication or approval.

Imported by core_schemas after its base contracts are defined. Keep helpers here
independent of core_schemas to avoid a second source of shared authority models.
"""
from datetime import datetime
from decimal import Decimal
from typing import Annotated, Literal
from uuid import UUID
from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, model_validator


class PatchContract(BaseModel):
    model_config = ConfigDict(extra='forbid', frozen=True, strict=True,
                              validate_default=True, allow_inf_nan=False)


Ref = Annotated[str, Field(min_length=1, max_length=128, pattern=r'^\S+$')]
Exact = Annotated[str, Field(pattern=r'^-?(?:0|[1-9][0-9]*)(?:\.[0-9]+)?$', max_length=100)]
Nonnegative = Annotated[str, Field(pattern=r'^(?:0|[1-9][0-9]*)(?:\.[0-9]+)?$', max_length=100)]
Grade = Literal['DELIVERY_GRADE_0_FOUNDATIONAL', 'DELIVERY_GRADE_1_STANDARD']


class PhysiologicalContext(PatchContract):
    menstrual_phase: Literal['FOLLICULAR','OVULATORY','LUTEAL','MENSTRUAL','NOT_APPLICABLE','UNKNOWN']
    cycle_day: Annotated[int, Field(ge=1)] | None = None
    fasting_state: Literal['FASTING','NONFASTING','UNKNOWN']
    fasting_hours: Nonnegative | None = None
    specimen_code: Ref
    sampling_protocol_ref: Ref
    # Actual observed time is held by the observation; protocol is not a timestamp.


class Tier2BConfirmation(PatchContract):
    evidence_kind: Literal['REPORT_REGION','CHRONIC_HISTORY_PERIOD']
    user_confirmation_receipt_ref: Ref
    confirmed_at: AwareDatetime
    source_sha256: Annotated[str, Field(pattern=r'^[0-9a-f]{64}$')]
    ocr_check_receipt_ref: Ref | None = None
    vlm_check_receipt_ref: Ref | None = None
    source_region_ref: Ref | None = None

    @model_validator(mode='after')
    def report_proof(self):
        if self.evidence_kind=='REPORT_REGION' and not all((self.ocr_check_receipt_ref,self.vlm_check_receipt_ref,self.source_region_ref)):
            raise ValueError('Tier2B report requires OCR + VLM + confirmed original region')
        return self


class TelemetryPoint(PatchContract):
    measured_at: AwareDatetime
    value: Exact | None
    quality_flag: Literal['VALID','SUSPECT','MISSING'] = 'VALID'

    @model_validator(mode='after')
    def missing_is_not_zero(self):
        if (self.value is None)!=(self.quality_flag=='MISSING'):raise ValueError('missing telemetry value must be NULL')
        return self


class TelemetryBatch(PatchContract):
    contract_kind: Literal['M02_TELEMETRY_BATCH'] = 'M02_TELEMETRY_BATCH'
    tenant_id: UUID
    subject_person_id: UUID
    batch_ref: UUID
    device_stream_ref: Ref
    metric_code: Literal['CGM_GLUCOSE_RAW','HEART_RATE_RAW','HRV_RAW']
    unit: Ref
    source_ref: Ref
    points: tuple[TelemetryPoint, ...] = Field(min_length=1,max_length=5000)

    @model_validator(mode='after')
    def distinct_observations(self):
        if len({p.measured_at for p in self.points})!=len(self.points):
            raise ValueError('duplicate device observations in batch')
        return self


class TelemetryAggregateProposal(PatchContract):
    contract_kind: Literal['M07_TELEMETRY_AGGREGATE'] = 'M07_TELEMETRY_AGGREGATE'
    tenant_id: UUID
    subject_person_id: UUID
    metric_code: Literal['CGM_TIR_24H','POSTPRANDIAL_AUC','HRV_NOCTURNAL_RMSSD','CRITICAL_TELEMETRY_EVENT']
    window_from: AwareDatetime
    window_until: AwareDatetime
    telemetry_batch_refs: tuple[UUID,...] = Field(min_length=1)
    input_manifest_sha256: Annotated[str, Field(pattern=r'^[0-9a-f]{64}$')]
    algorithm_release_ref: Ref
    m08_rule_eval_receipt_ref: Ref
    calculation_receipt_ref: UUID
    result: Exact
    unit: Ref
    valid_points: Annotated[int,Field(ge=1)]
    expected_points: Annotated[int,Field(ge=1)]
    critical: bool = False

    @model_validator(mode='after')
    def aggregate_window(self):
        if self.window_until<=self.window_from or self.valid_points>self.expected_points:
            raise ValueError('invalid aggregation window or coverage')
        if self.critical!=(self.metric_code=='CRITICAL_TELEMETRY_EVENT'):
            raise ValueError('critical event must carry the critical metric discriminator')
        return self


class BaselineObservation(PatchContract):
    fact_version_ref: UUID
    observed_at: AwareDatetime
    value: Exact
    unit: Ref
    assay_method_code: Ref
    physiological_context: PhysiologicalContext


class LongitudinalChangeRequest(PatchContract):
    contract_kind: Literal['M07_LONGITUDINAL_CHANGE'] = 'M07_LONGITUDINAL_CHANGE'
    tenant_id: UUID
    subject_person_id: UUID
    previous: BaselineObservation
    current: BaselineObservation
    baseline: tuple[BaselineObservation,...] = Field(max_length=1000)
    baseline_from: AwareDatetime
    baseline_until: AwareDatetime
    minimum_baseline_points: Annotated[int,Field(ge=2,le=1000)]
    # Coefficients are fractions, never percentage numbers. z is policy supplied.
    cv_a: Nonnegative | None
    cv_i: Nonnegative | None
    z_score: Nonnegative | None
    rcv_model: Literal['SYMMETRIC_GAUSSIAN','REQUIRES_LOG_ASYMMETRIC']
    variation_source_ref: Ref | None
    policy_release_ref: Ref
    comparability_receipt_ref: Ref

    @model_validator(mode='after')
    def baseline_window(self):
        if not self.baseline_from<self.baseline_until<=self.current.observed_at or self.previous.observed_at>=self.current.observed_at:
            raise ValueError('invalid time order or baseline leakage')
        if self.current.fact_version_ref in {x.fact_version_ref for x in self.baseline}:
            raise ValueError('current result cannot enter its own baseline')
        if len({x.fact_version_ref for x in self.baseline})!=len(self.baseline):
            raise ValueError('duplicate baseline observation')
        if any(not self.baseline_from<=x.observed_at<self.baseline_until for x in self.baseline):
            raise ValueError('baseline outside policy window')
        if self.z_score is not None and Decimal(self.z_score)<=0:raise ValueError('z must be positive')
        return self


class LongitudinalChangeReceipt(PatchContract):
    contract_kind: Literal['M07_LONGITUDINAL_CHANGE_RECEIPT'] = 'M07_LONGITUDINAL_CHANGE_RECEIPT'
    input_fact_version_refs: tuple[UUID,...] = Field(min_length=2)
    policy_release_ref: Ref
    variation_source_ref: Ref | None
    status: Literal['PASS','WAIT_RULE','WAIT_INPUT','NOT_COMPARABLE','NOT_APPLICABLE']
    reason_code: Ref
    change_fraction: Exact | None
    baseline_mean: Exact | None
    baseline_sd: Nonnegative | None
    rcv_fraction: Nonnegative | None
    statistically_significant: bool | None
    clinical_significance: Literal['REQUIRES_M08_RULE_EVAL'] = 'REQUIRES_M08_RULE_EVAL'
    causal_inference: Literal[False] = False

    @model_validator(mode='after')
    def blocked_results(self):
        values=(self.change_fraction,self.baseline_mean,self.baseline_sd,self.rcv_fraction,self.statistically_significant)
        if self.status=='PASS' and any(x is None for x in values):raise ValueError('PASS requires complete longitudinal result')
        if self.status!='PASS' and any(x is not None for x in values):raise ValueError('blocked RCV carries no usable result')
        return self


class DeliveryEligibilityRequest(PatchContract):
    contract_kind: Literal['M02_DELIVERY_ELIGIBILITY'] = 'M02_DELIVERY_ELIGIBILITY'
    tenant_id: UUID
    subject_person_id: UUID
    fact_version_refs: tuple[UUID,...] = Field(min_length=1)
    requested_grade: Grade
    source_tiers: tuple[Ref,...] = Field(min_length=1)
    action_codes: tuple[Literal['FOUNDATIONAL_DIET','HYDRATION_ROUTINE','SLEEP_ROUTINE','LIFESTYLE_MICROSTEP','STANDARD_PLAN'],...] = Field(min_length=1)
    current_authorization: bool
    facts_current_conflict_free: bool
    source_and_confirmation_verified: bool
    policy_current: bool
    m08_status: Literal['CLEAR','RED_FLAG','ABSOLUTE_CONTRAINDICATION','UNKNOWN']
    m08_receipt_ref: Ref
    policy_release_ref: Ref

    @model_validator(mode='after')
    def grade_scope(self):
        if self.requested_grade=='DELIVERY_GRADE_0_FOUNDATIONAL' and 'STANDARD_PLAN' in self.action_codes:
            raise ValueError('grade 0 is limited to foundational actions')
        return self


class SamplingTimingRequirement(PatchContract):
    requirement_code: Literal['WAKE_WINDOW','CLOCK_WINDOW','CYCLE_DAYS','FASTING','SUPPLEMENT_WASHOUT']
    instruction: Annotated[str,Field(min_length=1,max_length=240)]
    # Structured values and units are supplied by the released assay/lab protocol.
    lower: Nonnegative
    upper: Nonnegative
    unit: Literal['MINUTES_AFTER_WAKE','LOCAL_HOUR','CYCLE_DAY','HOUR','DAY']
    timezone: Ref | None = None
    substance_code: Ref | None = None
    clinician_clearance_ref: Ref | None = None
    protocol_release_ref: Ref

    @model_validator(mode='after')
    def timing_units(self):
        if Decimal(self.lower)>Decimal(self.upper):raise ValueError('reversed timing window')
        allowed={'WAKE_WINDOW':'MINUTES_AFTER_WAKE','CLOCK_WINDOW':'LOCAL_HOUR','CYCLE_DAYS':'CYCLE_DAY','FASTING':'HOUR','SUPPLEMENT_WASHOUT':'DAY'}
        if self.unit!=allowed[self.requirement_code]:raise ValueError('timing unit mismatch')
        if self.requirement_code=='CLOCK_WINDOW' and (not self.timezone or Decimal(self.upper)>24):raise ValueError('local clock requires timezone and hour bounds')
        if self.requirement_code=='CYCLE_DAYS' and (Decimal(self.lower)<1 or any(Decimal(x)%1 for x in (self.lower,self.upper))):raise ValueError('cycle days must be positive integers')
        if self.requirement_code=='SUPPLEMENT_WASHOUT' and not (self.substance_code and self.clinician_clearance_ref):
            raise ValueError('no autonomous supplement discontinuation')
        return self


class InvestigationItem(PatchContract):
    panel_code: Ref
    hypothesis_refs: tuple[UUID,...] = Field(min_length=1)
    rationale_code: Ref
    assay_method_code: Ref
    evidence_release_ref: Ref
    sampling_requirements: tuple[SamplingTimingRequirement,...] = Field(min_length=1)
    repeat_after_weeks: Annotated[int,Field(ge=1,le=104)] | None = None
    repeat_anchor: Literal['INTERVENTION_STARTED','LAST_SAMPLE'] | None = None
    repeat_anchor_ref: Ref | None = None
    scheduling_state: Literal['NEEDS_ANCHOR','READY_TO_SCHEDULE']
    scheduled_window_from: AwareDatetime | None = None
    scheduled_window_until: AwareDatetime | None = None

    @model_validator(mode='after')
    def schedule(self):
        if self.repeat_after_weeks is not None and not (self.repeat_anchor and self.repeat_anchor_ref):
            raise ValueError('repeat interval requires an explicit real anchor')
        a,b=self.scheduled_window_from,self.scheduled_window_until
        if self.scheduling_state=='READY_TO_SCHEDULE' and (a is None or b is None or b<=a):raise ValueError('schedule needs a resolved physiological anchor')
        if self.scheduling_state=='NEEDS_ANCHOR' and (a is not None or b is not None):raise ValueError('unknown anchor cannot invent calendar dates')
        return self


class NextBestInvestigationOrder(PatchContract):
    contract_kind: Literal['NEXT_BEST_INVESTIGATION_ORDER'] = 'NEXT_BEST_INVESTIGATION_ORDER'
    tenant_id: UUID
    subject_person_id: UUID
    order_ref: UUID
    task_ref: UUID
    rule_release_ref: Ref
    m08_receipt_ref: Ref
    hypothesis_refs: tuple[UUID,...] = Field(min_length=1)
    missing_evidence_codes: tuple[Ref,...]
    status: Literal['DRAFT_RECOMMENDATION','WAIT_RULE','HOLD']
    items: tuple[InvestigationItem,...]
    executable_lab_order: Literal[False] = False

    @model_validator(mode='after')
    def recommendation(self):
        if (self.status=='DRAFT_RECOMMENDATION')!=bool(self.items):raise ValueError('blocked order has no actionable testing items')
        if self.status=='DRAFT_RECOMMENDATION' and len(self.hypothesis_refs)<2 and not self.missing_evidence_codes:raise ValueError('investigation requires a differential or evidence gap')
        if any(not set(x.hypothesis_refs)<=set(self.hypothesis_refs) for x in self.items):raise ValueError('unbound hypothesis rationale')
        return self


class InvestigationRule(PatchContract):
    rule_ref: Ref
    hypothesis_codes: tuple[Ref,...]
    missing_evidence_codes: tuple[Ref,...]
    panel_code: Ref
    rationale_code: Ref
    assay_method_code: Ref
    evidence_release_ref: Ref
    sampling_requirements: tuple[SamplingTimingRequirement,...] = Field(min_length=1)
    repeat_after_weeks: Annotated[int,Field(ge=1,le=104)] | None
    repeat_anchor: Literal['INTERVENTION_STARTED','LAST_SAMPLE'] | None = None
    repeat_anchor_ref: Ref | None = None


AdherenceBarrierType = Literal['PHYSIOLOGICAL_DISCOMFORT','TASTE_OR_COOKING_FRICTION','SOCIAL_DINING_OUT','PSYCHOLOGICAL_STRESS_OVERLOAD']


class AdherenceBarrierAssessment(PatchContract):
    contract_kind: Literal['A01_ADHERENCE_BARRIER'] = 'A01_ADHERENCE_BARRIER'
    plan_version_ref: UUID
    assessment_ref: UUID
    barrier_type: AdherenceBarrierType | None
    answer_state: Literal['CONFIRMED','UNKNOWN','DECLINED','NO_RESPONSE']
    evidence_receipt_ref: Ref
    question_rounds: Annotated[int,Field(ge=0,le=1)]
    response_mode: Literal['MICRO_CARD','GENTLE_QUESTION']

    @model_validator(mode='after')
    def no_inferred_barrier(self):
        if (self.answer_state=='CONFIRMED')!=(self.barrier_type is not None):raise ValueError('barrier requires user confirmation')
        return self


class L1PromptBudget(PatchContract):
    contract_kind: Literal['L1_PROMPT_BUDGET'] = 'L1_PROMPT_BUDGET'
    static_cached_prefix_tokens: Annotated[int,Field(ge=0,le=2500)]
    dynamic_active_suffix_tokens: Annotated[int,Field(ge=0,le=2000)]
    prefix_release_ref: Ref
    prefix_sha256: Annotated[str,Field(pattern=r'^[0-9a-f]{64}$')]
    model_tokenizer_ref: Ref
    cache_state: Literal['HIT','MISS','UNSUPPORTED']
    patient_data_in_prefix: Literal[False] = False
    safety_context_complete: Literal[True] = True


class SBARReviewCard(PatchContract):
    contract_kind: Literal['M17_SBAR_CARD'] = 'M17_SBAR_CARD'
    plan_version_ref: UUID
    dependency_sha256: Annotated[str,Field(pattern=r'^[0-9a-f]{64}$')]
    m08_receipt_ref: Ref
    situation: Annotated[str,Field(min_length=1,max_length=180)]
    background: Annotated[str,Field(min_length=1,max_length=240)]
    assessment: Annotated[str,Field(min_length=1,max_length=240)]
    recommendation: Annotated[str,Field(min_length=1,max_length=180)]
    evidence_refs: tuple[Ref,...] = Field(min_length=1,max_length=12)
    blocking_reason_codes: tuple[Ref,...] = Field(max_length=12)

    @model_validator(mode='after')
    def compact_card(self):
        if sum(len(x) for x in (self.situation,self.background,self.assessment,self.recommendation))>800:raise ValueError('SBAR total text exceeds 800 characters')
        return self


class ReviewRoutingRequest(PatchContract):
    contract_kind: Literal['M17_REVIEW_ROUTING'] = 'M17_REVIEW_ROUTING'
    plan_version_ref: UUID
    m08_receipt_ref: Ref
    policy_release_ref: Ref
    primary_role: Literal['NUTRITIONIST','HEALTH_MANAGER']
    special_population_match: bool
    dssi_match: bool
    high_risk_supplement_match: bool
    safety_state: Literal['CLEAR','HOLD','UNKNOWN']
    # These are authenticated M08 output fields, never client-asserted flags.
