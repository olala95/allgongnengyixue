"""One-time, surgical candidate revision. Existing production sources are untouched."""
from pathlib import Path
import json,hashlib
B=Path(__file__).resolve().parent
S=B.parents[1]/'00_权威合同_SingleSource'

def replace(text,old,new):
    assert old in text,old[:120]
    return text.replace(old,new)

def main():
    p=S/'core_schemas.py';s=p.read_text(encoding='utf-8')
    s=replace(s,'1.4.0-candidate.1','1.4.0-candidate.2')
    s=replace(s,'    TIER_3_WEARABLE_DEVICE =', '    TIER_2A_LAB_REPORT_VERIFIED = "TIER_2A_LAB_REPORT_VERIFIED"\n    TIER_2B_USER_CONFIRMED_REPORT = "TIER_2B_USER_CONFIRMED_REPORT"\n    TIER_3_WEARABLE_DEVICE =')
    s=replace(s,'    SourceTier.TIER_3_WEARABLE_DEVICE:', '    SourceTier.TIER_2A_LAB_REPORT_VERIFIED: Decimal("0.95"),\n    SourceTier.TIER_2B_USER_CONFIRMED_REPORT: Decimal("0.80"),\n    SourceTier.TIER_3_WEARABLE_DEVICE:')
    imports='''from deep_patch_models import (
    PhysiologicalContext, Tier2BConfirmation, TelemetryBatch, TelemetryAggregateProposal,
    LongitudinalChangeRequest, DeliveryEligibilityRequest, NextBestInvestigationOrder,
    AdherenceBarrierAssessment, AdherenceBarrierType, L1PromptBudget, SBARReviewCard,
    ReviewRoutingRequest, Grade, SamplingTimingRequirement, InvestigationItem,
)
'''
    s=replace(s,'class FactVersion(Contract):',imports+'\n\nclass FactVersion(Contract):')
    s=replace(s,'    effective_time_precision: Literal["DATE", "MINUTE", "SECOND", "UNKNOWN"]', '    effective_time_precision: Literal["YEAR", "MONTH", "DATE", "MINUTE", "SECOND", "UNKNOWN"]\n    effective_period: str | None = None')
    s=replace(s,'    # Domain payload is deliberately not a place for free-form AI diagnoses.', '''    panel_group_ref: OpaqueValue | None = None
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
''')
    s=replace(s,'@field_validator("normalized_value", mode="before")','@field_validator("normalized_value", "lab_ref_low", "lab_ref_high", "functional_opt_low", "functional_opt_high", mode="before")')
    s=replace(s,'        if self.effective_time_precision == "DATE":','''        if self.metric_code in {'CGM_GLUCOSE_RAW','HEART_RATE_RAW','HRV_RAW'} or self.ingestion_method=='HIGH_FREQUENCY_RAW':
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
            pattern=r'\\d{4}' if self.effective_time_precision=='YEAR' else r'\\d{4}-(?:0[1-9]|1[0-2])'
            if not self.effective_period or not re.fullmatch(pattern,self.effective_period) or int(self.effective_period[:4])<1 or self.effective_time is not None or self.effective_date is not None:
                raise ValueError('coarse time must not invent date or timestamp')
        elif self.effective_period is not None:raise ValueError('period is only for YEAR/MONTH')
        if self.effective_time_precision == "DATE":''')
    s=replace(s,'        elif self.effective_time is not None or self.effective_date is not None:', '        elif self.effective_time_precision=="UNKNOWN" and (self.effective_time is not None or self.effective_date is not None):')
    s=replace(s,'if self.source_tier == SourceTier.TIER_2_LAB_REPORT_VERIFIED and', 'if self.source_tier in {SourceTier.TIER_2_LAB_REPORT_VERIFIED, SourceTier.TIER_2A_LAB_REPORT_VERIFIED} and')
    s=replace(s,"time_precision: Literal['SECOND','MINUTE','DATE','UNKNOWN']","time_precision: Literal['SECOND','MINUTE','DATE','MONTH','YEAR','UNKNOWN']")
    s=replace(s,'    initial_state: Literal[\'DRAFT\'] = \'DRAFT\'',"    delivery_grade: Grade = 'DELIVERY_GRADE_1_STANDARD'\n    initial_state: Literal['DRAFT'] = 'DRAFT'")
    s=replace(s,'    PublicIntent, TrustedContext, FactVersion, ClinicalHypothesis, RuntimeBudget,','''    TelemetryBatch, TelemetryAggregateProposal, LongitudinalChangeRequest,
    DeliveryEligibilityRequest, NextBestInvestigationOrder, AdherenceBarrierAssessment,
    L1PromptBudget, SBARReviewCard, ReviewRoutingRequest,
    PublicIntent, TrustedContext, FactVersion, ClinicalHypothesis, RuntimeBudget,''')
    p.write_text(s,encoding='utf-8')
    p=S/'core_contracts.sql';s=p.read_text(encoding='utf-8')
    s=s.replace('1.4.0-candidate.1','1.4.0-candidate.2')
    s=s.replace("'TIER_2_LAB_REPORT_VERIFIED',", "'TIER_2_LAB_REPORT_VERIFIED','TIER_2A_LAB_REPORT_VERIFIED','TIER_2B_USER_CONFIRMED_REPORT',")
    s=replace(s,"WHEN 'TIER_3_WEARABLE_DEVICE' THEN 0.85", "WHEN 'TIER_2A_LAB_REPORT_VERIFIED' THEN 0.95 WHEN 'TIER_2B_USER_CONFIRMED_REPORT' THEN 0.80\n   WHEN 'TIER_3_WEARABLE_DEVICE' THEN 0.85")
    s=replace(s,' effective_time timestamptz, effective_date date, effective_time_precision text NOT NULL,',' effective_time timestamptz, effective_date date, effective_time_precision text NOT NULL, effective_period text,')
    s=replace(s,' payload_schema_ref text NOT NULL, payload jsonb', ''' panel_group_ref text, assay_method_code text,
 lab_ref_low numeric, lab_ref_high numeric, functional_opt_low numeric, functional_opt_high numeric,
 abnormal_flag text CHECK(abnormal_flag IN ('NORMAL','LOW','HIGH','CRITICAL_LOW','CRITICAL_HIGH','POSITIVE')),
 structured_payload_json jsonb NOT NULL DEFAULT '{}'::jsonb,
 physiological_context jsonb, tier2b_confirmation jsonb,
 observation_granularity text NOT NULL DEFAULT 'DISCRETE' CHECK(observation_granularity IN ('DISCRETE','WINDOW_AGGREGATE','CRITICAL_EVENT')),
 aggregation_receipt_ref text,
 payload_schema_ref text NOT NULL, payload jsonb''')
    s=replace(s,"    OR (effective_time_precision='UNKNOWN'", "    OR (effective_time_precision='YEAR' AND effective_period ~ '^[0-9]{4}$' AND left(effective_period,4)<>'0000' AND effective_time IS NULL AND effective_date IS NULL)\n    OR (effective_time_precision='MONTH' AND effective_period ~ '^[0-9]{4}-(0[1-9]|1[0-2])$' AND left(effective_period,4)<>'0000' AND effective_time IS NULL AND effective_date IS NULL)\n    OR (effective_time_precision='UNKNOWN'")
    s=replace(s," CHECK(source_tier<>'TIER_1_CLINICIAN_VERIFIED'", " CHECK((effective_time_precision IN ('YEAR','MONTH') AND effective_period IS NOT NULL) OR (effective_time_precision NOT IN ('YEAR','MONTH') AND effective_period IS NULL)),\n CHECK(source_tier<>'TIER_1_CLINICIAN_VERIFIED'")
    s=replace(s,"CHECK(source_tier<>'TIER_2_LAB_REPORT_VERIFIED' OR", "CHECK(source_tier NOT IN ('TIER_2_LAB_REPORT_VERIFIED','TIER_2A_LAB_REPORT_VERIFIED') OR")
    s=replace(s," CHECK(jsonb_typeof(payload)='object'", ''' CHECK(metric_code NOT IN ('CGM_GLUCOSE_RAW','HEART_RATE_RAW','HRV_RAW') AND ingestion_method<>'HIGH_FREQUENCY_RAW'),
 CHECK(observation_granularity='DISCRETE' OR (fact_type='DERIVED_VALUE' AND aggregation_receipt_ref IS NOT NULL)),
 CHECK(metric_code NOT IN ('CGM_TIR_24H','POSTPRANDIAL_AUC','HRV_NOCTURNAL_RMSSD','CRITICAL_TELEMETRY_EVENT') OR observation_granularity<>'DISCRETE'),
 CHECK(lab_ref_low IS NULL OR lab_ref_high IS NULL OR lab_ref_low<=lab_ref_high),
 CHECK(functional_opt_low IS NULL OR functional_opt_high IS NULL OR functional_opt_low<=functional_opt_high),
 CHECK(coalesce(lab_ref_low,lab_ref_high,functional_opt_low,functional_opt_high) IS NULL OR (normalized_unit IS NOT NULL AND assay_method_code IS NOT NULL)),
 CHECK(jsonb_typeof(structured_payload_json)='object' AND NOT(structured_payload_json ?| ARRAY['hypothesis','ai_inference','reasoning_trace'])),
 CHECK(source_tier<>'TIER_2B_USER_CONFIRMED_REPORT' OR (tier2b_confirmation IS NOT NULL AND
   jsonb_typeof(tier2b_confirmation)='object' AND
   coalesce(length(tier2b_confirmation->>'user_confirmation_receipt_ref'),0)>0 AND
   coalesce(tier2b_confirmation->>'source_sha256','') ~ '^[0-9a-f]{64}$' AND
   ((source_check_state='USER_CONFIRMED_HISTORY_PERIOD' AND fact_type='CONDITION_HISTORY' AND effective_time_precision IN ('YEAR','MONTH') AND tier2b_confirmation->>'evidence_kind'='CHRONIC_HISTORY_PERIOD') OR
    (source_check_state='USER_CONFIRMED_REPORT_REGION' AND tier2b_confirmation->>'evidence_kind'='REPORT_REGION' AND
     coalesce(length(tier2b_confirmation->>'ocr_check_receipt_ref'),0)>0 AND coalesce(length(tier2b_confirmation->>'vlm_check_receipt_ref'),0)>0 AND coalesce(length(tier2b_confirmation->>'source_region_ref'),0)>0)))),
 CHECK(jsonb_typeof(payload)='object' ''')
    # Preserve legacy consumers' standard-purpose eligibility; Tier2B is explicit opt-in.
    s=replace(s,'CREATE VIEW m02_decision_eligible_facts WITH','CREATE VIEW m02_candidate_eligible_facts WITH')
    end='\nCREATE TABLE m04_tasks ('
    views='''
CREATE VIEW m02_decision_eligible_facts WITH (security_invoker=true) AS
 SELECT * FROM m02_candidate_eligible_facts WHERE source_tier<>'TIER_2B_USER_CONFIRMED_REPORT';
-- Candidate only: M08 grade-specific action and current authorization checks are mandatory.
CREATE VIEW m02_grade0_candidate_facts WITH (security_invoker=true) AS
 SELECT *, 'DELIVERY_GRADE_0_FOUNDATIONAL'::text AS delivery_grade FROM m02_candidate_eligible_facts;
'''
    s=replace(s,end,views+end)
    # invoker views need SELECT on the underlying candidate view.
    s=s.replace('m02_fact_system_history,m02_fact_current_state,m02_decision_eligible_facts','m02_fact_system_history,m02_fact_current_state,m02_candidate_eligible_facts,m02_grade0_candidate_facts,m02_decision_eligible_facts')
    s=s.replace('fm_v14.m02_fact_current_state,fm_v14.m02_decision_eligible_facts','fm_v14.m02_fact_current_state,fm_v14.m02_candidate_eligible_facts,fm_v14.m02_grade0_candidate_facts,fm_v14.m02_decision_eligible_facts')
    # Existing plan activation still checks current M08 pass, exact version and approvals.
    s=replace(s,'SELECT 1 FROM fm_v14.m02_decision_eligible_facts f WHERE f.tenant_id=d.tenant_id',"SELECT 1 FROM fm_v14.m02_candidate_eligible_facts f WHERE (p.delivery_grade='DELIVERY_GRADE_0_FOUNDATIONAL' OR f.source_tier<>'TIER_2B_USER_CONFIRMED_REPORT') AND f.tenant_id=d.tenant_id")
    # Additive tables and grade guard must precede generated PEV block at end.
    marker='-- BEGIN GENERATED PEV GUARD'
    extension=(S/'deep_patch_extensions.fragment.sql').read_text(encoding='utf-8')
    s=replace(s,marker,extension+'\n'+marker)
    p.write_text(s,encoding='utf-8')
    m=json.loads((S/'contract_manifest.json').read_text(encoding='utf-8'))
    m['contract_version']='1.4.0-candidate.2'
    m['deep_patch_revision']='SEVEN-DEEP-PATCHES-20261102'
    m['deep_patch_models']='deep_patch_models.py';m['deep_patch_reference']='deep_patch_reference.py'
    (S/'contract_manifest.json').write_text(json.dumps(m,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print('Patched core schema, isolated SQL and manifest; regenerate JSON Schema next.')

if __name__=='__main__':main()
