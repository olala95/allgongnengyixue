from __future__ import annotations

import csv
import json
import re
import unittest
from datetime import date, datetime
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
def _find_repo_root(start: Path) -> Path:
    for candidate in (start, *start.parents):
        if (candidate / "00_权威合同_SingleSource").is_dir():
            return candidate
    raise AssertionError("repository root with 00_权威合同_SingleSource not found")
REPO_ROOT = _find_repo_root(ROOT)
CONTRACTS = ROOT / "contracts"
TESTS = ROOT / "tests"
FIXTURES = json.loads((TESTS / "gdec04_synthetic_fixtures.json").read_text(encoding="utf-8"))


def _type_ok(value: Any, expected: str) -> bool:
    if expected == "object": return isinstance(value, dict)
    if expected == "array": return isinstance(value, list)
    if expected == "string": return isinstance(value, str)
    if expected == "integer": return isinstance(value, int) and not isinstance(value, bool)
    if expected == "number": return isinstance(value, (int, float)) and not isinstance(value, bool)
    if expected == "boolean": return isinstance(value, bool)
    if expected == "null": return value is None
    return False


def validate_subset(instance: Any, schema: dict[str, Any], path: str = "$") -> list[str]:
    if "$ref" in schema:
        ref_name = schema["$ref"].rsplit("/", 1)[-1]
        target = json.loads((CONTRACTS / ref_name).read_text(encoding="utf-8"))
        return validate_subset(instance, target, path)
    errors: list[str] = []
    expected_type = schema.get("type")
    if expected_type is not None:
        options = expected_type if isinstance(expected_type, list) else [expected_type]
        if not any(_type_ok(instance, item) for item in options):
            return [f"{path}: expected type {expected_type!r}, got {type(instance).__name__}"]
    if "const" in schema and instance != schema["const"]:
        errors.append(f"{path}: const mismatch")
    if "enum" in schema and instance not in schema["enum"]:
        errors.append(f"{path}: value not in enum")
    if isinstance(instance, dict):
        for key in schema.get("required", []):
            if key not in instance: errors.append(f"{path}: missing required {key}")
        properties = schema.get("properties", {})
        if schema.get("additionalProperties") is False:
            for key in instance:
                if key not in properties: errors.append(f"{path}: unexpected property {key}")
        for key, value in instance.items():
            if key in properties: errors.extend(validate_subset(value, properties[key], f"{path}.{key}"))
        if len(instance) > schema.get("maxProperties", 10**9): errors.append(f"{path}: maxProperties exceeded")
    if isinstance(instance, list):
        if len(instance) < schema.get("minItems", 0): errors.append(f"{path}: minItems not met")
        if len(instance) > schema.get("maxItems", 10**9): errors.append(f"{path}: maxItems exceeded")
        if schema.get("uniqueItems"):
            values = [json.dumps(item, sort_keys=True, ensure_ascii=False) for item in instance]
            if len(values) != len(set(values)): errors.append(f"{path}: duplicate array items")
        if "items" in schema:
            for i, value in enumerate(instance): errors.extend(validate_subset(value, schema["items"], f"{path}[{i}]"))
    if isinstance(instance, str):
        if len(instance) < schema.get("minLength", 0): errors.append(f"{path}: minLength not met")
        if len(instance) > schema.get("maxLength", 10**9): errors.append(f"{path}: maxLength exceeded")
        if "pattern" in schema and re.fullmatch(schema["pattern"], instance) is None: errors.append(f"{path}: pattern mismatch")
        if schema.get("format") == "date-time":
            try: datetime.fromisoformat(instance.replace("Z", "+00:00"))
            except ValueError: errors.append(f"{path}: invalid date-time")
        if schema.get("format") == "date":
            try: date.fromisoformat(instance)
            except ValueError: errors.append(f"{path}: invalid date")
    if isinstance(instance, (int, float)) and not isinstance(instance, bool):
        if instance < schema.get("minimum", float("-inf")): errors.append(f"{path}: below minimum")
        if instance > schema.get("maximum", float("inf")): errors.append(f"{path}: above maximum")
    for branch in schema.get("allOf", []):
        condition = branch.get("if", {})
        cond_props = condition.get("properties", {})
        applies = isinstance(instance, dict) and all(k in instance for k in condition.get("required", []))
        if applies:
            for key, spec in cond_props.items():
                if key in instance and "const" in spec and instance[key] != spec["const"]: applies = False
        if applies: errors.extend(validate_subset(instance, branch.get("then", {}), path))
    return errors


class GDEC04ContractTests(unittest.TestCase):
    def load_schema(self, name: str) -> dict[str, Any]:
        schema = json.loads((CONTRACTS / name).read_text(encoding="utf-8"))
        self.assertEqual(schema.get("$schema"), "https://json-schema.org/draft/2020-12/schema")
        self.assertEqual(schema.get("type"), "object")
        self.assertIs(schema.get("additionalProperties"), False)
        return schema

    def test_all_schemas_parse_and_are_closed_objects(self) -> None:
        for name in ["report-artifact.schema.json", "extracted-field.schema.json", "daily-record.schema.json",
                     "health-fact-write-proposal.schema.json", "decision-receipt.schema.json",
                     "reconciliation-receipt.schema.json", "proposal-batch.schema.json", "batch-receipt.schema.json"]:
            self.load_schema(name)

    def test_synthetic_fixtures_match_schemas(self) -> None:
        cases = [
            ("report_artifacts", "report-artifact.schema.json"),
            ("extracted_fields", "extracted-field.schema.json"),
            ("daily_records", "daily-record.schema.json"),
            ("proposals", "health-fact-write-proposal.schema.json"),
            ("decision_receipts", "decision-receipt.schema.json"),
            ("reconciliation_receipts", "reconciliation-receipt.schema.json"),
            ("proposal_batches", "proposal-batch.schema.json"),
            ("batch_receipts", "batch-receipt.schema.json"),
        ]
        for fixture_key, schema_name in cases:
            schema = self.load_schema(schema_name)
            for item in FIXTURES[fixture_key]:
                self.assertEqual(validate_subset(item, schema), [], f"{fixture_key}: {item}")

    def test_fixtures_explicitly_synthetic(self) -> None:
        self.assertIs(FIXTURES.get("synthetic_only"), True)
        self.assertEqual(FIXTURES.get("data_policy"), "synthetic_only")
        serialized = json.dumps(FIXTURES, ensure_ascii=False).lower()
        for forbidden in ["real_patient", "real_report", "production_subject", "身份证号码"]:
            self.assertNotIn(forbidden.lower(), serialized)

    def test_acceptance_matrix_has_76_unique_not_run_cases(self) -> None:
        with (TESTS / "gdec04_acceptance_matrix.csv").open(encoding="utf-8-sig", newline="") as stream:
            rows = list(csv.DictReader(stream))
        ids = [row["test_id"] for row in rows]
        self.assertEqual(len(rows), 76)
        self.assertEqual(len(ids), len(set(ids)))
        self.assertEqual(ids[0], "AT-001")
        self.assertEqual(ids[-1], "AT-076")
        self.assertTrue(all(row["status"] == "NOT_RUN" for row in rows))
        self.assertTrue(all(row["priority"] == "P0" for row in rows))

    def test_event_map_is_proposal_only_and_payload_allowlisted(self) -> None:
        content = (CONTRACTS / "gdec04-event-map.candidate.yaml").read_text(encoding="utf-8")
        self.assertIn("status: PROPOSED", content)
        self.assertIn("approval_required: true", content)
        self.assertEqual(content.count('approval_state: "PROPOSED"'), 13)
        for forbidden in ["ocr_text", "symptom_text", "medication_details", "credentials"]:
            self.assertIn(forbidden, content)
        for key in ["object_ref", "aggregate_version", "reason_code"]:
            self.assertIn(key, content)

    def test_core_outbox_repair_candidate_removes_m02_only_constraints(self) -> None:
        sql_path = REPO_ROOT / "00_权威合同_SingleSource" / "core_contracts.sql"
        source_sql = sql_path.read_text(encoding="utf-8")
        start = source_sql.index("CREATE TABLE m00_outbox")
        end = source_sql.index(") PARTITION BY RANGE(occurred_at);", start) + len(") PARTITION BY RANGE(occurred_at);")
        source_block = source_sql[start:end]
        candidate = (TESTS / "r01_m00_outbox_table_candidate.sql").read_text(encoding="utf-8")
        forbidden = ["metric_code", "ingestion_method", "fact_type", "source_tier", "lab_ref_low",
                     "structured_payload_json", "tier2b_confirmation"]
        for token in forbidden:
            self.assertIn(token, source_block, f"baseline defect changed; re-review patch precondition: {token}")
            self.assertNotIn(token, candidate)
        self.assertIn("payload jsonb NOT NULL", candidate)
        self.assertIn("jsonb_typeof(payload)", candidate)
        self.assertIn("authorization_epoch", candidate)

    def test_fact_only_constraints_remain_on_health_fact(self) -> None:
        sql_path = REPO_ROOT / "00_权威合同_SingleSource" / "core_contracts.sql"
        sql = sql_path.read_text(encoding="utf-8")
        start = sql.index("CREATE TABLE m02_health_facts")
        end = sql.index("CREATE INDEX facts_subject_time_idx", start)
        block = sql[start:end]
        for token in ["metric_code", "source_tier", "lab_ref_low", "tier2b_confirmation"]:
            self.assertIn(token, block)

    def test_m10_pg16_batch_uses_declared_cursor_columns(self) -> None:
        pg = (TESTS / "pg16_gdec04_regression.sql").read_text(encoding="utf-8")
        self.assertNotIn("source_cursor", pg)
        self.assertIn("payload_hash,cursor_before,cursor_after", pg)

    def test_candidate_schema_is_guarded_and_has_owner_boundaries(self) -> None:
        ddl = (TESTS / "gdec04_candidate_schema.sql").read_text(encoding="utf-8")
        for token in [
            "fm_v14_synthetic_gdec04_", "server_version_num",
            "m02r_report_artifact_versions", "m10_daily_record_versions",
            "m02_hfg_proposals", "m02_fact_source_evidence",
            "m02_fact_snapshot_manifests", "m02_fact_snapshot_members",
            "FORCE ROW LEVEL SECURITY", "fm_v14_m02r", "fm_v14_m10",
            "GDEC04_APPEND_ONLY_OBJECT"
        ]:
            self.assertIn(token, ddl)
        self.assertIn(r"\ir gdec04_candidate_schema.sql",
                      (TESTS / "pg16_gdec04_regression.sql").read_text(encoding="utf-8"))

    def test_pg16_regression_has_hard_guards(self) -> None:
        sql = (TESTS / "pg16_gdec04_regression.sql").read_text(encoding="utf-8")
        for token in ["fm_v14_synthetic_gdec04_", "server_version_num", "ROLLBACK", "m00_outbox", "m02_health_facts"]:
            self.assertIn(token, sql)

    def test_ci_pg16_service_is_disposable_tmpfs(self) -> None:
        repo_root = REPO_ROOT
        workflow = (repo_root / ".github" / "workflows" / "gdec04-static-contracts.yml").read_text(encoding="utf-8")
        self.assertIn("image: postgres:16", workflow)
        self.assertIn("--tmpfs /var/lib/postgresql/data", workflow)
        self.assertIn("fm_v14_synthetic_gdec04_ci", workflow)
        self.assertIn("actions/upload-artifact@v4", workflow)

    def test_runner_is_disposable_and_loopback_only(self) -> None:
        script = (ROOT / "run_gdec04_pg16_acceptance.ps1").read_text(encoding="utf-8")
        for token in ["--tmpfs", "127.0.0.1", "postgres:16", "fm_v14_synthetic_gdec04_", "--rm"]:
            self.assertIn(token, script)
        self.assertNotIn("docker volume rm", script.lower())
        self.assertNotIn("docker system prune", script.lower())


    def test_40_synthetic_reference_suite_is_exactly_40_cases(self) -> None:
        suite = (TESTS / "test_gdec04_40_synthetic.py").read_text(encoding="utf-8")
        methods = re.findall(r"^    def test_SYN_\d{3}_", suite, flags=re.MULTILINE)
        self.assertEqual(len(methods), 40)
        with (TESTS / "40_synthetic_acceptance_matrix.csv").open(encoding="utf-8-sig", newline="") as stream:
            rows = list(csv.DictReader(stream))
        self.assertEqual(len(rows), 40)
        self.assertEqual(len({row["synthetic_test_id"] for row in rows}), 40)

    def test_fact03_is_reserved_and_source_evidence_is_fact01_f04(self) -> None:
        mapping = (ROOT / "04_M02_FACT01-05对象字段与读写权威映射矩阵_V1.0候选版.md").read_text(encoding="utf-8")
        self.assertIn("FACT03保持RESERVED / OWNER_DECISION", mapping)
        self.assertIn("SourceEvidenceRef", mapping)
        self.assertIn("FACT01/F04", mapping)
        self.assertNotIn("FACT03的描述是补齐来源证据链", mapping)

    def test_candidate_schema_enforces_fact01_source_evidence_owner(self) -> None:
        ddl = (TESTS / "gdec04_candidate_schema.sql").read_text(encoding="utf-8")
        self.assertIn("m02_fact_version_sources", ddl)
        self.assertIn("gdec04_evidence_insert ON fm_v14.m02_fact_source_evidence FOR INSERT TO fm_v14_m02", ddl)
        self.assertNotIn("gdec04_evidence_insert ON fm_v14.m02_fact_source_evidence FOR INSERT TO fm_v14_m02,fm_v14_m02r", ddl)

    def test_m10_daily_record_excludes_high_frequency_raw_stream(self) -> None:
        ddl = (TESTS / "gdec04_candidate_schema.sql").read_text(encoding="utf-8")
        start = ddl.index("CREATE TABLE fm_v14.m10_daily_records")
        end = ddl.index("CREATE TABLE fm_v14.m10_daily_record_versions", start)
        block = ddl[start:end]
        self.assertIn("DIARY_ENTRY", block)
        self.assertNotIn("DEVICE_RAW_STREAM", block)
        self.assertIn("CREATE TABLE fm_v14.m10_device_cursors", ddl)
        self.assertIn("CREATE OR REPLACE FUNCTION fm_v14.m10_advance_device_cursor", ddl)
        self.assertNotIn("GRANT UPDATE ON fm_v14.m10_device_cursors TO fm_v14_m10", ddl)

    def test_pg16_regression_names_43_candidate_assertions(self) -> None:
        sql = (TESTS / "pg16_gdec04_regression.sql").read_text(encoding="utf-8")
        ids = set(re.findall(r"G04-PG-(\d{3})", sql))
        self.assertEqual(ids, {f"{i:03d}" for i in range(1, 44)})


    def test_machine_readable_field_crosswalk_is_complete_and_fact03_reserved(self) -> None:
        with (TESTS / "fact01_05_field_crosswalk.csv").open(encoding="utf-8-sig", newline="") as stream:
            rows = list(csv.DictReader(stream))
        self.assertGreaterEqual(len(rows), 150)
        fact03 = [row for row in rows if row["subdomain"] == "FACT03"]
        self.assertEqual(len(fact03), 1)
        self.assertEqual(fact03[0]["approval_status"], "RESERVED_OWNER_DECISION")


    def test_field_crosswalk_source_owner_is_resolved_per_field(self) -> None:
        with (TESTS / "fact01_05_field_crosswalk.csv").open(encoding="utf-8-sig", newline="") as stream:
            rows = list(csv.DictReader(stream))
        self.assertEqual(len(rows), 219)
        for row in rows:
            self.assertTrue(row["source_owner"].strip(), row)
            self.assertNotEqual(row["source_owner"], "source-owner-reference", row)
            self.assertNotIn("OWNER_TO_BE_CONFIRMED_BY_CR", row["source_owner"], row)
        fact03 = [row for row in rows if row["subdomain"] == "FACT03"]
        self.assertEqual(fact03[0]["source_owner"], "OWNER_DECISION")
        # Explicitly unresolved dependencies must be named, not hidden behind generic placeholders.
        unit_owner = [row for row in rows if row["object"] == "HealthFactVersion" and row["field"] == "unit_dictionary_release_ref"]
        self.assertIn("CR", unit_owner[0]["source_owner"])


    def test_field_crosswalk_has_explicit_physical_column_mapping(self) -> None:
        with (TESTS / "fact01_05_field_crosswalk.csv").open(encoding="utf-8-sig", newline="") as stream:
            rows = list(csv.DictReader(stream))
        self.assertEqual(len(rows), 219)
        self.assertIn("physical_column_mapping", rows[0])
        unmapped = 0
        for row in rows:
            physical = row["physical_column_mapping"].strip()
            self.assertTrue(physical, row)
            self.assertTrue(
                physical.startswith("fm_v14.") or physical.startswith("NOT_MAPPED") or physical.startswith("NONE"),
                row,
            )
            if physical.startswith("NOT_MAPPED"):
                unmapped += 1
                self.assertIn("CR", physical, row)
        self.assertEqual(unmapped, 71)


    def test_physical_mapping_gap_register_matches_crosswalk(self) -> None:
        with (TESTS / "fact01_05_field_crosswalk.csv").open(encoding="utf-8-sig", newline="") as stream:
            crosswalk = list(csv.DictReader(stream))
        with (TESTS / "fact01_05_physical_mapping_gaps.csv").open(encoding="utf-8-sig", newline="") as stream:
            gaps = list(csv.DictReader(stream))
        expected = {
            (row["subdomain"], row["object"], row["field"])
            for row in crosswalk
            if row["physical_column_mapping"].startswith("NOT_MAPPED")
        }
        actual = {(row["subdomain"], row["object"], row["field"]) for row in gaps}
        self.assertEqual(len(gaps), 71)
        self.assertEqual(len({row["gap_id"] for row in gaps}), 71)
        self.assertEqual(actual, expected)
        self.assertTrue(all(row["required_owner_decision"].strip() for row in gaps))
        self.assertTrue(all(row["approval_status"] in {"CANDIDATE_OWNER_REVIEW", "RESERVED_OWNER_DECISION"} for row in gaps))


    def test_hfg_idempotency_distinguishes_processing_from_completed_replay(self) -> None:
        ddl = (TESTS / "gdec04_candidate_schema.sql").read_text(encoding="utf-8")
        self.assertIn("processing_state text NOT NULL DEFAULT 'PROCESSING'", ddl)
        self.assertIn("operation_ref text NOT NULL", ddl)
        self.assertIn("original_receipt_ref text", ddl)
        self.assertIn("RETURN 'PROCESSING:'||old_operation", ddl)
        self.assertIn("RETURN 'REPLAY:'||old_receipt", ddl)
        self.assertIn("CREATE OR REPLACE FUNCTION fm_v14.gdec04_complete_idempotency", ddl)
        self.assertIn("CREATE OR REPLACE FUNCTION fm_v14.gdec04_transition_idempotency_state", ddl)
        self.assertIn("WAIT_INPUT", ddl)
        self.assertIn("WAIT_RULE", ddl)
        self.assertNotIn("GRANT SELECT,INSERT,UPDATE ON fm_v14.m02_hfg_idempotency_keys TO fm_v14_m02", ddl)
        self.assertIn("GRANT SELECT ON fm_v14.m02_hfg_idempotency_keys TO fm_v14_m02", ddl)
        self.assertNotIn("GRANT SELECT,INSERT ON fm_v14.m02_hfg_idempotency_keys TO fm_v14_m02", ddl)
        pg = (TESTS / "pg16_gdec04_regression.sql").read_text(encoding="utf-8")
        self.assertIn("same key/hash while waiting did not return original operation", pg)
        self.assertIn("completed replay did not reuse original receipt", pg)


if __name__ == "__main__":
    unittest.main(verbosity=2)
