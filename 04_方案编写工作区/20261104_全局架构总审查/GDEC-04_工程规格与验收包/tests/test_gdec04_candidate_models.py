from __future__ import annotations
import json, sys, unittest
from pathlib import Path
from pydantic import ValidationError
PACKAGE_ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(PACKAGE_ROOT))
sys.path.insert(0,str(PACKAGE_ROOT.parents[2]/'00_权威合同_SingleSource'))
from gdec04_candidate_models import CANDIDATE_MODELS, DailyRecord, DecisionReceipt, ProposalBatch, BatchReceipt
CONTRACTS=PACKAGE_ROOT/"contracts"
TESTS=PACKAGE_ROOT/"tests"
FIXTURES=json.loads((TESTS/"gdec04_synthetic_fixtures.json").read_text(encoding="utf-8"))
FIXTURE_KEYS={
 "report-artifact.schema.json":"report_artifacts",
 "extracted-field.schema.json":"extracted_fields",
 "daily-record.schema.json":"daily_records",
 "health-fact-write-proposal.schema.json":"proposals",
 "decision-receipt.schema.json":"decision_receipts",
 "reconciliation-receipt.schema.json":"reconciliation_receipts",
 "proposal-batch.schema.json":"proposal_batches",
 "batch-receipt.schema.json":"batch_receipts",
}
class GDEC04CandidateModelTests(unittest.TestCase):
 def test_model_fields_and_required_fields_match_json_schemas(self):
  for name,model in CANDIDATE_MODELS.items():
   schema=json.loads((CONTRACTS/name).read_text(encoding="utf-8"))
   self.assertEqual(set(model.model_fields),set(schema["properties"]),name)
   required={n for n,f in model.model_fields.items() if f.is_required()}
   self.assertEqual(required,set(schema["required"]),name)
 def test_all_synthetic_fixtures_validate_with_python_models(self):
  for name,model in CANDIDATE_MODELS.items():
   for fixture in FIXTURES[FIXTURE_KEYS[name]]:
    model.model_validate_json(json.dumps(fixture))
 def test_daily_record_rejects_device_raw_stream(self):
  fixture=dict(FIXTURES["daily_records"][0]); fixture["record_type"]="DEVICE_RAW_STREAM"
  with self.assertRaises(ValidationError): DailyRecord.model_validate_json(json.dumps(fixture))
 def test_decision_receipt_requires_decision_specific_reference(self):
  accepted=dict(FIXTURES["decision_receipts"][0])
  accepted.update(decision_code="ACCEPTED",accepted_fact_version_ref="fact-version-synthetic-accepted")
  DecisionReceipt.model_validate_json(json.dumps(accepted))
  broken=dict(accepted); broken.pop("accepted_fact_version_ref",None)
  with self.assertRaises(ValidationError): DecisionReceipt.model_validate_json(json.dumps(broken))
 def test_reconciliation_reuses_canonical_actor_ref(self):
  from gdec04_candidate_models import ReconciliationReceipt
  from core_schemas import ActorRef
  fixture=dict(FIXTURES['reconciliation_receipts'][0])
  receipt=ReconciliationReceipt.model_validate_json(json.dumps(fixture))
  self.assertIsInstance(receipt.actor_ref,ActorRef)
  for invalid in ['actor-flat-ref',{'kind':'PRINCIPAL','value':'actor-synthetic'},
                  {'kind':'ACTOR','value':'contains whitespace'},None]:
   with self.subTest(actor_ref=invalid),self.assertRaises(ValidationError):
    ReconciliationReceipt.model_validate_json(json.dumps(dict(fixture,actor_ref=invalid)))
 def test_unknown_fields_are_rejected(self):
  fixture=dict(FIXTURES["daily_records"][0]); fixture["unowned_extra_field"]="not-allowed"
  with self.assertRaises(ValidationError): DailyRecord.model_validate_json(json.dumps(fixture))
 def test_optional_but_nonnullable_schema_fields_reject_explicit_null(self):
  cases=[
   (DailyRecord,dict(FIXTURES["daily_records"][0]),"quality_state"),
   (DecisionReceipt,dict(FIXTURES["decision_receipts"][0]),"audit_ref"),
  ]
  report=dict(FIXTURES["report_artifacts"][0]); report["received_by_actor_ref"]=None
  extracted=dict(FIXTURES["extracted_fields"][0]); extracted["source_time_precision"]=None
  proposal=dict(FIXTURES["proposals"][0]); proposal["source_check_state"]=None
  reconciliation=dict(FIXTURES["reconciliation_receipts"][0]); reconciliation["original_receipt_ref"]=None
  from gdec04_candidate_models import ReportArtifact, ExtractedField, HealthFactWriteProposal, ReconciliationReceipt
  invalid=[
   (ReportArtifact,report),(ExtractedField,extracted),(HealthFactWriteProposal,proposal),
   (ReconciliationReceipt,reconciliation),
  ]
  for model,payload in invalid:
   with self.assertRaises(ValidationError): model.model_validate_json(json.dumps(payload))
  for model,payload,field in cases:
   payload[field]=None
   with self.assertRaises(ValidationError): model.model_validate_json(json.dumps(payload))
 def test_unknown_batch_state_is_explicitly_supported(self):
  batch=dict(FIXTURES["proposal_batches"][0]); batch["processing_state"]="UNKNOWN"
  ProposalBatch.model_validate_json(json.dumps(batch))
  receipt=dict(FIXTURES["batch_receipts"][0]); receipt["batch_outcome"]="UNKNOWN"
  BatchReceipt.model_validate_json(json.dumps(receipt))
if __name__=="__main__": unittest.main(verbosity=2)

