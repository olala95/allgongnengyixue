"""GDEC-04 candidate Pydantic models; not authoritative until Owner/CR approval."""
from __future__ import annotations
from typing import Annotated, Any, ClassVar, Literal
from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, StrictFloat, StrictInt, StrictStr, model_validator
from core_schemas import ActorRef

NonEmpty=Annotated[StrictStr,Field(min_length=1)]
Ref8=Annotated[StrictStr,Field(min_length=8)]
Hash64=Annotated[StrictStr,Field(pattern=r"^[0-9a-f]{64}$")]
PositiveInt=Annotated[StrictInt,Field(ge=1)]
NonNegativeInt=Annotated[StrictInt,Field(ge=0)]
NumberOrString=StrictInt|StrictFloat|StrictStr|None

class CandidateContract(BaseModel):
    model_config=ConfigDict(extra="forbid",frozen=True,strict=True,validate_default=True)
    NON_NULLABLE_OPTIONAL: ClassVar[frozenset[str]] = frozenset()

    @model_validator(mode="after")
    def reject_explicit_null_for_optional_non_nullable(self):
        for name in self.NON_NULLABLE_OPTIONAL:
            if name in self.model_fields_set and getattr(self, name) is None:
                raise ValueError(f"{name} is optional but cannot be null when supplied")
        return self

class ReportArtifact(CandidateContract):
    NON_NULLABLE_OPTIONAL: ClassVar[frozenset[str]] = frozenset({'received_by_actor_ref','report_date_precision','sample_date_precision'})
    artifact_ref:Ref8
    artifact_version_ref:Ref8
    tenant_ref:NonEmpty
    subject_ref:NonEmpty
    source_actor_ref:NonEmpty
    source_module:Literal["M02-R"]
    media_type:Annotated[StrictStr,Field(min_length=3)]
    byte_size:PositiveInt
    sha256:Hash64
    object_locator_ref:NonEmpty
    received_at:AwareDatetime
    purpose_ref:NonEmpty
    consent_ref:NonEmpty
    authorization_epoch:PositiveInt
    artifact_state:Literal["RECEIVED","QUARANTINED","SCANNING","READY_FOR_PARSE","PARSING","PARSED","NEEDS_REVIEW","FAILED","REJECTED","WITHDRAWN","SUPERSEDED"]
    received_by_actor_ref:NonEmpty|None=None
    client_recorded_at:StrictStr|None=None
    source_report_ref:StrictStr|None=None
    institution_ref:StrictStr|None=None
    report_date_precision:Literal["SECOND","MINUTE","DATE","MONTH","YEAR","UNKNOWN"]|None=None
    sample_date_precision:Literal["SECOND","MINUTE","DATE","MONTH","YEAR","UNKNOWN"]|None=None
    retention_policy_ref:StrictStr|None=None

class ExtractedField(CandidateContract):
    NON_NULLABLE_OPTIONAL: ClassVar[frozenset[str]] = frozenset({'source_time_precision','created_at'})
    extracted_field_ref:NonEmpty
    artifact_version_ref:NonEmpty
    parse_run_ref:NonEmpty
    page_index:PositiveInt
    region_ref:NonEmpty
    metric_code_candidate:NonEmpty
    ocr_result_ref:NonEmpty
    vlm_result_ref:NonEmpty
    engine_agreement_state:Literal["MATCH","MISMATCH","OCR_ONLY","VLM_ONLY","NOT_RUN","NOT_COMPARABLE"]
    extraction_confidence:Annotated[StrictFloat|StrictInt,Field(ge=0)]
    field_state:Literal["EXTRACTED","CONSENSUS_MATCH","DISAGREEMENT","UNIT_UNKNOWN","METRIC_UNMAPPED","TIME_UNCERTAIN","NEEDS_HUMAN_CONFIRMATION","VERIFIED_FOR_PROPOSAL","REJECTED"]
    raw_text_ref:StrictStr|None=None
    raw_value_candidate:NumberOrString=None
    raw_unit_candidate:StrictStr|None=None
    normalized_value_candidate:NumberOrString=None
    normalized_unit_candidate:StrictStr|None=None
    fact_type_candidate:StrictStr|None=None
    specimen_candidate:StrictStr|None=None
    assay_method_candidate:StrictStr|None=None
    field_quality_flags:list[StrictStr]=Field(default_factory=list)
    source_time_precision:Literal["SECOND","MINUTE","DATE","MONTH","YEAR","UNKNOWN"]|None=None
    created_at:AwareDatetime|None=None

class DailyRecord(CandidateContract):
    NON_NULLABLE_OPTIONAL: ClassVar[frozenset[str]] = frozenset({'quality_state','missing_reason'})
    record_ref:NonEmpty
    record_version:PositiveInt
    tenant_ref:NonEmpty
    subject_ref:NonEmpty
    record_type:Literal["FOOD_INTAKE","HYDRATION","SYMPTOM","SLEEP","ACTIVITY","VITAL_MEASUREMENT","MEDICATION_STATEMENT","ALLERGY_STATEMENT","HEALTH_HISTORY_STATEMENT","PREFERENCE_STATEMENT","GOAL_INTENT"]
    payload_schema_ref:NonEmpty
    payload:dict[str,Any]
    asserted_by_actor_ref:NonEmpty
    recorded_by_actor_ref:NonEmpty
    source_origin:Literal["USER_SELF_REPORT","DEVICE","CAREGIVER_STATEMENT","PROFESSIONAL_ENTRY","IMPORTED_RECORD"]
    effective_time_precision:Literal["SECOND","MINUTE","DATE","MONTH","YEAR","UNKNOWN"]
    recorded_at:AwareDatetime
    received_at:AwareDatetime
    idempotency_key:Annotated[StrictStr,Field(min_length=8)]
    request_hash:Hash64
    lifecycle_state:Literal["ACTIVE","SUPERSEDED","WITHDRAWN","RETRACTED","QUARANTINED"]
    source_device_ref:StrictStr|None=None
    effective_time:StrictStr|None=None
    effective_date:StrictStr|None=None
    effective_period:StrictStr|None=None
    timezone_ref:StrictStr|None=None
    quality_state:Literal["VALID","INCOMPLETE","INVALID","UNKNOWN","NOT_COMPARABLE"]|None=None
    missing_reason:Literal["UNKNOWN","DECLINED","NOT_ASKED","NOT_APPLICABLE","NOT_PROVIDED"]|None=None
    supersedes_record_version_ref:StrictStr|None=None

class HealthFactWriteProposal(CandidateContract):
    NON_NULLABLE_OPTIONAL: ClassVar[frozenset[str]] = frozenset({'source_check_state','data_quality_state','trace_id'})
    proposal_ref:NonEmpty
    proposal_version:PositiveInt
    tenant_ref:NonEmpty
    subject_ref:NonEmpty
    source_module:Literal["M02-R","M10","M07","PROFESSIONAL_ENTRY","DEVICE_ADAPTER"]
    source_ref:NonEmpty
    source_version_ref:NonEmpty
    source_origin:Literal["LAB_REPORT","USER_SELF_REPORT","DEVICE_OBSERVATION","PROFESSIONAL_STATEMENT","DETERMINISTIC_DERIVATION"]
    asserted_by_actor_ref:NonEmpty
    recorded_by_actor_ref:NonEmpty
    submitted_by_actor_ref:NonEmpty
    purpose_ref:NonEmpty
    consent_ref:NonEmpty
    authorization_epoch:PositiveInt
    fact_type:Literal["ANTHROPOMETRIC","VITAL_SIGN","LAB_RESULT","SYMPTOM_REPORT","MEDICATION_STATEMENT","ALLERGY_STATEMENT","CONDITION_HISTORY","PREFERENCE","LIFESTYLE_OBSERVATION","DERIVED_VALUE"]
    metric_code:NonEmpty
    payload_schema_ref:NonEmpty
    raw_value:NumberOrString
    raw_unit:StrictStr|None
    effective_time_precision:Literal["SECOND","MINUTE","DATE","MONTH","YEAR","UNKNOWN"]
    recorded_at:AwareDatetime
    received_at:AwareDatetime
    source_evidence_refs:list[NonEmpty]
    idempotency_key:Annotated[StrictStr,Field(min_length=8)]
    request_hash:Hash64
    expected_version:NonNegativeInt
    normalized_value_candidate:NumberOrString=None
    normalized_unit_candidate:StrictStr|None=None
    unit_dictionary_release_ref:StrictStr|None=None
    effective_time:StrictStr|None=None
    effective_date:StrictStr|None=None
    effective_period:StrictStr|None=None
    specimen_ref:StrictStr|None=None
    assay_method_ref:StrictStr|None=None
    physiological_context_ref:StrictStr|None=None
    source_check_state:NonEmpty|None=None
    extraction_state:StrictStr|None=None
    data_quality_state:NonEmpty|None=None
    user_confirmation_ref:StrictStr|None=None
    professional_review_ref:StrictStr|None=None
    trace_id:NonEmpty|None=None
    correlation_id:StrictStr|None=None

class DecisionReceipt(CandidateContract):
    NON_NULLABLE_OPTIONAL: ClassVar[frozenset[str]] = frozenset({'accepted_fact_version_ref','verification_task_ref','conflict_ticket_ref','audit_ref','event_ref'})
    decision_ref:NonEmpty
    proposal_ref:NonEmpty
    proposal_version:PositiveInt
    request_hash:Hash64
    decision_code:Literal["ACCEPTED","NEEDS_VERIFICATION","CONFLICT","REJECTED"]
    reason_codes:list[StrictStr]
    decided_at:AwareDatetime
    decision_actor_ref:NonEmpty
    policy_release_ref:NonEmpty
    schema_release_ref:NonEmpty
    validation_run_ref:NonEmpty
    trace_id:NonEmpty
    accepted_fact_version_ref:StrictStr|None=None
    verification_task_ref:StrictStr|None=None
    conflict_ticket_ref:StrictStr|None=None
    audit_ref:StrictStr|None=None
    event_ref:StrictStr|None=None
    @model_validator(mode="after")
    def require_decision_reference(self):
        if self.decision_code=="ACCEPTED" and not self.accepted_fact_version_ref: raise ValueError("ACCEPTED requires accepted_fact_version_ref")
        if self.decision_code=="NEEDS_VERIFICATION" and not self.verification_task_ref: raise ValueError("NEEDS_VERIFICATION requires verification_task_ref")
        if self.decision_code=="CONFLICT" and not self.conflict_ticket_ref: raise ValueError("CONFLICT requires conflict_ticket_ref")
        return self

class ReconciliationReceipt(CandidateContract):
    NON_NULLABLE_OPTIONAL: ClassVar[frozenset[str]] = frozenset({'original_receipt_ref','fact_version_ref','event_ref'})
    reconciliation_ref:NonEmpty
    operation_ref:NonEmpty
    idempotency_key_hash:Hash64
    request_hash:Hash64
    resolution_code:Literal["MATCHED_COMMITTED","MATCHED_NOT_COMMITTED","STILL_PROCESSING","HASH_MISMATCH","MANUAL_REVIEW","NOT_FOUND_WITHIN_RETENTION"]
    checked_at:AwareDatetime
    evidence_refs:list[NonEmpty]
    actor_ref:ActorRef
    original_receipt_ref:StrictStr|None=None
    fact_version_ref:StrictStr|None=None
    event_ref:StrictStr|None=None

class ProposalBatch(CandidateContract):
    batch_ref:NonEmpty
    batch_version:PositiveInt
    tenant_ref:NonEmpty
    subject_ref:NonEmpty
    producer_module:Literal["M02-R","M10","M07","PROFESSIONAL_ENTRY","DEVICE_ADAPTER"]
    operation_code:NonEmpty
    purpose_ref:NonEmpty
    consent_ref:NonEmpty
    authorization_epoch:PositiveInt
    atomicity_mode:Literal["INDEPENDENT_ITEMS","ALL_OR_NOTHING"]
    item_count:PositiveInt
    idempotency_key_hash:Hash64
    request_hash:Hash64
    processing_state:Literal["RECEIVED","PROCESSING","DECIDED","UNKNOWN","CANCELLED"]
    created_at:AwareDatetime

class BatchReceipt(CandidateContract):
    batch_receipt_ref:NonEmpty
    batch_ref:NonEmpty
    batch_outcome:Literal["ACCEPTED","PARTIAL_ACCEPTED","NO_ACCEPTED_ITEMS","ABORTED","UNKNOWN"]
    item_count:NonNegativeInt
    accepted_count:NonNegativeInt
    verification_count:NonNegativeInt
    conflict_count:NonNegativeInt
    rejected_count:NonNegativeInt
    item_receipt_refs:list[NonEmpty]
    receipt_hash:Hash64

CANDIDATE_MODELS={
 "report-artifact.schema.json":ReportArtifact,
 "extracted-field.schema.json":ExtractedField,
 "daily-record.schema.json":DailyRecord,
 "health-fact-write-proposal.schema.json":HealthFactWriteProposal,
 "decision-receipt.schema.json":DecisionReceipt,
 "reconciliation-receipt.schema.json":ReconciliationReceipt,
 "proposal-batch.schema.json":ProposalBatch,
 "batch-receipt.schema.json":BatchReceipt,
}

