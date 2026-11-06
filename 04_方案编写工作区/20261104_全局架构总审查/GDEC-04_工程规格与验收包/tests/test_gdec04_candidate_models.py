from __future__ import annotations
import json, sys, unittest
from pathlib import Path
from pydantic import ValidationError
PACKAGE_ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(PACKAGE_ROOT))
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
  accepted=next(x for x in FIXTURES["decision_receipts"] if x["decision_code"]=="ACCEPTED")
  broken=dict(accepted); broken.pop("accepted_fact_version_ref",None)
  with self.assertRaises(ValidationError): DecisionReceipt.model_validate_json(json.dumps(broken))
 def test_unknown_fields_are_rejected(self):
  fixture=dict(FIXTURES["daily_records"][0]); fixture["unowned_extra_field"]="not-allowed"
  with self.assertRaises(ValidationError): DailyRecord.model_validate_json(json.dumps(fixture))
 def test_unknown_batch_state_is_explicitly_supported(self):
  batch=dict(FIXTURES["proposal_batches"][0]); batch["processing_state"]="UNKNOWN"
  ProposalBatch.model_validate_json(json.dumps(batch))
  receipt=dict(FIXTURES["batch_receipts"][0]); receipt["batch_outcome"]="UNKNOWN"
  BatchReceipt.model_validate_json(json.dumps(receipt))
if __name__=="__main__": unittest.main(verbosity=2)

