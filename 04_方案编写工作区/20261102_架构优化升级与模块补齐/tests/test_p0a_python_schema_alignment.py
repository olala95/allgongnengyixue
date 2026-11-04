"""Read-only structural alignment tests for Python Pydantic models and JSON Schema."""
from __future__ import annotations

import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

MODULE_DIR = Path(__file__).resolve().parents[1]
REPO_ROOT = MODULE_DIR.parents[1]
CONTRACTS = MODULE_DIR / "00_统一代码契约_SingleSource"
sys.path.insert(0, str(CONTRACTS))
from validate_p0a_python_schema_alignment import audit_contracts


class P0APythonSchemaAlignmentTests(unittest.TestCase):
    def test_all_manifest_models_and_fields_align_with_python_and_json_schema(self):
        report = audit_contracts(REPO_ROOT)
        self.assertEqual(report["status"], "PASS", report["errors"][:30])
        self.assertEqual(report["manifest_models"], 94)
        self.assertEqual(report["aligned_models"], 94)
        self.assertEqual(report["aligned_model_fields"], 1111)
        self.assertEqual(report["event_envelope_fields"], 13)
        self.assertEqual(report["schema_field_crosswalk_rows"], 1111)

    def test_sql_semantic_mapping_is_explicitly_not_claimed(self):
        report = audit_contracts(REPO_ROOT)
        self.assertEqual(
            report["sql_semantic_mapping"],
            "INTENTIONALLY_UNRESOLVED_OWNER_DECISION",
        )
        crosswalk = json.loads(
            (CONTRACTS / "p0a_global_contract_crosswalk.json").read_text(encoding="utf-8")
        )
        schema_rows = [
            row for row in crosswalk["fields"]
            if row["source_ref"].startswith("schema:")
        ]
        self.assertTrue(all("sql:OWNER_REVIEW" in row["target_ref"] for row in schema_rows))
        self.assertTrue(all(row["disposition"] == "OWNER_DECISION" for row in schema_rows))
        self.assertTrue(all(row["approval_status"] == "PENDING_OWNER" for row in schema_rows))

    def test_event_envelope_fields_remain_cr_required(self):
        crosswalk = json.loads(
            (CONTRACTS / "p0a_global_contract_crosswalk.json").read_text(encoding="utf-8")
        )
        rows = [
            row for row in crosswalk["fields"]
            if row["source_ref"].startswith("event-envelope:")
        ]
        self.assertEqual(len(rows), 13)
        self.assertTrue(all(row["disposition"] == "CR_REQUIRED" for row in rows))
        self.assertTrue(all(row["approval_status"] == "PENDING_CR" for row in rows))

    def test_python_schema_field_mismatch_is_detected(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            dest = (
                root
                / "04_方案编写工作区/20261102_架构优化升级与模块补齐/00_统一代码契约_SingleSource"
            )
            shutil.copytree(CONTRACTS, dest)
            event_source = (
                REPO_ROOT
                / "03_模块方案/M00_工程底座/DEV04_可靠事件/"
                "M00-DEV04_可靠事件系统_Codex正式开发包_V1.0/03_CONTRACTS/event-envelope.schema.json"
            )
            event_dest = (
                root
                / "03_模块方案/M00_工程底座/DEV04_可靠事件/"
                "M00-DEV04_可靠事件系统_Codex正式开发包_V1.0/03_CONTRACTS/event-envelope.schema.json"
            )
            event_dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(event_source, event_dest)
            schema_path = dest / "core_contracts.schema.json"
            schema = json.loads(schema_path.read_text(encoding="utf-8"))
            first_model = next(iter(schema["$defs"]))
            first_field = next(iter(schema["$defs"][first_model]["properties"]))
            del schema["$defs"][first_model]["properties"][first_field]
            schema_path.write_text(
                json.dumps(schema, ensure_ascii=False, indent=2) + "\n",
                encoding="utf-8",
            )
            report = audit_contracts(root)
            self.assertEqual(report["status"], "FAIL")
            self.assertTrue(any(first_model in item for item in report["errors"]))

    def test_crosswalk_cannot_claim_sql_exactness_for_unreviewed_model_fields(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            dest = (
                root
                / "04_方案编写工作区/20261102_架构优化升级与模块补齐/00_统一代码契约_SingleSource"
            )
            shutil.copytree(CONTRACTS, dest)
            event_source = (
                REPO_ROOT
                / "03_模块方案/M00_工程底座/DEV04_可靠事件/"
                "M00-DEV04_可靠事件系统_Codex正式开发包_V1.0/03_CONTRACTS/event-envelope.schema.json"
            )
            event_dest = (
                root
                / "03_模块方案/M00_工程底座/DEV04_可靠事件/"
                "M00-DEV04_可靠事件系统_Codex正式开发包_V1.0/03_CONTRACTS/event-envelope.schema.json"
            )
            event_dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(event_source, event_dest)
            crosswalk_path = dest / "p0a_global_contract_crosswalk.json"
            crosswalk = json.loads(crosswalk_path.read_text(encoding="utf-8"))
            row = next(x for x in crosswalk["fields"] if x["source_ref"].startswith("schema:"))
            row["target_ref"] = row["target_ref"].replace("sql:OWNER_REVIEW", "sql:m01_accounts.account_ref")
            row["disposition"] = "EXACT"
            crosswalk_path.write_text(
                json.dumps(crosswalk, ensure_ascii=False, indent=2) + "\n",
                encoding="utf-8",
            )
            report = audit_contracts(root)
            self.assertEqual(report["status"], "FAIL")
            self.assertTrue(any("sql:OWNER_REVIEW" in item for item in report["errors"]))


if __name__ == "__main__":
    unittest.main()
