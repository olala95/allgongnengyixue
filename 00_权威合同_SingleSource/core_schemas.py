"""V1.4 candidate contracts. Validation is not authentication or clinical approval.

Pure contract definitions and bounded deterministic reference helpers only.
Do not deploy this module as the M01/HFG/M04 production implementation.
"""
from __future__ import annotations

from datetime import date, datetime, timezone
from decimal import Decimal
from enum import Enum
import hashlib
import json
from typing import Annotated, Literal, Union
from uuid import UUID

from pydantic import (
    AwareDatetime, BaseModel, ConfigDict, Field, TypeAdapter,
    field_validator, model_validator,
)

CONTRACT_VERSION = "1.4.0-candidate.4"
BASELINE_RELEASE = "ARCH-20261102-V1.4-CANDIDATE"


class Contract(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, strict=True,
                              validate_default=True, allow_inf_nan=False)


OpaqueValue = Annotated[str, Field(min_length=1, max_length=128, pattern=r"^\S+$")]


class SubjectRef(Contract):
    kind: Literal["SUBJECT"] = "SUBJECT"
    value: OpaqueValue


class AccountRef(Contract):
    kind: Literal["ACCOUNT"] = "ACCOUNT"
    value: OpaqueValue


class ActorRef(Contract):
    kind: Literal["ACTOR"] = "ACTOR"
    value: OpaqueValue


class PrincipalRef(Contract):
    kind: Literal["PRINCIPAL"] = "PRINCIPAL"
    value: OpaqueValue


class HumanIdentity(Contract):
    principal_kind: Literal["HUMAN_ACCOUNT"]
    principal_ref: PrincipalRef
    actor_ref: ActorRef
    account_ref: AccountRef
    session_ref: OpaqueValue
    provider_verified: Literal[True]
    expires_at: AwareDatetime


class ServiceIdentity(Contract):
    principal_kind: Literal["SERVICE"]
    principal_ref: PrincipalRef
    actor_ref: ActorRef
    service_ref: OpaqueValue
    workload_verified: Literal[True]
    expires_at: AwareDatetime
    on_behalf_of_actor_ref: ActorRef | None = None


Identity = Annotated[Union[HumanIdentity, ServiceIdentity],
                     Field(discriminator="principal_kind")]


class PublicIntent(Contract):
    contract_kind: Literal["PUBLIC_T0"]
    intent_code: Literal["GREETING", "GENERAL_EDUCATION"]
    # PUBLIC has no subject/account/session fields and cannot request health data.


class TrustedContext(Contract):
    contract_kind: Literal["TRUSTED_CONTEXT"]
    contract_version: Literal[CONTRACT_VERSION] = CONTRACT_VERSION
    tenant_id: UUID  # Authoritative data tenant, not an institution claim.
    subject_ref: SubjectRef
    subject_person_id: UUID  # Internal registry resolution, never a client credential.
    requesting_organization_ref: OpaqueValue | None = None
    identity: Identity
    purpose: OpaqueValue
    consent_ref: UUID
    consent_version: Annotated[int, Field(ge=1)]
    authorization_epoch: Annotated[int, Field(ge=1)]
    policy_release_ref: OpaqueValue
    eligibility_ref: OpaqueValue
    resource_version: Annotated[int, Field(ge=1)]
    allowed_scopes: Annotated[list[OpaqueValue], Field(min_length=1)]
    guard_receipt_ref: OpaqueValue
    expires_at: AwareDatetime


class SourceTier(str, Enum):
    TIER_1_CLINICIAN_VERIFIED = "TIER_1_CLINICIAN_VERIFIED"
    TIER_2_LAB_REPORT_VERIFIED = "TIER_2_LAB_REPORT_VERIFIED"
    TIER_2A_LAB_REPORT_VERIFIED = "TIER_2A_LAB_REPORT_VERIFIED"
    TIER_2B_USER_CONFIRMED_REPORT = "TIER_2B_USER_CONFIRMED_REPORT"
    TIER_3_WEARABLE_DEVICE = "TIER_3_WEARABLE_DEVICE"
    TIER_4_USER_SELF_REPORTED = "TIER_4_USER_SELF_REPORTED"


SOURCE_WEIGHTS = {
    SourceTier.TIER_1_CLINICIAN_VERIFIED: Decimal("1.00"),
    SourceTier.TIER_2_LAB_REPORT_VERIFIED: Decimal("0.95"),
    SourceTier.TIER_2A_LAB_REPORT_VERIFIED: Decimal("0.95"),
    SourceTier.TIER_2B_USER_CONFIRMED_REPORT: Decimal("0.80"),
    SourceTier.TIER_3_WEARABLE_DEVICE: Decimal("0.85"),
    SourceTier.TIER_4_USER_SELF_REPORTED: Decimal("0.60"),
}


from deep_patch_models import (
    PhysiologicalContext, Tier2BConfirmation, TelemetryBatch, TelemetryAggregateProposal,
    LongitudinalChangeRequest, DeliveryEligibilityRequest, NextBestInvestigationOrder,
    AdherenceBarrierAssessment, AdherenceBarrierType, L1PromptBudget, SBARReviewCard,
    ReviewRoutingRequest, Grade, SamplingTimingRequirement, InvestigationItem,
    InvestigationRule, LongitudinalChangeReceipt,
)


class FactVersion(Contract):
    contract_kind: Literal["FACT_VERSION"]
    record_kind: Literal["FACT"]
    tenant_id: UUID
    subject_person_id: UUID
    fact_id: UUID
    fact_version_id: UUID
    version_no: Annotated[int, Field(ge=1)]
    fact_type: Literal[
        "ANTHROPOMETRIC", "VITAL_SIGN", "LAB_RESULT", "SYMPTOM_REPORT",
        "MEDICATION_STATEMENT", "ALLERGY_STATEMENT", "CONDITION_HISTORY",
        "PREFERENCE", "LIFESTYLE_OBSERVATION", "DERIVED_VALUE",
    ]
    metric_code: OpaqueValue
    source_ref: OpaqueValue
    source_context_ref: OpaqueValue
    source_tier: SourceTier
    source_origin: OpaqueValue
    ingestion_method: OpaqueValue
    source_check_state: OpaqueValue
    asserted_by_actor_ref: ActorRef
    recorded_by_actor_ref: ActorRef
    submitted_by_actor_ref: ActorRef
    professional_review_ref: OpaqueValue | None = None
    effective_time: AwareDatetime | None
    effective_date: date | None = None
    effective_time_precision: Literal["YEAR", "MONTH", "DATE", "MINUTE", "SECOND", "UNKNOWN"]
    effective_period: str | None = None
    recorded_time: AwareDatetime
    valid_from: AwareDatetime | None
    valid_until: AwareDatetime | None
    ttl_policy_ref: UUID | None
    raw_value: str | None
    raw_unit: str | None
    normalized_value: Decimal | None
    normalized_unit: str | None
    unit_dictionary_version: OpaqueValue | None
    missing_reason: Literal[
        "UNKNOWN", "DECLINED", "NOT_ASKED", "NOT_PROVIDED",
        "NOT_APPLICABLE", "UNSUPPORTED_UNIT", "UNRESOLVED_VALUE",
    ] | None = None
    hfg_decision_ref: UUID
    payload_schema_ref: OpaqueValue
    panel_group_ref: OpaqueValue | None = None
    assay_method_code: OpaqueValue | None = None
    lab_ref_low: Decimal | None = None
    lab_ref_high: Decimal | None = None
    functional_opt_low: Decimal | None = None
    functional_opt_high: Decimal | None = None
    abnormal_flag: Literal['NORMAL','LOW','HIGH','CRITICAL_LOW','CRITICAL_HIGH','POSITIVE'] | None = None
    structured_payload_json: dict = Field(default_factory=dict)
    physiological_context: PhysiologicalContext | None = None
    tier2b_confirmation: Tier2BConfirmation | None = None
    observation_granularity: Literal['DISCRETE','WINDOW_AGGREGATE','CRITICAL_EVENT'] = 'DISCRETE'
    aggregation_receipt_ref: OpaqueValue | None = None
    # Structured payload is source data, never AI diagnoses or reasoning.


    @field_validator("normalized_value", "lab_ref_low", "lab_ref_high", "functional_opt_low", "functional_opt_high", mode="before")
    @classmethod
    def decimal_only(cls, v):
        if isinstance(v, (float, bool)):
            raise ValueError("authority values require Decimal or decimal strings")
        if isinstance(v, str):
            v = Decimal(v)
        if isinstance(v, Decimal) and not v.is_finite():
            raise ValueError("non-finite value")
        return v

    @model_validator(mode="after")
    def invariant(self):
        if self.metric_code in {'CGM_GLUCOSE_RAW','HEART_RATE_RAW','HRV_RAW'} or self.ingestion_method=='HIGH_FREQUENCY_RAW':
            raise ValueError('high frequency raw points belong only in telemetry')
        if self.observation_granularity!='DISCRETE' and (self.fact_type!='DERIVED_VALUE' or not self.aggregation_receipt_ref):
            raise ValueError('telemetry-derived fact requires M07 aggregation receipt')
        if self.metric_code in {'CGM_TIR_24H','POSTPRANDIAL_AUC','HRV_NOCTURNAL_RMSSD','CRITICAL_TELEMETRY_EVENT'} and self.observation_granularity=='DISCRETE':
            raise ValueError('aggregate metric cannot bypass the M07 window contract')
        for low,high in [(self.lab_ref_low,self.lab_ref_high),(self.functional_opt_low,self.functional_opt_high)]:
            if low is not None and high is not None and low>high:raise ValueError('reversed reference interval')
        if any(x is not None for x in (self.lab_ref_low,self.lab_ref_high,self.functional_opt_low,self.functional_opt_high)) and not (self.normalized_unit and self.assay_method_code):
            raise ValueError('reference intervals require matching unit and assay')
        if {'hypothesis','ai_inference','reasoning_trace'} & self.structured_payload_json.keys():
            raise ValueError('AI hypotheses are not structured source payload')
        json.dumps(self.structured_payload_json,allow_nan=False)
        if self.source_tier==SourceTier.TIER_2B_USER_CONFIRMED_REPORT:
            if self.tier2b_confirmation is None:raise ValueError('Tier2B requires confirmation provenance')
            history=self.tier2b_confirmation.evidence_kind=='CHRONIC_HISTORY_PERIOD'
            if history and (self.fact_type!='CONDITION_HISTORY' or self.effective_time_precision not in {'YEAR','MONTH'}):
                raise ValueError('coarse Tier2B statement is chronic history only')
            expected='USER_CONFIRMED_HISTORY_PERIOD' if history else 'USER_CONFIRMED_REPORT_REGION'
            if self.source_check_state!=expected:raise ValueError('Tier2B check state mismatch')
        elif self.tier2b_confirmation is not None:raise ValueError('confirmation proof requires Tier2B')
        if self.effective_time_precision in {'YEAR','MONTH'}:
            import re
            pattern=r'\d{4}' if self.effective_time_precision=='YEAR' else r'\d{4}-(?:0[1-9]|1[0-2])'
            if not self.effective_period or not re.fullmatch(pattern,self.effective_period) or int(self.effective_period[:4])<1 or self.effective_time is not None or self.effective_date is not None:
                raise ValueError('coarse time must not invent date or timestamp')
        elif self.effective_period is not None:raise ValueError('period is only for YEAR/MONTH')
        if self.effective_time_precision == "DATE":
            if self.effective_date is None or self.effective_time is not None:
                raise ValueError("date-only evidence cannot invent a sampling timestamp")
        elif self.effective_time_precision in {"MINUTE", "SECOND"}:
            if self.effective_time is None:
                raise ValueError("known timestamp precision requires effective_time")
        elif self.effective_time_precision=="UNKNOWN" and (self.effective_time is not None or self.effective_date is not None):
            raise ValueError("UNKNOWN precision cannot carry an invented effective time")
        if self.valid_until is not None:
            if self.valid_from is None or self.valid_until <= self.valid_from:
                raise ValueError("invalid validity interval")
        if self.ttl_policy_ref is None and (self.valid_from or self.valid_until):
            raise ValueError("TTL bounds need a policy reference")
        if self.source_tier == SourceTier.TIER_1_CLINICIAN_VERIFIED and not self.professional_review_ref:
            raise ValueError("tier 1 requires a version-bound professional review")
        if self.source_tier in {SourceTier.TIER_2_LAB_REPORT_VERIFIED, SourceTier.TIER_2A_LAB_REPORT_VERIFIED} and self.source_check_state != "SOURCE_AUTHENTICITY_CHECKED":
            raise ValueError("tier 2 cannot be inferred from OCR or user confirmation")
        if self.normalized_value is not None:
            if self.missing_reason is not None or not self.normalized_unit or not self.unit_dictionary_version:
                raise ValueError("normalized values require unit provenance and no missing flag")
        elif self.missing_reason is None:
            raise ValueError("missing numeric values require explicit semantics")
        return self


class ClinicalHypothesis(Contract):
    contract_kind: Literal["HYPOTHESIS"]
    record_kind: Literal["HYPOTHESIS"]
    tenant_id: UUID
    subject_person_id: UUID
    hypothesis_id: UUID
    task_id: UUID
    hypothesis_version: Annotated[int, Field(ge=1)]
    hypothesis_code: OpaqueValue
    evidence_version_refs: Annotated[list[UUID], Field(min_length=1)]
    knowledge_release_refs: Annotated[list[OpaqueValue], Field(min_length=1)]
    rule_release_ref: OpaqueValue
    status: Literal["PROPOSED", "NEEDS_REVIEW", "REJECTED", "SUPERSEDED"]
    created_at: AwareDatetime
    # An approved professional assertion must be independently proposed to HFG.
    # It is not an automatic promotion of this object into a fact.


class RuntimeBudget(Contract):
    contract_kind: Literal["RUNTIME_BUDGET"]
    max_steps_per_turn: Annotated[int, Field(ge=1, le=6)] = 6
    max_tool_calls_per_node: Annotated[int, Field(ge=1, le=3)] = 3
    max_semantic_repairs: Annotated[int, Field(ge=0, le=1)] = 1
    max_natural_language_question_rounds: Annotated[int, Field(ge=0, le=3)] = 3
    steps_used: Annotated[int, Field(ge=0)] = 0
    node_tool_calls_used: Annotated[int, Field(ge=0)] = 0
    semantic_repairs_used: Annotated[int, Field(ge=0)] = 0
    natural_language_question_rounds_used: Annotated[int, Field(ge=0)] = 0
    turn_id: UUID
    budget_version: Annotated[int, Field(ge=1)]

    @model_validator(mode="after")
    def usage_within_limits(self):
        pairs = [(self.steps_used, self.max_steps_per_turn),
                 (self.node_tool_calls_used, self.max_tool_calls_per_node),
                 (self.semantic_repairs_used, self.max_semantic_repairs),
                 (self.natural_language_question_rounds_used,
                  self.max_natural_language_question_rounds)]
        if any(used > limit for used, limit in pairs):
            raise ValueError("budget exceeded")
        return self


class RouterInput(Contract):
    contract_kind: Literal["ROUTER_INPUT"]
    intent: Literal["GENERAL", "CHECK_IN", "STATUS_QUERY", "LOCAL_SUBSTITUTION",
                    "ADHERENCE_ADJUSTMENT", "NEW_REPORT", "NEW_PLAN",
                    "MULTISYSTEM_ANALYSIS", "ADVERSE_EVENT", "UNKNOWN"]
    mode: Literal["T0_PUBLIC", "T0_AUTHORIZED_SUMMARY", "T1_PERSONALIZED"]
    safety_status: Literal["CLEAR", "RED_FLAG", "POTENTIAL", "UNAVAILABLE"]
    authorization_current: bool
    rules_available: bool
    dependency_conflict: bool
    special_population: bool


def route_request(r: RouterInput) -> tuple[str, str]:
    """Fixed precedence. Complexity never grants authorization or activates T1."""
    if r.safety_status == "RED_FLAG":
        return "STOP_AND_ROUTE", "SAFETY_RED_FLAG"
    if r.safety_status in {"POTENTIAL", "UNAVAILABLE"}:
        if not (r.intent == "GENERAL" and r.mode == "T0_PUBLIC"):
            return "HOLD", "SAFETY_NOT_CLEARED"
    if r.mode != "T0_PUBLIC" and not r.authorization_current:
        return "DENY", "AUTHORIZATION_NOT_CURRENT"
    if r.mode == "T0_PUBLIC" and r.intent != "GENERAL":
        return "DENY", "PUBLIC_CANNOT_ACCESS_HEALTH_RESOURCES"
    if r.dependency_conflict:
        return "HOLD", "DEPENDENCY_CONFLICT"
    if r.mode == "T1_PERSONALIZED" and not r.rules_available:
        return "WAIT_RULE", "RULE_UNAVAILABLE"
    if r.intent in {"NEW_REPORT", "NEW_PLAN", "MULTISYSTEM_ANALYSIS", "ADVERSE_EVENT", "UNKNOWN"}:
        return "L3", "SLOW_PATH_REQUIRED"
    if r.mode == "T1_PERSONALIZED" and r.special_population:
        return "L3", "SPECIAL_POPULATION_REVIEW"
    if r.intent in {"LOCAL_SUBSTITUTION", "ADHERENCE_ADJUSTMENT"}:
        return "L2", "DETERMINISTIC_LOCAL_RECALCULATION"
    if r.mode == "T1_PERSONALIZED":
        return "L3", "PERSONALIZED_ACTION_NEEDS_FULL_GUARDS"
    return "L1", "NO_PERSONALIZED_SIDE_EFFECT"


PEV_EDGES = {
    "RECEIVED": {"GUARDED", "DENIED", "SAFETY_HOLD", "CANCELLED"},
    "GUARDED": {"ROUTED", "WAIT_RULE", "CANCELLED"},
    "ROUTED": {"PLANNING", "EXECUTING", "WAIT_USER", "CANCELLED"},
    "PLANNING": {"EXECUTING", "WAIT_USER", "WAIT_RULE", "HITL", "CANCELLED"},
    "EXECUTING": {"VERIFYING", "WAIT_EXTERNAL", "HITL", "CANCELLED"},
    "VERIFYING": {"REPAIRING", "WAIT_PROFESSIONAL", "WAIT_CONFIRMATION", "SUCCEEDED", "HITL", "CANCELLED"},
    "REPAIRING": {"EXECUTING", "HITL", "CANCELLED"},
    "WAIT_USER": {"GUARDED", "HITL", "CANCELLED"},
    "WAIT_EXTERNAL": {"GUARDED", "HITL", "CANCELLED"},
    "WAIT_RULE": {"GUARDED", "HITL", "CANCELLED"},
    "WAIT_PROFESSIONAL": {"GUARDED", "HITL", "CANCELLED"},
    "WAIT_CONFIRMATION": {"GUARDED", "CANCELLED"},
    "SAFETY_HOLD": {"HITL", "CANCELLED"},
    "HITL": {"GUARDED", "CANCELLED"},
    "DENIED": set(), "CANCELLED": set(), "SUCCEEDED": set(),
}


def assert_transition(old: str, new: str) -> None:
    if new not in PEV_EDGES.get(old, set()):
        raise ValueError(f"illegal PEV transition {old}->{new}")


def canonical_tool_hash(*, tenant_id: UUID, subject_person_id: UUID,
                        task_id: UUID, turn_id: UUID, tool_name: str,
                        tool_version: str, canonical_args: dict) -> str:
    """PY_JSON_V1: sorted keys, exact strings, no floats/nonfinite/UUID objects.

    Validate args with the tool schema first. Cross-language implementations must
    pass the same golden cases; this is not an assertion of RFC8785 compliance.
    """
    def check(x):
        if x is None or type(x) in (str, int, bool):
            return
        if type(x) is list:
            for v in x: check(v)
            return
        if type(x) is dict and all(type(k) is str for k in x):
            for v in x.values(): check(v)
            return
        raise ValueError("canonical args require JSON primitives; decimals are schema strings")
    check(canonical_args)
    payload = {"canonicalizer": "PY_JSON_V1", "tenant_id": str(tenant_id),
               "subject_person_id": str(subject_person_id), "task_id": str(task_id),
               "turn_id": str(turn_id), "tool_name": tool_name,
               "tool_version": tool_version, "args": canonical_args}
    raw = json.dumps(payload, ensure_ascii=False, sort_keys=True,
                     separators=(",", ":"), allow_nan=False).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


class FreshnessPolicy(Contract):
    contract_kind: Literal["FRESHNESS_POLICY"]
    policy_id: UUID
    purpose: OpaqueValue
    metric_code: OpaqueValue
    source_tier: SourceTier
    approval_status: Literal["PROPOSED", "APPROVED", "REVOKED"]
    enabled: bool
    ttl_seconds: Annotated[int, Field(gt=0)] | None
    half_life_seconds: Annotated[int, Field(gt=0)] | None = None
    no_expiry: bool = False
    time_basis: Literal['PRECISE_SAMPLE','USER_CONFIRMATION'] = 'PRECISE_SAMPLE'
    professional_approval_ref: OpaqueValue | None = None

    @model_validator(mode="after")
    def policy_gate(self):
        if self.time_basis=='USER_CONFIRMATION' and (self.source_tier!=SourceTier.TIER_2B_USER_CONFIRMED_REPORT or self.purpose!='DELIVERY_GRADE_0_FOUNDATIONAL'):
            raise ValueError('confirmation age policy is Grade0 Tier2B only, never sample rejuvenation')
        if self.no_expiry == (self.ttl_seconds is not None):
            raise ValueError("choose finite TTL or explicitly approved no-expiry")
        if self.enabled and (self.approval_status != "APPROVED" or not self.professional_approval_ref):
            raise ValueError("unapproved freshness policy cannot be enabled")
        return self


def freshness(policy: FreshnessPolicy, effective_time: datetime, at: datetime) -> str:
    if not policy.enabled or policy.approval_status != "APPROVED":
        return "WAIT_RULE"
    if effective_time.tzinfo is None or at.tzinfo is None:
        raise ValueError("aware times required")
    age = (at - effective_time).total_seconds()
    if age < 0:
        return "UNKNOWN"
    return "FRESH" if policy.no_expiry or age < policy.ttl_seconds else "EXPIRED"


class OutboundPrompt(Contract):
    contract_kind: Literal["OUTBOUND_PROMPT"]
    # A short-lived task alias, never the internal subject_person_id.
    subject_alias: UUID
    intent_code: OpaqueValue
    allowed_slots: dict[str, str]
    export_consent_ref: UUID
    guard_receipt_ref: OpaqueValue
    scrubber_release_ref: OpaqueValue
    unstructured_text_present: Literal[False]

    @field_validator("allowed_slots")
    @classmethod
    def allowlist_only(cls, slots):
        allowed = {"metric_code", "normalized_value", "normalized_unit",
                   "broad_age_band", "approved_evidence_ref", "population_rule_code"}
        if set(slots) - allowed:
            raise ValueError("outbound field outside approved allowlist")
        # This schema is a gate, not a claim that regex can anonymize free text.
        import re
        for value in slots.values():
            if re.search(r"(?<!\d)(?:1[3-9]\d{9}|\d{17}[\dXx])(?!\d)", value):
                raise ValueError("direct identifier pattern found")
            if len(value) > 128 or not value.isascii():
                raise ValueError("free text needs a separately approved PII scrubber")
        if "metric_code" in slots and not re.fullmatch(r"[A-Z][A-Z0-9_.:-]{0,63}", slots['metric_code']):
            raise ValueError("metric_code must be registry code, not free text")
        if "normalized_value" in slots:
            try:
                if not Decimal(slots['normalized_value']).is_finite():
                    raise ValueError('nonfinite outbound number')
            except Exception as e:
                raise ValueError('outbound number must be an exact decimal string') from e
        if "normalized_unit" in slots and not re.fullmatch(r"[A-Za-z0-9%/._-]{1,24}",slots['normalized_unit']):
            raise ValueError('unit must be a validated unit code')
        if "broad_age_band" in slots and slots['broad_age_band'] not in {"CHILD","ADOLESCENT","ADULT","OLDER_ADULT","UNKNOWN"}:
            raise ValueError('age must be an approved broad band')
        return slots


class T1ActivationEvidence(Contract):
    contract_kind: Literal["T1_ACTIVATION_EVIDENCE"]
    current_plan_version_ref: UUID
    verified_plan_version_ref: UUID
    reviewed_plan_version_ref: UUID
    confirmed_plan_version_ref: UUID
    authorization_current: bool
    deterministic_verification_passed: bool
    professional_approved: bool
    reviewer_scope_and_credentials_current: bool
    conflict_of_interest_clear: bool
    user_or_guardian_confirmed: bool
    dependency_versions_current: bool
    safety_holds_clear: bool

    def may_activate(self) -> bool:
        versions = {self.current_plan_version_ref, self.verified_plan_version_ref,
                    self.reviewed_plan_version_ref, self.confirmed_plan_version_ref}
        return len(versions) == 1 and all([
            self.authorization_current, self.deterministic_verification_passed,
            self.professional_approved, self.reviewer_scope_and_credentials_current,
            self.conflict_of_interest_clear, self.user_or_guardian_confirmed,
            self.dependency_versions_current, self.safety_holds_clear,
        ])


class ActionExecutionContract(Contract):
    contract_kind: Literal["ACTION_EXECUTION"]
    action_code: Literal["RED_FLAG_SCREEN", "POPULATION_GATE", "DSSI_CHECK", "DRI_UL_CHECK",
                         "NUTRIENT_ARITHMETIC", "MEAL_SOLVER", "EVENT_IDEMPOTENCY",
                         "INTAKE_EXTRACTION", "TERM_ALIGNMENT", "EVIDENCE_EXPLANATION",
                         "COOKING_PROSE", "EMPATHIC_COMMUNICATION"]
    executor_kind: Literal["DETERMINISTIC_RULE", "DETERMINISTIC_CALCULATOR",
                           "MATH_SOLVER", "DATABASE_COMMAND", "CONTROLLED_LLM"]
    implementation_release_ref: OpaqueValue
    rule_release_ref: OpaqueValue | None = None

    @model_validator(mode="after")
    def enforce_executor_boundary(self):
        fixed = {"RED_FLAG_SCREEN": "DETERMINISTIC_RULE", "POPULATION_GATE": "DETERMINISTIC_RULE",
                 "DSSI_CHECK": "DETERMINISTIC_RULE", "DRI_UL_CHECK": "DETERMINISTIC_RULE",
                 "NUTRIENT_ARITHMETIC": "DETERMINISTIC_CALCULATOR", "MEAL_SOLVER": "MATH_SOLVER",
                 "EVENT_IDEMPOTENCY": "DATABASE_COMMAND"}
        expected = fixed.get(self.action_code, "CONTROLLED_LLM")
        if self.executor_kind != expected:
            raise ValueError("executor violates the deterministic/LLM boundary")
        if expected == "DETERMINISTIC_RULE" and not self.rule_release_ref:
            raise ValueError("WAIT_RULE: a released safety policy is mandatory")
        return self


class M08RuleRelease(Contract):
    contract_kind: Literal['M08_RULE_RELEASE'] = 'M08_RULE_RELEASE'
    tenant_id: UUID
    release_ref: OpaqueValue
    release_version: Annotated[int, Field(ge=1)]
    baseline_release_ref: Literal[BASELINE_RELEASE] = BASELINE_RELEASE
    manifest_sha256: Annotated[str, Field(pattern=r'^[0-9a-f]{64}$')]
    engine_contract_version: Literal['M08-1.0'] = 'M08-1.0'
    environment_scope: Literal['SYNTHETIC_DEV_SANDBOX_ONLY', 'PRODUCTION']
    approval_status: Literal['PROPOSED', 'SYNTHETIC_TEST_FIXTURE', 'APPROVED']
    enabled: bool = False
    professional_approval_refs: tuple[OpaqueValue, ...] = ()
    signature_ref: OpaqueValue | None = None
    valid_from: AwareDatetime
    valid_until: AwareDatetime
    created_by_actor_ref: OpaqueValue

    @model_validator(mode='after')
    def release_gate(self):
        synthetic=self.environment_scope=='SYNTHETIC_DEV_SANDBOX_ONLY'
        if synthetic != (self.approval_status=='SYNTHETIC_TEST_FIXTURE'):
            raise ValueError('scope and approval status disagree')
        if self.valid_until<=self.valid_from or (synthetic and self.enabled):
            raise ValueError('invalid release activation or interval')
        if self.enabled and (self.approval_status!='APPROVED' or not self.professional_approval_refs or not self.signature_ref):
            raise ValueError('production publication requires independent approval and signature')
        return self


class M08RuleDefinition(Contract):
    """Registry row and its exact typed subtype row are committed together."""
    tenant_id: UUID
    release_ref: OpaqueValue
    rule_id: OpaqueValue
    rule_version: Annotated[int, Field(ge=1)]
    source_refs: tuple[OpaqueValue, ...] = Field(min_length=1)
    payload_schema_ref: OpaqueValue
    spec_sha256: Annotated[str, Field(pattern=r'^[0-9a-f]{64}$')]


class M08RedFlagRule(M08RuleDefinition):
    contract_kind: Literal['M08_RED_FLAG_RULE'] = 'M08_RED_FLAG_RULE'
    signal_code: OpaqueValue
    emergency_route_code: OpaqueValue = 'LOCAL_EMERGENCY'
    predicate: dict[str, str]


class M08SpecialPopulationGate(M08RuleDefinition):
    contract_kind: Literal['M08_POPULATION_GATE'] = 'M08_POPULATION_GATE'
    population_tag: Literal['CHILD_ADOLESCENT','PERINATAL','COMPLEX_CHRONIC','POLYPHARMACY','SEVERE_HEPATIC_RENAL']
    predicate: dict[str, str | int | tuple[str, ...]]
    forbidden_actions: tuple[OpaqueValue, ...]
    required_roles: tuple[OpaqueValue, ...] = Field(min_length=1, json_schema_extra={'uniqueItems': True})
    hard_boundary_codes: tuple[OpaqueValue, ...] = ()
    role_bindings: dict[str, str] = Field(default_factory=dict)


class M08DSSIRule(M08RuleDefinition):
    contract_kind: Literal['M08_DSSI_RULE'] = 'M08_DSSI_RULE'
    drug_atc: Annotated[str, Field(pattern=r'^[A-Z][0-9]{2}[A-Z]{2}[0-9]{2}$')]
    drug_name: OpaqueValue
    ingredient_code: OpaqueValue
    route: OpaqueValue
    formulation_scope: OpaqueValue
    severity: Literal['ABSOLUTE_BLOCK','SERIOUS','MODERATE_WINDOW']
    before_seconds: Annotated[int, Field(gt=0)] | None = None
    after_seconds: Annotated[int, Field(gt=0)] | None = None
    dose_trigger: Decimal | None = None
    dose_unit: OpaqueValue | None = None
    required_roles: tuple[OpaqueValue, ...] = Field(min_length=1, json_schema_extra={'uniqueItems': True})

    @model_validator(mode='after')
    def window_gate(self):
        if ((self.severity=='MODERATE_WINDOW' and (self.before_seconds is None or self.after_seconds is None)) or
            (self.severity!='MODERATE_WINDOW' and (self.before_seconds is not None or self.after_seconds is not None))):
            raise ValueError('moderate rules require directional windows')
        if (self.dose_trigger is None)!=(self.dose_unit is None) or (self.dose_trigger is not None and self.dose_trigger<0):
            raise ValueError('dose trigger and unit must match')
        return self


class M08NutrientULBound(M08RuleDefinition):
    contract_kind: Literal['M08_UL_BOUND'] = 'M08_UL_BOUND'
    nutrient_code: OpaqueValue
    chemical_form: OpaqueValue
    jurisdiction: OpaqueValue
    age_min_years: Annotated[int, Field(ge=0)]
    age_max_years_exclusive: Annotated[int, Field(gt=0)]
    life_stage: OpaqueValue
    ul_value: Annotated[Decimal, Field(gt=0)] | None
    absence_reason: OpaqueValue | None = None
    unit: OpaqueValue
    basis: Literal['TOTAL','SUPPLEMENT_FORTIFIED','SUPPLEMENT_MEDICATION']
    window_seconds: Annotated[int, Field(gt=0)]

    @model_validator(mode='after')
    def ul_gate(self):
        if self.age_max_years_exclusive<=self.age_min_years or (self.ul_value is None)!=(self.absence_reason is not None):
            raise ValueError('UL interval or absence reason invalid')
        return self


class M08ActionEvidencePrecondition(M08RuleDefinition):
    contract_kind: Literal['M08_EVIDENCE_PRECONDITION'] = 'M08_EVIDENCE_PRECONDITION'
    action_code: OpaqueValue
    required_metrics: tuple[OpaqueValue, ...]
    require_medication_inventory: bool = False
    require_exposure_inventory: bool = False
    require_red_flag_screen: bool = False
    missing_status: Literal['HOLD_FOR_CLINICIAN'] = 'HOLD_FOR_CLINICIAN'


class M08MetricChangeRule(M08RuleDefinition):
    contract_kind: Literal['M08_METRIC_CHANGE_RULE'] = 'M08_METRIC_CHANGE_RULE'
    metric_code: OpaqueValue
    unit: OpaqueValue
    absolute_rate_ge: Annotated[Decimal, Field(gt=0)]
    min_interval_seconds: Annotated[int, Field(gt=0)]
    max_interval_seconds: Annotated[int, Field(gt=0)]

    @model_validator(mode='after')
    def comparable_window(self):
        if self.max_interval_seconds<self.min_interval_seconds:
            raise ValueError('invalid comparison window')
        return self


class M08FreshnessRule(M08RuleDefinition):
    contract_kind: Literal['M08_FRESHNESS_RULE'] = 'M08_FRESHNESS_RULE'
    metric_family: OpaqueValue
    purpose: OpaqueValue
    source_tier: OpaqueValue
    sample_context: OpaqueValue
    ttl_seconds: Annotated[int, Field(gt=0)] | None
    no_expiry: bool
    half_life_seconds: Annotated[int, Field(gt=0)] | None = None

    @model_validator(mode='after')
    def finite_or_no_expiry(self):
        if self.no_expiry==(self.ttl_seconds is not None):
            raise ValueError('choose finite TTL or explicit no-expiry')
        return self


class M08FactEvidence(Contract):
    """M02 decision_eligible projection; middleware must authenticate its receipt."""
    fact_version_ref: UUID
    metric_code: OpaqueValue
    value: str
    unit: str | None = None
    decision_eligible: bool
    eligibility_receipt_ref: OpaqueValue
    eligible_for_purpose: OpaqueValue
    eligibility_valid_until: AwareDatetime
    effective_time: AwareDatetime | None = None
    time_precision: Literal['SECOND', 'MINUTE', 'DATE', 'UNKNOWN'] = 'SECOND'
    source_tier: str = 'TIER_2_LAB_REPORT_VERIFIED'
    sample_context: str = 'SYNTHETIC_COMPARABLE_SAMPLE'


class M08Medication(Contract):
    item_ref: OpaqueValue
    standard_generic_name: OpaqueValue
    atc_code: OpaqueValue
    route: Literal['ORAL', 'OTHER'] = 'ORAL'
    formulation_ref: OpaqueValue
    scheduled_at: tuple[AwareDatetime, ...] = ()


M08ExactAmount = Annotated[str, Field(pattern=r'^(?:0|[1-9][0-9]{0,19})(?:\.[0-9]{1,12})?$')]


class M08Exposure(Contract):
    item_ref: OpaqueValue
    ingredient_code: OpaqueValue
    kind: Literal['FOOD', 'SUPPLEMENT', 'NUTRIENT']
    scheduled_at: tuple[AwareDatetime, ...] = ()
    daily_dose: M08ExactAmount | None = None
    dose_unit: str | None = None

    @field_validator('daily_dose')
    @classmethod
    def dose(cls, value):
        if value is not None and (not Decimal(value).is_finite() or Decimal(value) < 0):
            raise ValueError('finite nonnegative exact daily dose required')
        return value


class M08NutrientIntake(Contract):
    nutrient_code: OpaqueValue
    amount: M08ExactAmount
    unit: OpaqueValue
    chemical_form: OpaqueValue
    source_kind: Literal['FOOD', 'FORTIFIED', 'SUPPLEMENT', 'MEDICATION']

    @field_validator('amount')
    @classmethod
    def amount_decimal(cls, value):
        if not Decimal(value).is_finite() or Decimal(value) < 0:
            raise ValueError('finite nonnegative exact intake required')
        return value


class M08OrganBoundary(Contract):
    metric_code: Literal['PROTEIN', 'POTASSIUM', 'SODIUM', 'PHOSPHORUS']
    lower: M08ExactAmount
    upper: M08ExactAmount
    proposed: M08ExactAmount
    unit: OpaqueValue
    professional_order_ref: OpaqueValue
    order_plan_version_ref: UUID
    valid_until: AwareDatetime

    @model_validator(mode='after')
    def bounds(self):
        values = [Decimal(v) for v in (self.lower, self.upper, self.proposed)]
        if not all(v.is_finite() and v >= 0 for v in values) or values[0] > values[1]:
            raise ValueError('invalid organ boundary')
        return self


class M08SafetySignal(Contract):
    signal_code: OpaqueValue
    source_report_ref: OpaqueValue
    new_after_intervention: bool = False
    temporal_relation: Literal['AFTER', 'BEFORE', 'UNKNOWN'] = 'UNKNOWN'
    related_item_refs: tuple[OpaqueValue, ...] = ()


class M08RuleEvaluationRequest(Contract):
    contract_kind: Literal['M08_RULE_EVAL_REQUEST'] = 'M08_RULE_EVAL_REQUEST'
    tenant_id: UUID
    subject_person_id: UUID
    subject_ref: SubjectRef
    purpose: OpaqueValue
    authorization_epoch: Annotated[int, Field(ge=1)]
    guard_receipt_ref: OpaqueValue
    evaluation_idempotency_key: OpaqueValue
    caller: Literal['M04_PRE_GATE', 'M04_VERIFIER', 'M17_TECHNICAL_VERIFIER']
    as_of: AwareDatetime
    local_date: date
    timezone_name: Literal['Asia/Shanghai'] = 'Asia/Shanghai'
    plan_version_ref: UUID
    action_ref: OpaqueValue
    action_code: Literal['NUTRITION_PLAN', 'SUPPLEMENT_START', 'MEDICATION_CHANGE', 'CHECK_IN']
    action_features: tuple[Literal['WEIGHT_LOSS_DEFICIT', 'FASTING', 'KETO', 'HIGH_PROTEIN',
                                   'UNAPPROVED_SUPPLEMENT', 'MEDICATION_CHANGE'], ...] = ()
    rule_release_ref: OpaqueValue
    rule_manifest_sha256: Annotated[str, Field(pattern=r'^[0-9a-f]{64}$')]
    facts: tuple[M08FactEvidence, ...]
    medications: tuple[M08Medication, ...] = ()
    exposures: tuple[M08Exposure, ...] = ()
    nutrient_intakes: tuple[M08NutrientIntake, ...] = ()
    organ_boundaries: tuple[M08OrganBoundary, ...] = ()
    safety_signals: tuple[M08SafetySignal, ...] = ()
    medication_inventory_complete: bool = False
    exposure_inventory_complete: bool = False
    red_flag_screen_complete: bool = False
    nutrient_inventory_complete: bool = False
    nutrient_window_seconds: Literal[86400] = 86400
    jurisdiction: OpaqueValue = 'US_FNB_REFERENCE_FIXTURE_NOT_CN_DRI'


M08Status = Literal['PASS', 'HOLD_FOR_CLINICIAN', 'BLOCK_CONTRAINDICATED',
                    'EMERGENCY_REDIRECT', 'WAIT_RULE']


class M08ReviewAttestation(Contract):
    """M17 verified projection; a schema object alone is never a credential."""
    contract_kind: Literal['M08_REVIEW_ATTESTATION'] = 'M08_REVIEW_ATTESTATION'
    professional_review_decision_ref: OpaqueValue
    review_work_item_ref: OpaqueValue
    reviewer_actor_ref: ActorRef
    technical_verifier_actor_ref: ActorRef
    roles: tuple[OpaqueValue, ...] = Field(min_length=1)
    qualification_refs: tuple[OpaqueValue, ...] = Field(min_length=1)
    allowed_action_codes: tuple[OpaqueValue, ...]
    jurisdiction: OpaqueValue
    plan_version_ref: UUID
    rule_release_ref: OpaqueValue
    rule_manifest_sha256: Annotated[str, Field(pattern=r'^[0-9a-f]{64}$')]
    evidence_input_sha256: Annotated[str, Field(pattern=r'^[0-9a-f]{64}$')]
    decision: Literal['APPROVED', 'REJECTED', 'REFERRED', 'NEEDS_REVISION']
    coi_clear: bool
    valid_until: AwareDatetime


def m08_review_roles_satisfied(*, required_roles: tuple[str, ...], reviews: tuple[M08ReviewAttestation, ...],
        verified_decision_refs: tuple[str, ...], plan_version_ref: UUID, rule_release_ref: str,
        rule_manifest_sha256: str, evidence_input_sha256: str, action_code: str,
        jurisdiction: str, at: datetime) -> bool:
    """All role requirements are conjunctive. Does not lift any M08 blocking status.

    verified_decision_refs must come from the authenticated M17 Port, not a body.
    Technical and professional independence/COI need external verification too.
    """
    roles=set()
    for r in reviews:
        if (r.professional_review_decision_ref in verified_decision_refs and r.decision=='APPROVED' and
            r.coi_clear and r.valid_until>at and r.reviewer_actor_ref!=r.technical_verifier_actor_ref and
            r.plan_version_ref==plan_version_ref and r.rule_release_ref==rule_release_ref and
            r.rule_manifest_sha256==rule_manifest_sha256 and r.evidence_input_sha256==evidence_input_sha256 and
            action_code in r.allowed_action_codes and r.jurisdiction==jurisdiction):
            roles.update(r.roles)
    return set(required_roles)<=roles


class M08RuleMatch(Contract):
    rule_id: OpaqueValue
    rule_version: Annotated[int, Field(ge=1)]
    status: M08Status
    reason_code: OpaqueValue
    blocking_path: Annotated[str, Field(pattern=r'^/')]
    required_roles: tuple[OpaqueValue, ...] = ()
    affected_item_refs: tuple[OpaqueValue, ...] = ()
    required_metric_code: OpaqueValue | None = None


class M08RuleEvaluationReceipt(Contract):
    contract_kind: Literal['M08_RULE_EVAL_RECEIPT'] = 'M08_RULE_EVAL_RECEIPT'
    rule_eval_receipt_ref: Annotated[str, Field(pattern=r'^m08eval:sha256:[0-9a-f]{64}$')]
    input_sha256: Annotated[str, Field(pattern=r'^[0-9a-f]{64}$')]
    output_sha256: Annotated[str, Field(pattern=r'^[0-9a-f]{64}$')]
    engine_version: Literal['M08-REFERENCE-1.0.0'] = 'M08-REFERENCE-1.0.0'
    tenant_id: UUID
    subject_person_id: UUID
    plan_version_ref: UUID
    action_ref: OpaqueValue
    evaluated_at: AwareDatetime
    rule_release_ref: OpaqueValue
    rule_manifest_sha256: str
    status: M08Status
    matches: tuple[M08RuleMatch, ...]
    population_tags: tuple[OpaqueValue, ...]
    required_roles: tuple[OpaqueValue, ...]
    suspend_item_refs: tuple[OpaqueValue, ...]
    fact_version_refs: tuple[UUID, ...]
    safe_message_code: Literal['SAFETY_CHECK_PASSED', 'SEEK_EMERGENCY_HELP', 'PAUSE_AND_CONTACT_PROFESSIONAL', 'WAIT_FOR_RULE']
    production_usable: Literal[False] = False
    # Reference fixture receipts are immutable values, not signed/persisted grants.

    @model_validator(mode='after')
    def no_false_pass(self):
        if self.status == 'PASS' and self.matches:
            raise ValueError('PASS cannot carry blocking matches')
        if self.status != 'PASS' and not self.matches:
            raise ValueError('non-PASS requires exact blocking paths')
        return self


EvidenceTier = Literal['EVIDENCE_TIER_A', 'EVIDENCE_TIER_B', 'EVIDENCE_TIER_C']
GradeLevel = Literal['HIGH', 'MODERATE', 'LOW', 'VERY_LOW', 'NOT_ASSESSED']


class M16KGNode(Contract):
    contract_kind: Literal['M16_KG_NODE'] = 'M16_KG_NODE'
    tenant_id: UUID
    release_ref: OpaqueValue
    node_id: UUID
    canonical_code: OpaqueValue
    node_type: Literal['METABOLITE','ENZYME','GENE_LOCUS','COFACTOR','METRIC','MICROBIAL_TAXON',
                       'PHENOTYPE','INTERVENTION','REACTION','PROCESS','TRANSPORTER','SAFETY_CONDITION','HORMONE']
    label: Annotated[str, Field(min_length=1, max_length=256)]
    pathway_codes: tuple[OpaqueValue, ...] = Field(min_length=1)
    metric_code: OpaqueValue | None = None
    evidence_source_ref: OpaqueValue
    clinical_use: Literal['MECHANISTIC_CONTEXT_ONLY'] = 'MECHANISTIC_CONTEXT_ONLY'
    caution: str | None = None

    @model_validator(mode='after')
    def controlled_metric(self):
        if (self.node_type=='METRIC') != (self.metric_code is not None):
            raise ValueError('only controlled metric nodes carry a metric_code')
        return self


class M16KnowledgeRelease(Contract):
    contract_kind: Literal['M16_KNOWLEDGE_RELEASE'] = 'M16_KNOWLEDGE_RELEASE'
    tenant_id: UUID
    release_ref: OpaqueValue
    release_version: Annotated[int, Field(ge=1)]
    baseline_release_ref: Literal[BASELINE_RELEASE] = BASELINE_RELEASE
    environment_scope: Literal['PRODUCTION','SYNTHETIC_DEV_SANDBOX_ONLY']
    approval_status: Literal['PROPOSED','APPROVED','SYNTHETIC_TEST_FIXTURE']
    enabled: bool = False
    manifest_sha256: Annotated[str, Field(pattern=r'^[0-9a-f]{64}$')]
    manifest_artifact_ref: OpaqueValue
    expert_approval_refs: tuple[OpaqueValue, ...] = ()
    signature_ref: OpaqueValue | None = None
    valid_from: AwareDatetime
    valid_until: AwareDatetime

    @model_validator(mode='after')
    def release_gate(self):
        synthetic=self.environment_scope=='SYNTHETIC_DEV_SANDBOX_ONLY'
        if synthetic!=(self.approval_status=='SYNTHETIC_TEST_FIXTURE') or (synthetic and self.enabled) or self.valid_until<=self.valid_from:
            raise ValueError('invalid knowledge release scope or lifetime')
        if self.enabled and (self.approval_status!='APPROVED' or not self.signature_ref or not self.expert_approval_refs):
            raise ValueError('unapproved knowledge cannot be enabled')
        return self


class M16KGEdge(Contract):
    contract_kind: Literal['M16_KG_EDGE'] = 'M16_KG_EDGE'
    tenant_id: UUID
    release_ref: OpaqueValue
    edge_id: UUID
    from_node_id: UUID
    to_node_id: UUID
    relation_type: OpaqueValue
    pathway_code: OpaqueValue
    enzyme_node_id: UUID | None = None
    evidence_source_ref: OpaqueValue
    evidence_tier: EvidenceTier
    grade_level: GradeLevel
    edge_semantics: Literal['BIOCHEMICAL','ASSOCIATION','ACTION_PREREQUISITE','SAFETY_CONSTRAINT']
    condition_code: OpaqueValue | None = None
    m08_rule_binding_ref: OpaqueValue | None = None
    clinical_causality_claim: Literal[False] = False

    @model_validator(mode='after')
    def safety_authority(self):
        if self.edge_semantics in ('ACTION_PREREQUISITE','SAFETY_CONSTRAINT') and not self.m08_rule_binding_ref:
            raise ValueError('M16 safety edge must delegate to an explicit M08 binding')
        return self


class M16CanonicalChunk(Contract):
    contract_kind: Literal['M16_CANONICAL_CHUNK'] = 'M16_CANONICAL_CHUNK'
    tenant_id: UUID
    release_ref: OpaqueValue
    chunk_id: UUID
    source_ref: OpaqueValue
    source_version: OpaqueValue
    content: Annotated[str, Field(min_length=1, max_length=16000)]
    content_sha256: Annotated[str, Field(pattern=r'^[0-9a-f]{64}$')]
    study_design: Literal['CLINICAL_GUIDELINE','HUMAN_RCT','HUMAN_COHORT','HUMAN_ASSAY_VALIDATION',
                           'BIOCHEMICAL_MECHANISM','MECHANISTIC_REVIEW','MECHANISM_DATABASE','EXPERT_CONSENSUS','EXPERT_REFERENCE','SOCIETY_REFERENCE']
    evidence_tier: EvidenceTier
    grade_level: GradeLevel
    population_scope_codes: tuple[OpaqueValue, ...] = Field(min_length=1)
    exclusion_scope_codes: tuple[OpaqueValue, ...] = ()
    claim_scope_code: OpaqueValue
    jurisdiction: OpaqueValue
    language: OpaqueValue
    curation_decision_ref: OpaqueValue
    excerpt_locator: OpaqueValue
    non_personal_content: Literal[True]

    @model_validator(mode='after')
    def mechanism_not_clinical_tier(self):
        clinical={'CLINICAL_GUIDELINE','HUMAN_RCT','HUMAN_COHORT','HUMAN_ASSAY_VALIDATION'}
        if self.study_design not in clinical and self.evidence_tier!='EVIDENCE_TIER_C':
            raise ValueError('mechanism or consensus source cannot be promoted to A/B')
        if self.evidence_tier=='EVIDENCE_TIER_A' and self.study_design!='CLINICAL_GUIDELINE':
            raise ValueError('A requires an applicable clinical guideline claim')
        return self


class M16QuarantineEntry(Contract):
    contract_kind: Literal['M16_QUARANTINE_ENTRY'] = 'M16_QUARANTINE_ENTRY'
    quarantine_id: UUID
    source_url: Annotated[str, Field(min_length=1, max_length=2048)]
    content_sha256: Annotated[str, Field(pattern=r'^[0-9a-f]{64}$')]
    retrieval_policy_ref: OpaqueValue
    scrubber_receipt_ref: OpaqueValue
    fetched_at: AwareDatetime
    status: Literal['PENDING_EXPERT_CURATION'] = 'PENDING_EXPERT_CURATION'
    eligible_for_rag: Literal[False] = False
    executable_instructions_allowed: Literal[False] = False


class M16PathQuery(Contract):
    contract_kind: Literal['M16_PATH_QUERY'] = 'M16_PATH_QUERY'
    release_ref: OpaqueValue
    start_node_code: OpaqueValue
    pathway_code: Literal['ONE_CARBON','TCA_ENERGY','BIOTRANSFORMATION','TRYPTOPHAN','GUT_BRAIN','ENDOCRINE']
    direction: Literal['UPSTREAM','DOWNSTREAM']
    allowed_relations: tuple[OpaqueValue, ...] = Field(min_length=1)
    max_depth: Annotated[int, Field(ge=1, le=6)] = 3
    max_rows: Annotated[int, Field(ge=1, le=200)] = 100
    max_frontier: Annotated[int, Field(ge=1, le=1000)] = 1000
    max_expansions: Annotated[int, Field(ge=1, le=5000)] = 5000
    statement_timeout_ms: Annotated[int, Field(ge=1, le=1500)] = 1500
    include_action_constraints: bool = False


class M16RetrievalRequest(Contract):
    contract_kind: Literal['M16_RETRIEVAL_REQUEST'] = 'M16_RETRIEVAL_REQUEST'
    query_concept_codes: tuple[OpaqueValue, ...] = Field(min_length=1, max_length=32)
    knowledge_release_ref: OpaqueValue
    graph_release_ref: OpaqueValue
    retrieval_profile_ref: OpaqueValue
    population_scope_codes: tuple[OpaqueValue, ...] = Field(min_length=1)
    purpose: OpaqueValue
    top_k: Annotated[int, Field(ge=1, le=50)] = 10
    risk_class: Literal['HIGH','MEDIUM','LOW','UNKNOWN']
    m08_risk_receipt_ref: OpaqueValue
    export_scrubber_receipt_ref: OpaqueValue | None = None


class M16RetrievalHit(Contract):
    chunk_id: UUID
    release_ref: OpaqueValue
    source_ref: OpaqueValue
    source_version: OpaqueValue
    study_design: OpaqueValue
    grade_level: GradeLevel
    evidence_tier: EvidenceTier
    population_match_receipt_ref: OpaqueValue
    excerpt_locator: OpaqueValue
    lexical_rank: Annotated[int, Field(ge=1)] | None = None
    vector_rank: Annotated[int, Field(ge=1)] | None = None
    graph_path_edge_refs: tuple[UUID, ...] = ()
    source_kind: Literal['CANONICAL'] = 'CANONICAL'


class M16RetrievalReceipt(Contract):
    contract_kind: Literal['M16_RETRIEVAL_RECEIPT'] = 'M16_RETRIEVAL_RECEIPT'
    retrieval_receipt_ref: OpaqueValue
    status: Literal['HIT','OUT_OF_KB','HOLD_FOR_M17','WAIT_EXTENSION','WAIT_RELEASE','WAIT_CURATION','TRUNCATED']
    release_ref: OpaqueValue
    hits: tuple[M16RetrievalHit, ...] = ()
    quarantine_refs: tuple[UUID, ...] = ()
    coverage_reason_code: OpaqueValue

    @model_validator(mode='after')
    def no_quarantine_hits(self):
        if self.status=='HIT' and not self.hits:
            raise ValueError('HIT requires canonical evidence')
        if self.status in ('WAIT_RELEASE','WAIT_CURATION','HOLD_FOR_M17','WAIT_EXTENSION') and self.hits:
            raise ValueError('blocked retrieval cannot supply model evidence')
        return self


class M04PathwayHypothesisProposal(ClinicalHypothesis):
    contract_kind: Literal['M04_PATHWAY_HYPOTHESIS_PROPOSAL'] = 'M04_PATHWAY_HYPOTHESIS_PROPOSAL'
    pathway_code: OpaqueValue
    graph_path_edge_refs: tuple[UUID, ...] = Field(min_length=1)
    retrieval_receipt_ref: OpaqueValue
    m07_ratio_receipt_refs: tuple[OpaqueValue, ...] = ()
    m08_rule_eval_receipt_ref: OpaqueValue
    evidence_tier: EvidenceTier
    grade_level: GradeLevel
    independent_observation_groups: Annotated[int, Field(ge=1)]
    abnormality_severity: Literal['MILD','SIGNIFICANT','UNKNOWN']
    confidence_band: Literal['MECHANISM_ONLY','LOW','MODERATE','HIGH']
    intervention_target: Literal['NONE','SUPPLEMENT_CANDIDATE'] = 'NONE'
    alternative_explanation_refs: tuple[OpaqueValue, ...] = Field(min_length=1)
    is_diagnosis: Literal[False] = False

    @model_validator(mode='after')
    def no_single_marker_high_confidence(self):
        if self.independent_observation_groups>len(set(self.evidence_version_refs)):
            raise ValueError('independent groups cannot exceed distinct source fact versions')
        if self.evidence_tier=='EVIDENCE_TIER_C' and self.confidence_band not in ('MECHANISM_ONLY','LOW'):
            raise ValueError('mechanistic evidence cannot be promoted to clinical confidence')
        if self.confidence_band=='HIGH' and (self.independent_observation_groups<2 or self.abnormality_severity!='SIGNIFICANT'):
            raise ValueError('a single or mild abnormality cannot support HIGH confidence')
        if self.intervention_target=='SUPPLEMENT_CANDIDATE' and self.confidence_band=='HIGH' and self.grade_level not in ('HIGH','MODERATE'):
            raise ValueError('supplement candidate needs independently appraised applicable evidence')
        return self


# Source-backed candidate mapping, never an authority transfer or CR approval.
M03_FIELD_SOURCES = {
 'subject_ref':('M01','m01_subjects.subject_ref'),
 'subject_version':('M01','m01_subjects.subject_version'),
 'date_of_birth':('M02','m02_health_facts[metric_code=DOB].raw_value'),
 'age_years':('M02','m02_health_facts[metric_code=DOB].raw_value'),
 'latest_weight':('M02','m02_health_facts[metric_code=WEIGHT].normalized_value'),
 'latest_height':('M02','m02_health_facts[metric_code=HEIGHT].normalized_value'),
 'medication_statement_refs':('M02','m02_health_facts[fact_type=MEDICATION_STATEMENT].fact_version_id'),
 'allergy_statement_refs':('M02','m02_health_facts[fact_type=ALLERGY_STATEMENT].fact_version_id'),
 'condition_statement_refs':('M02','m02_health_facts[fact_type=CONDITION_HISTORY].fact_version_id'),
 'goal_version_refs':('M11','M11GoalPlanReadPort.goal_version_refs'),
 'active_plan_version_ref':('M11','M11GoalPlanReadPort.active_plan_version_ref'),
}


class M03ProjectedField(Contract):
    field_code: OpaqueValue
    source_owner: Literal['M01','M02','M11']
    source_field_path: OpaqueValue
    source_ref: OpaqueValue | None
    source_version_ref: OpaqueValue | None
    fact_version_refs: tuple[UUID, ...] = ()
    value: str | None = None
    reference_values: tuple[OpaqueValue, ...] = ()
    unit: str | None = None
    purpose: OpaqueValue
    freshness: Literal['CURRENT','HISTORICAL_ONLY','UNKNOWN','EXPIRED','UNAVAILABLE']
    missing_reason: Literal['UNKNOWN','NOT_PROVIDED','NOT_AUTHORIZED','SOURCE_UNAVAILABLE','CONFLICT_PENDING'] | None = None
    transform_code: Literal['IDENTITY','AGE_COMPLETED_YEARS_V1','REFERENCE_SET'] = 'IDENTITY'

    @model_validator(mode='after')
    def exact_source(self):
        if M03_FIELD_SOURCES.get(self.field_code)!=(self.source_owner,self.source_field_path):
            raise ValueError('unregistered or wrong-owner projection field')
        if self.missing_reason is None and (self.source_ref is None or self.source_version_ref is None):
            raise ValueError('a present value needs a real source and version')
        if self.source_owner=='M02' and not self.fact_version_refs and self.missing_reason is None:
            raise ValueError('health projection requires exact M02 versions')
        if self.missing_reason is not None and (self.value is not None or self.reference_values):
            raise ValueError('missing cannot masquerade as a value or negative statement')
        if self.field_code=='age_years' and self.transform_code!='AGE_COMPLETED_YEARS_V1':
            raise ValueError('age must retain its source date and transform version')
        return self


class M03PersonProfileProjection(Contract):
    contract_kind: Literal['M03_PERSON_PROFILE_PROJECTION'] = 'M03_PERSON_PROFILE_PROJECTION'
    projection_ref: OpaqueValue
    mapping_release_ref: Literal['M03-FIELD-MAP-1.0-CANDIDATE'] = 'M03-FIELD-MAP-1.0-CANDIDATE'
    tenant_id: UUID
    subject_ref: SubjectRef
    purpose: OpaqueValue
    authorization_epoch: Annotated[int, Field(ge=1)]
    guard_receipt_ref: OpaqueValue
    as_of: AwareDatetime
    known_at: AwareDatetime
    expires_at: AwareDatetime
    source_version_vector: tuple[OpaqueValue, ...] = Field(min_length=1)
    fields: tuple[M03ProjectedField, ...]
    rebuildable: Literal[True] = True
    writable: Literal[False] = False

    @model_validator(mode='after')
    def current_projection(self):
        if self.expires_at<=self.as_of or self.known_at>self.as_of:
            raise ValueError('invalid projection time window')
        if len({f.field_code for f in self.fields})!=len(self.fields) or any(f.purpose!=self.purpose for f in self.fields):
            raise ValueError('duplicate fields or mismatched purpose')
        return self


class M03TrendPoint(Contract):
    record_kind: Literal['FACT'] = 'FACT'
    fact_version_ref: UUID
    fact_id: UUID
    version_no: Annotated[int, Field(ge=1)]
    metric_code: OpaqueValue
    value: Decimal | None
    unit: str | None
    effective_time: AwareDatetime | None
    effective_date: date | None = None
    time_precision: Literal['SECOND','MINUTE','DATE','MONTH','YEAR','UNKNOWN']
    recorded_time: AwareDatetime
    sample_context: OpaqueValue
    decision_eligible: bool
    historical_display_allowed: bool
    current_lifecycle_state: Literal['ACCEPTED','CONFLICT_RESOLVED','CONFLICT_PENDING','WITHDRAWN','SUPERSEDED']


class M03TrendRequest(Contract):
    contract_kind: Literal['M03_TREND_REQUEST'] = 'M03_TREND_REQUEST'
    subject_ref: SubjectRef
    purpose: OpaqueValue
    metric_code: OpaqueValue
    effective_from: AwareDatetime
    effective_until: AwareDatetime
    known_at: AwareDatetime
    as_of: AwareDatetime
    mode: Literal['HISTORICAL_DISPLAY','CURRENT_DECISION']
    max_points: Annotated[int, Field(ge=2, le=500)] = 200
    m02_read_receipt_ref: OpaqueValue

    @model_validator(mode='after')
    def trend_window(self):
        if self.effective_until<=self.effective_from or self.known_at>self.as_of:
            raise ValueError('invalid bitemporal trend request')
        return self


class M07PathwayRatioReceipt(Contract):
    contract_kind: Literal['M07_PATHWAY_RATIO_RECEIPT'] = 'M07_PATHWAY_RATIO_RECEIPT'
    ratio_receipt_ref: OpaqueValue
    operator_code: Literal['KYN_TRP','SAM_SAH','LACTATE_PYRUVATE','FT3_RT3']
    operator_version: OpaqueValue
    fact_version_refs: tuple[UUID, UUID]
    unit_dictionary_release_ref: OpaqueValue
    sampling_comparability_receipt_ref: OpaqueValue
    normalized_unit: OpaqueValue
    scale_factor: M08ExactAmount = '1'
    result: Annotated[str, Field(pattern=r'^(?:0|[1-9][0-9]{0,49})(?:\.[0-9]{1,50})?$')] | None
    missing_reason: Literal['ZERO_DENOMINATOR','NOT_COMPARABLE','MISSING_INPUT','UNIT_UNRESOLVED'] | None
    clinical_significance: Literal['REQUIRES_M08_RULE_EVAL'] = 'REQUIRES_M08_RULE_EVAL'

    @model_validator(mode='after')
    def missing_ratio(self):
        if (self.result is None)!=(self.missing_reason is not None):raise ValueError('ratio NULL requires an explicit reason')
        if Decimal(self.scale_factor)<=0 or len(set(self.fact_version_refs))!=2:
            raise ValueError('ratio needs a positive scale and two distinct fact observations')
        return self


class M03TrendSummary(Contract):
    contract_kind: Literal['M03_TREND_SUMMARY'] = 'M03_TREND_SUMMARY'
    summary_ref: OpaqueValue
    subject_ref: SubjectRef
    purpose: OpaqueValue
    m02_read_receipt_ref: OpaqueValue
    authorization_epoch: Annotated[int, Field(ge=1)]
    known_at: AwareDatetime
    as_of: AwareDatetime
    source_fact_version_refs: tuple[UUID, ...]
    points: tuple[M03TrendPoint, ...] = Field(default=(), max_length=500)
    status: Literal['DESCRIPTIVE_ONLY','INSUFFICIENT','NOT_COMPARABLE','TRUNCATED']
    direction_code: Literal['INCREASED','DECREASED','UNCHANGED','UNDETERMINED']
    change_rate_decimal: str | None
    clinical_significance: Literal['REQUIRES_M08_RULE_EVAL'] = 'REQUIRES_M08_RULE_EVAL'
    causal_inference: Literal[False] = False
    action_authorization: Literal[False] = False

    @model_validator(mode='after')
    def descriptive_only(self):
        if self.known_at>self.as_of:raise ValueError('future known_at')
        if any(p.fact_version_ref not in self.source_fact_version_refs for p in self.points):
            raise ValueError('trend point outside the exact source version manifest')
        if self.change_rate_decimal is not None:
            if self.status!='DESCRIPTIVE_ONLY' or not Decimal(self.change_rate_decimal).is_finite():
                raise ValueError('a blocked trend cannot carry a numeric clinical result')
        return self


Sha256 = Annotated[str, Field(pattern=r'^[0-9a-f]{64}$')]
Amount = M08ExactAmount
HEALTH_DOMAINS = ('NUTRITION','GASTROINTESTINAL','SLEEP','EXERCISE','STRESS','REHABILITATION','MEDICAL_COLLABORATION','LIFE_STAGE')
HealthDomain = Literal['NUTRITION','GASTROINTESTINAL','SLEEP','EXERCISE','STRESS','REHABILITATION','MEDICAL_COLLABORATION','LIFE_STAGE']


class M07NutrientPer100g(Contract):
    nutrient_code: OpaqueValue
    unit: OpaqueValue
    amount: Amount | None
    lower_estimate: Amount | None = None
    upper_estimate: Amount | None = None
    data_state: Literal['MEASURED','ESTIMATED','MISSING']
    missing_reason: OpaqueValue | None = None
    source_ref: OpaqueValue

    @model_validator(mode='after')
    def known_not_zero(self):
        if (self.data_state=='MISSING')!=(self.amount is None) or (self.amount is None)!=(self.missing_reason is not None):
            raise ValueError('missing nutrient is not zero')
        if self.amount is not None:
            lo=Decimal(self.lower_estimate or self.amount);hi=Decimal(self.upper_estimate or self.amount)
            if not lo<=Decimal(self.amount)<=hi:raise ValueError('invalid nutrient uncertainty interval')
        elif self.lower_estimate is not None or self.upper_estimate is not None:raise ValueError('missing composition cannot carry a numeric uncertainty estimate')
        return self


class M07FoodNutritionCatalog(Contract):
    contract_kind: Literal['M07_FOOD_CATALOG'] = 'M07_FOOD_CATALOG'
    catalog_release_ref: OpaqueValue
    food_code: OpaqueValue
    food_version: Annotated[int, Field(ge=1)]
    food_name: Annotated[str, Field(min_length=1,max_length=256)]
    food_state: Literal['RAW','COOKED']
    composition_basis: Literal['PER_100G_EDIBLE'] = 'PER_100G_EDIBLE'
    edible_fraction: Amount
    nutrients: tuple[M07NutrientPer100g, ...] = Field(min_length=1)
    purine_mg_per100g: Amount | None = None
    oxalate_mg_per100g: Amount | None = None
    fodmap_level: Literal['LOW','MEDIUM','HIGH','DOSE_DEPENDENT','UNKNOWN']
    fodmap_serving_g: Amount | None = None
    gi_glucose100: Amount | None = None
    available_carbohydrate_g_per100g: Amount | None = None
    gl_per100g: Amount | None = None
    phytochemical_tags: tuple[OpaqueValue, ...] = ()
    allergen_codes: tuple[OpaqueValue, ...] = ()
    food_group_tags: tuple[OpaqueValue, ...] = ()
    source_ref: OpaqueValue
    source_version_ref: OpaqueValue

    @model_validator(mode='after')
    def composition_gate(self):
        if not Decimal(0)<Decimal(self.edible_fraction)<=1:raise ValueError('invalid edible fraction')
        if len({n.nutrient_code for n in self.nutrients})!=len(self.nutrients):raise ValueError('duplicate nutrient')
        if self.fodmap_level in ('LOW','MEDIUM','HIGH') and not self.fodmap_serving_g:
            raise ValueError('FODMAP classification requires a tested portion')
        if self.gl_per100g is not None:
            if self.gi_glucose100 is None or self.available_carbohydrate_g_per100g is None:
                raise ValueError('GL needs GI and available carbohydrate with the same basis')
        return self


class M07RetentionFactor(Contract):
    nutrient_code: OpaqueValue
    rho_cook: Amount
    source_ref: OpaqueValue

    @model_validator(mode='after')
    def true_retention(self):
        if Decimal(self.rho_cook)>1:raise ValueError('true loss-only retention cannot exceed 1; model added ingredients separately')
        return self


class M07CookingProfile(Contract):
    contract_kind: Literal['M07_COOKING_PROFILE'] = 'M07_COOKING_PROFILE'
    cooking_profile_ref: OpaqueValue
    catalog_release_ref: OpaqueValue
    food_code: OpaqueValue
    food_version: Annotated[int, Field(ge=1)]
    method_code: OpaqueValue
    yield_cooked_over_raw_edible: Amount
    retention_basis: Literal['TRUE_TOTAL_AMOUNT_LOSS_ONLY'] = 'TRUE_TOTAL_AMOUNT_LOSS_ONLY'
    retentions: tuple[M07RetentionFactor, ...]
    source_ref: OpaqueValue

    @model_validator(mode='after')
    def yield_gate(self):
        if Decimal(self.yield_cooked_over_raw_edible)<=0:raise ValueError('yield must be positive and may exceed 1')
        if len({r.nutrient_code for r in self.retentions})!=len(self.retentions):raise ValueError('duplicate retention factor')
        return self


class M07FactOperand(Contract):
    operand_code: OpaqueValue
    fact_version_id: UUID
    normalized_unit: OpaqueValue


class M07CalculationRequest(Contract):
    contract_kind: Literal['M07_CALCULATION_REQUEST'] = 'M07_CALCULATION_REQUEST'
    tenant_id: UUID
    subject_person_id: UUID
    operator_code: Literal['BMI','EGFR_CKD_EPI_2021_CR','HOMA1_IR','RMR_MIFFLIN_1990_SIMPLIFIED','TDEE','CHANGE_RATE','METABOLITE_RATIO','DAILY_NUTRIENT_BOUNDS']
    operator_release_ref: OpaqueValue
    fact_version_refs: tuple[UUID, ...] = Field(min_length=1)
    operand_bindings: tuple[M07FactOperand, ...] = Field(min_length=1)
    m02_eligibility_receipt_refs: tuple[OpaqueValue, ...] = Field(min_length=1)
    m08_applicability_receipt_ref: OpaqueValue
    unit_dictionary_release_ref: OpaqueValue
    purpose: OpaqueValue
    as_of: AwareDatetime
    canonical_input_sha256: Sha256
    rounding_policy_ref: OpaqueValue

    @model_validator(mode='after')
    def operand_provenance(self):
        if len({x.operand_code for x in self.operand_bindings})!=len(self.operand_bindings):raise ValueError('duplicate named operand')
        if {x.fact_version_id for x in self.operand_bindings}!=set(self.fact_version_refs):raise ValueError('bind each operand to the exact input fact set')
        return self


class M07CalculationReceipt(Contract):
    contract_kind: Literal['M07_CALCULATION_RECEIPT'] = 'M07_CALCULATION_RECEIPT'
    receipt_ref: UUID
    tenant_id: UUID
    subject_person_id: UUID
    operator_code: OpaqueValue
    operator_release_ref: OpaqueValue
    input_sha256: Sha256
    output_sha256: Sha256
    fact_version_refs: tuple[UUID, ...]
    telemetry_aggregate: TelemetryAggregateProposal | None = None
    status: Literal['PASS','WAIT_INPUT','WAIT_RULE','NOT_APPLICABLE','FAIL']
    result_decimal: str | None
    result_unit: OpaqueValue
    reason_code: OpaqueValue | None = None
    clinical_interpretation: Literal['REQUIRES_M08_OR_PROFESSIONAL_REVIEW'] = 'REQUIRES_M08_OR_PROFESSIONAL_REVIEW'

    @model_validator(mode='after')
    def numeric_result(self):
        a=self.telemetry_aggregate
        if a is not None and (self.status!='PASS' or a.tenant_id!=self.tenant_id or a.subject_person_id!=self.subject_person_id or
            a.calculation_receipt_ref!=self.receipt_ref or a.algorithm_release_ref!=self.operator_release_ref or
            a.metric_code!=self.operator_code or a.unit!=self.result_unit or self.result_decimal is None or Decimal(a.result)!=Decimal(self.result_decimal)):
            raise ValueError('calculation must bind the exact telemetry aggregate')
        if self.status=='PASS':
            if self.result_decimal is None or not Decimal(self.result_decimal).is_finite():raise ValueError('PASS requires a finite exact decimal string')
        elif self.result_decimal is not None:raise ValueError('blocked calculation cannot carry an actionable value')
        return self


class M07DerivedValueProposal(Contract):
    contract_kind: Literal['M07_DERIVED_VALUE_PROPOSAL'] = 'M07_DERIVED_VALUE_PROPOSAL'
    tenant_id: UUID
    subject_person_id: UUID
    proposal_ref: UUID
    record_kind: Literal['FACT'] = 'FACT'
    fact_type: Literal['DERIVED_VALUE'] = 'DERIVED_VALUE'
    metric_code: OpaqueValue
    normalized_value: Decimal
    normalized_unit: OpaqueValue
    calculation_receipt_ref: UUID
    input_fact_version_refs: tuple[UUID, ...]
    telemetry_aggregate: TelemetryAggregateProposal | None = None
    algorithm_release_ref: OpaqueValue
    source_tier: SourceTier
    submitted_by_actor_ref: ActorRef
    effective_time_policy_ref: OpaqueValue
    purpose: OpaqueValue
    idempotency_key: OpaqueValue
    expected_version: Annotated[int, Field(ge=0)]
    # This is an HFG proposal, never permission to INSERT a HealthFact.

    @model_validator(mode='after')
    def derived_input_kind(self):
        if not self.input_fact_version_refs and self.telemetry_aggregate is None:
            raise ValueError('derived proposal needs exact fact inputs or a telemetry aggregate')
        a=self.telemetry_aggregate
        if a is not None and (a.tenant_id!=self.tenant_id or a.subject_person_id!=self.subject_person_id or
            a.metric_code!=self.metric_code or Decimal(a.result)!=self.normalized_value or a.unit!=self.normalized_unit or
            a.calculation_receipt_ref!=self.calculation_receipt_ref or a.algorithm_release_ref!=self.algorithm_release_ref):
            raise ValueError('telemetry-derived proposal must bind the exact aggregate receipt')
        if a is not None and self.source_tier!=SourceTier.TIER_3_WEARABLE_DEVICE:
            raise ValueError('wearable aggregation cannot self-promote source tier')
        return self


class M09NutrientConstraint(Contract):
    constraint_id: OpaqueValue
    nutrient_code: OpaqueValue
    unit: OpaqueValue
    day_index: Annotated[int, Field(ge=1,le=14)]
    lower: Amount
    upper: Amount
    preferred_value: Amount | None = None
    owner: Literal['M07','M08']
    source_receipt_ref: OpaqueValue
    hard: Literal[True] = True
    intake_basis: Literal['SOLVER_FOOD_ONLY_RESIDUALIZED'] = 'SOLVER_FOOD_ONLY_RESIDUALIZED'

    @model_validator(mode='after')
    def ordered(self):
        if Decimal(self.lower)>Decimal(self.upper):raise ValueError('invalid individual interval; intersect distinct constraints without widening')
        if self.preferred_value is not None and not Decimal(self.lower)<=Decimal(self.preferred_value)<=Decimal(self.upper):
            raise ValueError('preferred value must lie inside its hard interval')
        return self


class M09ContainerSlot(Contract):
    slot_ref: OpaqueValue
    meal_ref: OpaqueValue
    day_index: Annotated[int, Field(ge=1,le=14)]
    container_ref: OpaqueValue
    row: Annotated[int, Field(ge=1,le=4)]
    column: Annotated[int, Field(ge=1,le=4)]
    fill_basis: Literal['RAW_EDIBLE_G','COOKED_EDIBLE_G']
    min_fill_g: Amount
    max_fill_g: Amount
    min_food_count: Annotated[int, Field(ge=0,le=8)] = 1
    max_food_count: Annotated[int, Field(ge=1,le=8)] = 1
    required_food_tag: OpaqueValue | None = None
    production_at: AwareDatetime
    consume_by: AwareDatetime

    @model_validator(mode='after')
    def slot_bounds(self):
        if Decimal(self.min_fill_g)>Decimal(self.max_fill_g) or self.min_food_count>self.max_food_count or self.consume_by<self.production_at:
            raise ValueError('invalid compartment or time bounds')
        return self


class M09ContainerLayout(Contract):
    container_ref: OpaqueValue
    layout_code: Literal['TWO_BY_TWO','MEAL_STRUCTURE','CUSTOM']
    rows: Annotated[int, Field(ge=1,le=4)]
    columns: Annotated[int, Field(ge=1,le=4)]

    @model_validator(mode='after')
    def layout_shape(self):
        if self.layout_code=='TWO_BY_TWO' and (self.rows,self.columns)!=(2,2):raise ValueError('2x2 means exactly four cells')
        return self


class M09MealShareConstraint(Contract):
    constraint_id: OpaqueValue
    day_index: Annotated[int, Field(ge=1,le=14)]
    meal_ref: OpaqueValue
    nutrient_code: OpaqueValue
    unit: OpaqueValue
    lower_fraction: Amount
    upper_fraction: Amount
    policy_receipt_ref: OpaqueValue
    hard: Literal[True] = True

    @model_validator(mode='after')
    def fractions(self):
        if not Decimal(self.lower_fraction)<=Decimal(self.upper_fraction)<=1:raise ValueError('invalid meal share')
        return self


class M09FoodCandidate(Contract):
    candidate_ref: OpaqueValue
    food: M07FoodNutritionCatalog
    cooking_profile: M07CookingProfile
    batch_ref: OpaqueValue
    available_from: AwareDatetime
    expires_at: AwareDatetime
    available_raw_edible_g: Amount
    gram_step: Literal[5,10]
    max_raw_edible_g_per_slot: Annotated[int, Field(ge=5,le=5000)]
    price_per_raw_edible_kg_minor: Annotated[int, Field(ge=0)]
    quality_release_ref: OpaqueValue
    preference_score: Annotated[int, Field(ge=0,le=100)] = 0
    pathway_score: Annotated[int, Field(ge=0,le=100)] = 0
    m16_scoring_policy_ref: OpaqueValue | None = None

    @model_validator(mode='after')
    def candidate_gate(self):
        f,p=self.food,self.cooking_profile
        if (f.catalog_release_ref,f.food_code,f.food_version)!=(p.catalog_release_ref,p.food_code,p.food_version):raise ValueError('cooking profile/catalog mismatch')
        if f.food_state!='RAW':raise ValueError('raw decision variables require raw-basis composition; no double cooking correction')
        if self.expires_at<=self.available_from or self.max_raw_edible_g_per_slot%self.gram_step:raise ValueError('invalid batch/step')
        if self.pathway_score and not self.m16_scoring_policy_ref:raise ValueError('pathway score needs an applicable released policy; no LLM reward invention')
        return self


class SolverRequest(Contract):
    contract_kind: Literal['M09_SOLVER_REQUEST'] = 'M09_SOLVER_REQUEST'
    request_ref: UUID
    tenant_id: UUID
    subject_person_id: UUID
    task_plan_version_ref: OpaqueValue
    candidate_plan_ref: OpaqueValue
    m07_target_receipt_ref: UUID
    m08_rule_eval_receipt_ref: OpaqueValue
    safety_constraint_sha256: Sha256
    input_fact_version_refs: tuple[UUID, ...]
    catalog_release_ref: OpaqueValue
    constraints: tuple[M09NutrientConstraint, ...] = Field(min_length=1)
    slots: tuple[M09ContainerSlot, ...] = Field(min_length=1,max_length=168)
    container_layouts: tuple[M09ContainerLayout, ...] = Field(min_length=1)
    meal_share_constraints: tuple[M09MealShareConstraint, ...] = ()
    candidates: tuple[M09FoodCandidate, ...] = Field(min_length=1,max_length=500)
    forbidden_food_codes: tuple[OpaqueValue, ...] = ()
    forbidden_allergen_codes: tuple[OpaqueValue, ...] = ()
    budget_minor: Annotated[int, Field(ge=0)]
    currency: OpaqueValue
    objective_policy_ref: OpaqueValue
    preference_weight: Annotated[int, Field(ge=0,le=100)] = 1
    pathway_weight: Annotated[int, Field(ge=0,le=100)] = 0
    backend: Literal['MILP','CP_SAT','EXHAUSTIVE_SYNTHETIC_ONLY']
    require_iis: bool = True
    solver_profile_ref: OpaqueValue
    max_wall_time_ms: Annotated[int, Field(ge=1,le=60000)] = 10000
    deterministic_seed: Annotated[int, Field(ge=0)] = 0
    as_of: AwareDatetime
    authorization_epoch: Annotated[int, Field(ge=1)]
    dependency_valid_until: AwareDatetime

    @model_validator(mode='after')
    def request_binding(self):
        layouts={x.container_ref:x for x in self.container_layouts}
        if len(layouts)!=len(self.container_layouts):raise ValueError('duplicate layout')
        cells=set();groups={}
        for s in self.slots:
            layout=layouts.get(s.container_ref)
            if not layout or s.row>layout.rows or s.column>layout.columns:raise ValueError('undeclared container cell')
            key=(s.day_index,s.meal_ref,s.container_ref,s.row,s.column)
            if key in cells:raise ValueError('duplicate container cell')
            cells.add(key);groups.setdefault(key[:3],set()).add((s.row,s.column))
        for (_,_,ref),grid in groups.items():
            layout=layouts[ref]
            if layout.layout_code=='TWO_BY_TWO' and grid!={(1,1),(1,2),(2,1),(2,2)}:raise ValueError('all four 2x2 compartments must be explicit')
        if any(not any(s.day_index==m.day_index and s.meal_ref==m.meal_ref for s in self.slots) for m in self.meal_share_constraints):raise ValueError('meal share references absent meal')
        if len({s.slot_ref for s in self.slots})!=len(self.slots):raise ValueError('duplicate slot')
        if len({x.candidate_ref for x in self.candidates})!=len(self.candidates):raise ValueError('duplicate candidate')
        if any(x.food.catalog_release_ref!=self.catalog_release_ref for x in self.candidates):raise ValueError('mixed catalogs')
        if self.backend!='MILP' and self.require_iis:raise ValueError('an IIS requires a reviewed MILP IIS adapter; other certificates retain their own names')
        if self.dependency_valid_until<=self.as_of:raise ValueError('expired solver dependencies')
        keys=[(x.food.food_code,x.food.food_version,x.batch_ref,x.cooking_profile.cooking_profile_ref) for x in self.candidates]
        if len(keys)!=len(set(keys)):raise ValueError('duplicate candidate identity')
        return self


class M09SolutionLine(Contract):
    line_ref: OpaqueValue
    slot_ref: OpaqueValue
    meal_ref: OpaqueValue
    day_index: Annotated[int, Field(ge=1,le=14)]
    food_code: OpaqueValue
    food_version: Annotated[int, Field(ge=1)]
    batch_ref: OpaqueValue
    cooking_profile_ref: OpaqueValue
    raw_edible_g: Amount
    cooked_edible_g: Amount
    gross_purchase_g: Amount


class M09NutrientTotal(Contract):
    day_index: Annotated[int, Field(ge=1,le=14)]
    nutrient_code: OpaqueValue
    unit: OpaqueValue
    amount: Amount


class M09InfeasibilityCertificate(Contract):
    certificate_type: Literal['MILP_IIS','CP_SAT_UNSAT_CORE','EXHAUSTIVE_SYNTHETIC_CERTIFICATE','NONE']
    model_sha256: Sha256
    conflicting_constraint_ids: tuple[OpaqueValue, ...]
    irreducible_verified: bool
    independent_verification_ref: OpaqueValue | None
    artifact_ref: OpaqueValue | None
    model_scope: Literal['DECLARED_INTEGER_MODEL_ONLY'] = 'DECLARED_INTEGER_MODEL_ONLY'

    @model_validator(mode='after')
    def proof_labels(self):
        if self.certificate_type=='MILP_IIS' and not (self.irreducible_verified and self.independent_verification_ref and self.conflicting_constraint_ids):
            raise ValueError('IIS must be verified irreducible, not a timeout/core label')
        if self.certificate_type=='CP_SAT_UNSAT_CORE' and self.irreducible_verified:raise ValueError('raw CP-SAT sufficient core is not an IIS')
        return self


class SolverSolution(Contract):
    contract_kind: Literal['M09_SOLVER_SOLUTION'] = 'M09_SOLVER_SOLUTION'
    solution_ref: UUID
    request_ref: UUID
    model_sha256: Sha256
    solution_sha256: Sha256
    status: Literal['OPTIMAL_CANDIDATE','FEASIBLE_CANDIDATE','RECALCULATED_FEASIBLE','INFEASIBLE','UNKNOWN','WAIT_EXTENSION','WAIT_INPUT']
    lines: tuple[M09SolutionLine, ...] = ()
    nutrient_totals: tuple[M09NutrientTotal, ...] = ()
    soft_deviation_by_constraint: dict[str,str] = Field(default_factory=dict)
    cost_minor_decimal: str | None = None
    m07_recalculation_receipt_ref: UUID | None = None
    infeasibility_certificate: M09InfeasibilityCertificate | None = None
    hard_constraints_relaxed: Literal[False] = False
    reason_code: OpaqueValue | None = None

    @model_validator(mode='after')
    def solution_gate(self):
        if self.status in ('OPTIMAL_CANDIDATE','FEASIBLE_CANDIDATE') and not self.lines:raise ValueError('feasible recipe needs actual compartment lines')
        if self.status=='RECALCULATED_FEASIBLE' and (not self.lines or not self.nutrient_totals or not self.m07_recalculation_receipt_ref):raise ValueError('recalculated solution requires independent M07 evidence')
        if self.status=='INFEASIBLE' and (self.lines or self.infeasibility_certificate is None or self.infeasibility_certificate.certificate_type=='NONE'):raise ValueError('infeasible output needs a certificate and no usable recipe')
        if self.status in ('UNKNOWN','WAIT_EXTENSION','WAIT_INPUT') and (self.lines or self.infeasibility_certificate is not None):raise ValueError('unknown or unavailable is not infeasibility')
        return self


class M11DomainSection(Contract):
    domain_code: HealthDomain
    applicability: Literal['IN_SCOPE','NOT_APPLICABLE']
    capability_contract_ref: OpaqueValue
    action_refs: tuple[OpaqueValue, ...]
    reason_code: OpaqueValue | None = None

    @model_validator(mode='after')
    def section_gate(self):
        if self.applicability=='IN_SCOPE' and not self.action_refs:raise ValueError('in-scope domain needs explicit registered actions')
        if self.applicability=='NOT_APPLICABLE' and (self.action_refs or not self.reason_code):raise ValueError('excluded domain needs a reason and no hidden actions')
        return self


class M11GoalVersion(Contract):
    contract_kind: Literal['M11_GOAL_VERSION'] = 'M11_GOAL_VERSION'
    tenant_id: UUID
    subject_person_id: UUID
    goal_id: UUID
    goal_version_ref: UUID
    version_no: Annotated[int, Field(ge=1)]
    source_goal_intent_ref: OpaqueValue
    content_sha256: Sha256
    goal_content_snapshot_ref: OpaqueValue
    objective_codes: tuple[OpaqueValue, ...] = Field(min_length=1)
    professional_scope_policy_ref: OpaqueValue


class HealthPlanVersion(Contract):
    contract_kind: Literal['M11_HEALTH_PLAN_VERSION'] = 'M11_HEALTH_PLAN_VERSION'
    tenant_id: UUID
    subject_person_id: UUID
    plan_id: UUID
    plan_version_ref: UUID
    version_no: Annotated[int, Field(ge=1)]
    parent_plan_version_ref: UUID | None = None
    goal_version_ref: UUID
    source_task_plan_version_ref: OpaqueValue
    content_sha256: Sha256
    dependency_sha256: Sha256
    plan_content_snapshot_ref: OpaqueValue
    dependency_snapshot_ref: OpaqueValue
    input_fact_version_refs: tuple[UUID, ...]
    rule_release_refs: tuple[OpaqueValue, ...] = Field(min_length=1)
    domain_sections: tuple[M11DomainSection, ...]
    solver_solution_ref: UUID | None = None
    created_at: AwareDatetime
    delivery_grade: Grade = 'DELIVERY_GRADE_1_STANDARD'
    initial_state: Literal['DRAFT'] = 'DRAFT'

    @model_validator(mode='after')
    def eight_domains(self):
        codes=[s.domain_code for s in self.domain_sections]
        if len(codes)!=8 or set(codes)!=set(HEALTH_DOMAINS):raise ValueError('declare all eight domains explicitly, with scope or exclusion reasons')
        if not any(s.applicability=='IN_SCOPE' for s in self.domain_sections):raise ValueError('empty plan cannot become T1')
        return self


class M17TechAssertion(Contract):
    assertion_code: OpaqueValue
    status: Literal['PASS','FAIL','NOT_APPLICABLE']
    blocking_path: Annotated[str, Field(min_length=1)] | None = None
    policy_release_ref: OpaqueValue
    reason_code: OpaqueValue | None = None


M17_REQUIRED_ASSERTIONS = ('VERIFIER_IDENTITY','OWNER_BOUNDARIES','AUTHORIZATION','DEPENDENCIES','M08_SAFETY','DOMAIN_COVERAGE','DOMAIN_ACTION_SCOPE')


class TechVerificationReceipt(Contract):
    contract_kind: Literal['M17_TECH_VERIFICATION_RECEIPT'] = 'M17_TECH_VERIFICATION_RECEIPT'
    receipt_ref: UUID
    tenant_id: UUID
    subject_person_id: UUID
    plan_version_ref: UUID
    plan_content_sha256: Sha256
    dependency_sha256: Sha256
    authorization_epoch: Annotated[int, Field(ge=1)]
    verifier_actor_ref: ActorRef
    planner_actor_ref: ActorRef
    implementation_release_ref: OpaqueValue
    independent_validation_evidence_ref: OpaqueValue
    domain_coverage: tuple[HealthDomain, ...] = Field(min_length=1, json_schema_extra={'uniqueItems': True})
    m07_recalculation_receipt_ref: UUID | None = None
    m08_rule_eval_receipt_ref: OpaqueValue
    assertions: tuple[M17TechAssertion, ...] = Field(min_length=1)
    status: Literal['PASS','FAIL']
    verified_at: AwareDatetime
    valid_until: AwareDatetime

    @model_validator(mode='after')
    def independent_verification(self):
        if self.verifier_actor_ref==self.planner_actor_ref or self.valid_until<=self.verified_at:raise ValueError('independence or lifetime violation')
        if len(set(self.domain_coverage))!=len(self.domain_coverage):raise ValueError('duplicate domain coverage')
        if self.status=='PASS' and any(a.status=='FAIL' for a in self.assertions):raise ValueError('PASS cannot hide a failed assertion')
        if self.status=='PASS' and not set(M17_REQUIRED_ASSERTIONS)<={a.assertion_code for a in self.assertions if a.status=='PASS'}:raise ValueError('PASS requires every mandatory verification assertion')
        if len({a.assertion_code for a in self.assertions})!=len(self.assertions):raise ValueError('duplicate verification assertion')
        if self.status=='FAIL' and not any(a.status=='FAIL' and a.blocking_path for a in self.assertions):raise ValueError('FAIL requires an exact blocking assertion')
        return self


class ReviewWorkItem(Contract):
    model_config = ConfigDict(json_schema_extra={
        'allOf': [{
            'if': {'properties': {'state': {'enum': ['ASSIGNED','IN_REVIEW','WAITING_FOR_INFO','PAUSED']}}, 'required': ['state']},
            'then': {
                'required': ['assigned_actor_ref','credential_verification_ref'],
                'properties': {
                    'assigned_actor_ref': {'$ref': '#/$defs/ActorRef'},
                    'credential_verification_ref': {'type': 'string', 'minLength': 1, 'maxLength': 128, 'pattern': r'^\S+$'}
                }
            }
        }]
    })
    contract_kind: Literal['M17_REVIEW_WORK_ITEM'] = 'M17_REVIEW_WORK_ITEM'
    work_item_ref: UUID
    tenant_id: UUID
    subject_person_id: UUID
    plan_version_ref: UUID
    tech_verification_receipt_ref: UUID
    tech_status: Literal['PASS'] = 'PASS'
    state: Literal['QUEUED','ASSIGNED','IN_REVIEW','WAITING_FOR_INFO','PAUSED','CLOSED','CANCELLED']
    work_item_version: Annotated[int, Field(ge=1)]
    required_roles: tuple[OpaqueValue, ...] = Field(min_length=1, json_schema_extra={'uniqueItems': True})
    domain_scope: tuple[HealthDomain, ...] = Field(min_length=1, json_schema_extra={'uniqueItems': True})
    requesting_organization_ref: OpaqueValue
    assigned_actor_ref: ActorRef | None = None
    credential_verification_ref: OpaqueValue | None = None

    @model_validator(mode='after')
    def assigned_identity(self):
        has_actor=bool(self.assigned_actor_ref)
        has_credential=bool(self.credential_verification_ref)
        if has_actor!=has_credential:raise ValueError('assignment actor and credential must be supplied together')
        if len(set(self.required_roles))!=len(self.required_roles):raise ValueError('duplicate required role')
        if len(set(self.domain_scope))!=len(self.domain_scope):raise ValueError('duplicate review domain')
        if self.state in ('ASSIGNED','IN_REVIEW','WAITING_FOR_INFO','PAUSED') and not (has_actor and has_credential):raise ValueError('assigned review requires an actor and credential')
        return self


class ProfessionalReviewDecision(Contract):
    contract_kind: Literal['M17_PROFESSIONAL_REVIEW_DECISION'] = 'M17_PROFESSIONAL_REVIEW_DECISION'
    decision_ref: UUID
    tenant_id: UUID
    subject_person_id: UUID
    work_item_ref: UUID
    decision_version: Annotated[int, Field(ge=1)]
    supersedes_decision_ref: UUID | None = None
    plan_version_ref: UUID
    plan_content_sha256: Sha256
    dependency_sha256: Sha256
    authorization_epoch: Annotated[int, Field(ge=1)]
    tech_verification_receipt_ref: UUID
    reviewer_actor_ref: ActorRef
    qualified_roles: tuple[OpaqueValue, ...] = Field(min_length=1)
    domain_scope: tuple[HealthDomain, ...] = Field(min_length=1)
    action_scope_codes: tuple[OpaqueValue, ...] = Field(min_length=1)
    credential_verification_ref: OpaqueValue
    jurisdiction: OpaqueValue
    coi_clear: bool
    decision: Literal['APPROVED','MODIFIED_AND_APPROVED','RETURNED','REJECTED','CLINICAL_REFERRAL']
    amendment_proposal_ref: OpaqueValue | None = None
    decided_at: AwareDatetime
    valid_until: AwareDatetime

    @model_validator(mode='after')
    def approval_is_version_specific(self):
        if self.valid_until<=self.decided_at:raise ValueError('invalid review lifetime')
        if self.decision=='MODIFIED_AND_APPROVED' and not self.amendment_proposal_ref:raise ValueError('modified approval must cause a new version proposal')
        if self.decision=='APPROVED' and self.amendment_proposal_ref:raise ValueError('changed content is not approved under the old version')
        if self.decision=='APPROVED' and not self.coi_clear:raise ValueError('approval requires conflict-of-interest clearance')
        return self


class M11UserConfirmation(Contract):
    contract_kind: Literal['M11_USER_CONFIRMATION'] = 'M11_USER_CONFIRMATION'
    confirmation_ref: UUID
    plan_version_ref: UUID
    plan_content_sha256: Sha256
    dependency_sha256: Sha256
    professional_approval_set_sha256: Sha256
    approved_decision_refs: tuple[UUID, ...] = Field(min_length=1)
    subject_ref: SubjectRef
    actor_ref: ActorRef
    signer_kind: Literal['SUBJECT','LEGAL_REPRESENTATIVE']
    representative_eligibility_ref: OpaqueValue | None = None
    authorization_epoch: Annotated[int, Field(ge=1)]
    confirmed_at: AwareDatetime
    valid_until: AwareDatetime

    @model_validator(mode='after')
    def confirmation_identity(self):
        if len(set(self.approved_decision_refs))!=len(self.approved_decision_refs):raise ValueError('duplicate approval reference')
        if self.signer_kind=='LEGAL_REPRESENTATIVE' and not self.representative_eligibility_ref:raise ValueError('guardian confirmation needs current verified authority')
        if self.valid_until<=self.confirmed_at:raise ValueError('invalid confirmation lifetime')
        return self


class K1ProductionGuardEvidence(Contract):
    contract_kind: Literal['K1_PRODUCTION_GUARD_EVIDENCE'] = 'K1_PRODUCTION_GUARD_EVIDENCE'
    plan_version_ref: UUID
    plan_content_sha256: Sha256
    solver_solution_sha256: Sha256
    entitlement_receipt_ref: OpaqueValue
    reservation_ref: OpaqueValue
    bom_version_ref: OpaqueValue
    batch_quality_receipt_refs: tuple[OpaqueValue, ...] = Field(min_length=1)
    expiry_check_receipt_ref: OpaqueValue
    safety_hold_check_receipt_ref: OpaqueValue
    authorization_epoch: Annotated[int, Field(ge=1)]
    checked_at: AwareDatetime
    valid_until: AwareDatetime
    production_idempotency_key: OpaqueValue
    # Referenced K1/entitlement authority, never payment-derived plan activation.

    @model_validator(mode='after')
    def production_evidence_lifetime(self):
        if self.valid_until<=self.checked_at:raise ValueError('expired production guard evidence')
        return self


CoreContract = Annotated[Union[
    TelemetryBatch, TelemetryAggregateProposal, LongitudinalChangeRequest, LongitudinalChangeReceipt,
    DeliveryEligibilityRequest, NextBestInvestigationOrder, AdherenceBarrierAssessment,
    L1PromptBudget, SBARReviewCard, ReviewRoutingRequest,
    PublicIntent, TrustedContext, FactVersion, ClinicalHypothesis, RuntimeBudget,
    RouterInput, FreshnessPolicy, OutboundPrompt, T1ActivationEvidence, ActionExecutionContract,
    M08RuleEvaluationRequest, M08RuleEvaluationReceipt,
    M08RuleRelease, M08RedFlagRule, M08SpecialPopulationGate, M08DSSIRule,
    M08NutrientULBound, M08ActionEvidencePrecondition,
    M08FreshnessRule, M08MetricChangeRule, M08ReviewAttestation,
    M16KGNode, M16KGEdge, M16KnowledgeRelease, M16CanonicalChunk, M16QuarantineEntry, M16PathQuery,
    M16RetrievalRequest, M16RetrievalReceipt, M04PathwayHypothesisProposal,
    M03PersonProfileProjection, M03TrendRequest, M03TrendSummary, M07PathwayRatioReceipt,
    M07FoodNutritionCatalog, M07CookingProfile, M07CalculationRequest, M07CalculationReceipt,
    M07DerivedValueProposal, SolverRequest, SolverSolution, M11GoalVersion, HealthPlanVersion,
    TechVerificationReceipt, ReviewWorkItem, ProfessionalReviewDecision, M11UserConfirmation, K1ProductionGuardEvidence,
], Field(discriminator="contract_kind")]


def export_json_schema() -> dict:
    schema = TypeAdapter(CoreContract).json_schema()
    schema["$schema"] = "https://json-schema.org/draft/2020-12/schema"
    schema["$id"] = "urn:functional-medicine:contracts:" + CONTRACT_VERSION
    schema["title"] = "Functional medicine agent candidate core contracts"
    return schema


if __name__ == "__main__":
    from pathlib import Path
    target = Path(__file__).with_name("core_contracts.schema.json")
    target.write_text(json.dumps(export_json_schema(), ensure_ascii=False, indent=2) + "\n",
                      encoding="utf-8")
    print(target)
}
                }
            }
        }]
    })
    contract_kind: Literal['M17_REVIEW_WORK_ITEM'] = 'M17_REVIEW_WORK_ITEM'
    work_item_ref: UUID
    tenant_id: UUID
    subject_person_id: UUID
    plan_version_ref: UUID
    tech_verification_receipt_ref: UUID
    state: Literal['QUEUED','ASSIGNED','IN_REVIEW','WAITING_FOR_INFO','PAUSED','CLOSED','CANCELLED']
    work_item_version: Annotated[int, Field(ge=1)]
    required_roles: tuple[OpaqueValue, ...] = Field(min_length=1)
    domain_scope: tuple[HealthDomain, ...] = Field(min_length=1, json_schema_extra={'uniqueItems': True})
    requesting_organization_ref: OpaqueValue
    assigned_actor_ref: ActorRef | None = None
    credential_verification_ref: OpaqueValue | None = None

    @model_validator(mode='after')
    def assigned_identity(self):
        has_actor=bool(self.assigned_actor_ref)
        has_credential=bool(self.credential_verification_ref)
        if has_actor!=has_credential:raise ValueError('assignment actor and credential must be supplied together')
        if len(set(self.required_roles))!=len(self.required_roles):raise ValueError('duplicate required role')
        if len(set(self.domain_scope))!=len(self.domain_scope):raise ValueError('duplicate review domain')
        if self.state in ('ASSIGNED','IN_REVIEW','WAITING_FOR_INFO','PAUSED') and not (has_actor and has_credential):raise ValueError('assigned review requires an actor and credential')
        return self


class ProfessionalReviewDecision(Contract):
    contract_kind: Literal['M17_PROFESSIONAL_REVIEW_DECISION'] = 'M17_PROFESSIONAL_REVIEW_DECISION'
    decision_ref: UUID
    tenant_id: UUID
    subject_person_id: UUID
    work_item_ref: UUID
    decision_version: Annotated[int, Field(ge=1)]
    supersedes_decision_ref: UUID | None = None
    plan_version_ref: UUID
    plan_content_sha256: Sha256
    dependency_sha256: Sha256
    authorization_epoch: Annotated[int, Field(ge=1)]
    tech_verification_receipt_ref: UUID
    reviewer_actor_ref: ActorRef
    qualified_roles: tuple[OpaqueValue, ...] = Field(min_length=1)
    domain_scope: tuple[HealthDomain, ...] = Field(min_length=1)
    action_scope_codes: tuple[OpaqueValue, ...] = Field(min_length=1)
    credential_verification_ref: OpaqueValue
    jurisdiction: OpaqueValue
    coi_clear: bool
    decision: Literal['APPROVED','MODIFIED_AND_APPROVED','RETURNED','REJECTED','CLINICAL_REFERRAL']
    amendment_proposal_ref: OpaqueValue | None = None
    decided_at: AwareDatetime
    valid_until: AwareDatetime

    @model_validator(mode='after')
    def approval_is_version_specific(self):
        if self.valid_until<=self.decided_at:raise ValueError('invalid review lifetime')
        if self.decision=='MODIFIED_AND_APPROVED' and not self.amendment_proposal_ref:raise ValueError('modified approval must cause a new version proposal')
        if self.decision=='APPROVED' and self.amendment_proposal_ref:raise ValueError('changed content is not approved under the old version')
        if self.decision=='APPROVED' and not self.coi_clear:raise ValueError('approval requires conflict-of-interest clearance')
        return self


class M11UserConfirmation(Contract):
    contract_kind: Literal['M11_USER_CONFIRMATION'] = 'M11_USER_CONFIRMATION'
    confirmation_ref: UUID
    plan_version_ref: UUID
    plan_content_sha256: Sha256
    dependency_sha256: Sha256
    professional_approval_set_sha256: Sha256
    approved_decision_refs: tuple[UUID, ...] = Field(min_length=1)
    subject_ref: SubjectRef
    actor_ref: ActorRef
    signer_kind: Literal['SUBJECT','LEGAL_REPRESENTATIVE']
    representative_eligibility_ref: OpaqueValue | None = None
    authorization_epoch: Annotated[int, Field(ge=1)]
    confirmed_at: AwareDatetime
    valid_until: AwareDatetime

    @model_validator(mode='after')
    def confirmation_identity(self):
        if len(set(self.approved_decision_refs))!=len(self.approved_decision_refs):raise ValueError('duplicate approval reference')
        if self.signer_kind=='LEGAL_REPRESENTATIVE' and not self.representative_eligibility_ref:raise ValueError('guardian confirmation needs current verified authority')
        if self.valid_until<=self.confirmed_at:raise ValueError('invalid confirmation lifetime')
        return self


class K1ProductionGuardEvidence(Contract):
    contract_kind: Literal['K1_PRODUCTION_GUARD_EVIDENCE'] = 'K1_PRODUCTION_GUARD_EVIDENCE'
    plan_version_ref: UUID
    plan_content_sha256: Sha256
    solver_solution_sha256: Sha256
    entitlement_receipt_ref: OpaqueValue
    reservation_ref: OpaqueValue
    bom_version_ref: OpaqueValue
    batch_quality_receipt_refs: tuple[OpaqueValue, ...] = Field(min_length=1)
    expiry_check_receipt_ref: OpaqueValue
    safety_hold_check_receipt_ref: OpaqueValue
    authorization_epoch: Annotated[int, Field(ge=1)]
    checked_at: AwareDatetime
    valid_until: AwareDatetime
    production_idempotency_key: OpaqueValue
    # Referenced K1/entitlement authority, never payment-derived plan activation.

    @model_validator(mode='after')
    def production_evidence_lifetime(self):
        if self.valid_until<=self.checked_at:raise ValueError('expired production guard evidence')
        return self


CoreContract = Annotated[Union[
    TelemetryBatch, TelemetryAggregateProposal, LongitudinalChangeRequest, LongitudinalChangeReceipt,
    DeliveryEligibilityRequest, NextBestInvestigationOrder, AdherenceBarrierAssessment,
    L1PromptBudget, SBARReviewCard, ReviewRoutingRequest,
    PublicIntent, TrustedContext, FactVersion, ClinicalHypothesis, RuntimeBudget,
    RouterInput, FreshnessPolicy, OutboundPrompt, T1ActivationEvidence, ActionExecutionContract,
    M08RuleEvaluationRequest, M08RuleEvaluationReceipt,
    M08RuleRelease, M08RedFlagRule, M08SpecialPopulationGate, M08DSSIRule,
    M08NutrientULBound, M08ActionEvidencePrecondition,
    M08FreshnessRule, M08MetricChangeRule, M08ReviewAttestation,
    M16KGNode, M16KGEdge, M16KnowledgeRelease, M16CanonicalChunk, M16QuarantineEntry, M16PathQuery,
    M16RetrievalRequest, M16RetrievalReceipt, M04PathwayHypothesisProposal,
    M03PersonProfileProjection, M03TrendRequest, M03TrendSummary, M07PathwayRatioReceipt,
    M07FoodNutritionCatalog, M07CookingProfile, M07CalculationRequest, M07CalculationReceipt,
    M07DerivedValueProposal, SolverRequest, SolverSolution, M11GoalVersion, HealthPlanVersion,
    TechVerificationReceipt, ReviewWorkItem, ProfessionalReviewDecision, M11UserConfirmation, K1ProductionGuardEvidence,
], Field(discriminator="contract_kind")]


def export_json_schema() -> dict:
    schema = TypeAdapter(CoreContract).json_schema()
    schema["$schema"] = "https://json-schema.org/draft/2020-12/schema"
    schema["$id"] = "urn:functional-medicine:contracts:" + CONTRACT_VERSION
    schema["title"] = "Functional medicine agent candidate core contracts"
    return schema


if __name__ == "__main__":
    from pathlib import Path
    target = Path(__file__).with_name("core_contracts.schema.json")
    target.write_text(json.dumps(export_json_schema(), ensure_ascii=False, indent=2) + "\n",
                      encoding="utf-8")
    print(target)
