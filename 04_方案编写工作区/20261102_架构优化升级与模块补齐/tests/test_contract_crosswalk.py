"""Negative and positive tests for the read-only SingleSource validator."""
from __future__ import annotations

import copy
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
CONTRACTS = BASE / "00_统一代码契约_SingleSource"
sys.path.insert(0, str(CONTRACTS))

import validate_contract_crosswalk as validator


def registry_record(**overrides):
    value = {
        "object_name": "synthetic_object",
        "module_owner": "M00",
        "formal_slice": "SYNTHETIC",
        "authoritative_write_owner": "M00",
        "projection_writer": None,
        "read_contract_owner": "M00",
        "migration_owner": "M00",
        "normative_status": "OWNED_CANDIDATE",
        "approval_status": "NOT_APPROVED",
    }
    value.update(overrides)
    return value


def base_mapping(field):
    return {
        "field": field,
        "owner": "M01",
        "python_type": "OpaqueValue",
        "sql_or_boundary": "trusted synthetic boundary",
        "constraint": "server-derived only",
    }


class RegistryTests(unittest.TestCase):
    def test_missing_projection_writer_key_fails_and_blocks_owner(self):
        registry = {"objects": [registry_record(projection_writer="REMOVE")]}
        del registry["objects"][0]["projection_writer"]
        statuses = {
            item["status"]
            for item in validator.check_projection_writer(registry)
        }
        self.assertIn("FAIL", statuses)
        self.assertIn("BLOCKED_OWNER", statuses)

    def test_explicit_null_is_not_treated_as_missing(self):
        registry = {"objects": [registry_record(projection_writer=None)]}
        findings = validator.check_projection_writer(registry)
        self.assertEqual(findings[0]["status"], "PASS")
        self.assertEqual(findings[1]["status"], "PASS")

    def test_validator_does_not_mutate_registry_input(self):
        registry = {"objects": [registry_record()]}
        before = copy.deepcopy(registry)
        validator.check_projection_writer(registry)
        self.assertEqual(registry, before)


class IdentityCrosswalkTests(unittest.TestCase):
    def test_duplicate_field_name_is_a_failure(self):
        mapping = base_mapping("subject_ref")
        crosswalk = {"mappings": [mapping, dict(mapping)]}
        findings = validator.check_identity_crosswalk(
            crosswalk,
            {"sources": {"CR-M01-033": "OPEN_NOT_APPROVED"}},
            None,
            None,
        )
        self.assertEqual(findings[0]["status"], "FAIL")

    def test_cr_matrix_exact_overlap_is_reproduced_but_remains_blocked(self):
        common = sorted(validator.EXPECTED_EXACT_OVERLAP)
        cr_only = [f"cr_field_{index:02d}" for index in range(14)]
        json_only = [f"json_field_{index:02d}" for index in range(14)]
        cr_fields = common + cr_only
        json_fields = common + json_only
        crosswalk = {
            "cr_status": "OPEN_NOT_APPROVED",
            "mappings": [base_mapping(name) for name in json_fields],
        }
        report = "8项精确重合为：" + ", ".join(common)
        findings = validator.check_identity_crosswalk(
            crosswalk,
            {"sources": {"CR-M01-033": "OPEN_NOT_APPROVED"}},
            cr_fields,
            report,
        )
        by_code = {item["code"]: item for item in findings}
        self.assertEqual(by_code["P0-A02-CR-APPROVAL"]["status"], "BLOCKED_CR")
        self.assertEqual(by_code["P0-A02-CR-APPROVAL"]["evidence"][2], "精确重合：8")
        self.assertEqual(by_code["P0-A02-RESOLUTION-METADATA"]["status"], "FAIL")

    def test_approved_cr_with_complete_mapping_can_pass(self):
        mapping = base_mapping("alpha")
        mapping.update({
            "disposition": "CANONICAL_FIELD",
            "source_port": "M01.SubjectPort",
            "trust_rule": "server-derived trusted context",
            "test_id": "AUTH01-SYNTH-001",
            "cr_status": "APPROVED",
        })
        crosswalk = {"cr_status": "APPROVED", "mappings": [mapping]}
        findings = validator.check_identity_crosswalk(
            crosswalk,
            {"sources": {"CR-M01-033": "APPROVED"}},
            ["alpha"],
            "1项精确重合为：alpha",
        )
        by_code = {item["code"]: item for item in findings}
        self.assertEqual(by_code["P0-A02-RESOLUTION-METADATA"]["status"], "PASS")
        self.assertEqual(by_code["P0-A02-CR-APPROVAL"]["status"], "PASS")

    def test_missing_resolution_metadata_is_not_silently_accepted(self):
        crosswalk = {"mappings": [base_mapping("subject_ref")]}
        findings = validator.check_identity_crosswalk(
            crosswalk,
            {"sources": {"CR-M01-033": "OPEN_NOT_APPROVED"}},
            None,
            None,
        )
        self.assertIn(
            "FAIL",
            [item["status"] for item in findings],
        )
        self.assertIn(
            "NOT_RUN",
            [item["status"] for item in findings],
        )


class FactAndM11Tests(unittest.TestCase):
    def test_fact_snapshot_owner_decision_blocks_cr032(self):
        registry = {
            "objects": [{
                "object_name": "FactSnapshot",
                "normative_status": "OWNER_DECISION",
            }]
        }
        findings = validator.check_fact_snapshot(
            registry,
            {"sources": {"CR-FACT01-032": "OPEN_NOT_APPROVED"}},
            "FactSnapshot is OWNED (candidate); Registry says OWNER_DECISION.",
            None,
        )
        self.assertEqual(findings[0]["status"], "BLOCKED_CR")

    def test_required_roles_sql_model_schema_drift_fails(self):
        python_source = """
class M11DomainSection:
    domain_code: str
    capability_contract_ref: OpaqueValue
    action_refs: tuple[str, ...]
"""
        schema = {
            "$defs": {
                "M11DomainSection": {
                    "properties": {
                        "domain_code": {"type": "string"},
                        "capability_contract_ref": {"type": "string"},
                        "action_refs": {"type": "array"},
                    }
                }
            }
        }
        sql = """
CREATE TABLE m11_plan_domain_sections (
    domain_code text NOT NULL,
    capability_contract_ref text NOT NULL,
    action_refs text[] NOT NULL,
    required_roles text[] NOT NULL
);
"""
        findings = validator.check_m11_required_roles(
            python_source, schema, sql, "required_roles source is not decided"
        )
        by_code = {item["code"]: item for item in findings}
        self.assertEqual(by_code["P0-A04-MODEL-SQL-MAPPING"]["status"], "FAIL")
        self.assertEqual(by_code["P0-A04-OWNER-DECISION"]["status"], "BLOCKED_OWNER")

    def test_capability_scalar_is_structurally_consistent_but_dual_source_blocks(self):
        python_source = """
class M11DomainSection:
    capability_contract_ref: OpaqueValue
"""
        schema = {
            "$defs": {
                "M11DomainSection": {
                    "properties": {
                        "capability_contract_ref": {"type": "string"}
                    }
                }
            }
        }
        sql = """
CREATE TABLE m11_plan_domain_sections (
    capability_contract_ref text NOT NULL
);
"""
        spec = "DOM-MEDINFO and DOM-CARE map to capability_contract_ref."
        findings = validator.check_m11_capability(python_source, schema, sql, spec)
        by_code = {item["code"]: item for item in findings}
        self.assertEqual(by_code["P0-A05-CAPABILITY-SHAPE"]["status"], "PASS")
        self.assertEqual(by_code["P0-A05-OWNER-DECISION"]["status"], "BLOCKED_OWNER")


class PersistenceAndSafetyTests(unittest.TestCase):
    def test_m04_runtime_objects_without_mapping_are_blocked(self):
        spec = "TaskPlanVersion DAG ActionDecision ExecutionAttempt TaskCheckpoint"
        findings = validator.check_m04_runtime_objects(
            {"objects": []}, "", {}, "", spec, {"sources": {}}
        )
        statuses = [item["status"] for item in findings]
        self.assertIn("BLOCKED_OWNER", statuses)
        self.assertIn("BLOCKED_CR", statuses)
        evidence = " ".join(findings[0]["evidence"])
        self.assertIn("TaskCheckpoint", evidence)

    def test_worker_lease_and_dlq_without_registry_are_blocked(self):
        source_spec = "m00_worker_leases and m00_worker_dead_letters"
        findings = validator.check_worker_objects(
            {"objects": []}, "", {}, "", source_spec, {"sources": {}}
        )
        statuses = [item["status"] for item in findings]
        self.assertIn("BLOCKED_OWNER", statuses)
        self.assertIn("BLOCKED_CR", statuses)

    def test_consent_candidate_ddl_without_compatibility_cr_is_blocked(self):
        sql = """
CREATE TABLE m01_consents (
    consent_id uuid PRIMARY KEY,
    status text NOT NULL
);
"""
        auth03 = (
            "Slice0 contained m01_consents and m01_subject_grants. "
            "Consent physical CREATE is not defined before compatibility CR approval."
        )
        findings = validator.check_consent_compatibility(
            {"sources": {}},
            sql,
            {"production_usable": False},
            auth03,
        )
        by_code = {item["code"]: item for item in findings}
        self.assertEqual(by_code["P0-A08-CONSENT-CR"]["status"], "BLOCKED_CR")
        self.assertEqual(by_code["P0-A08-SYNTHETIC-GATE"]["status"], "PASS")

    def test_m16_dual_scripts_without_owner_decision_are_blocked(self):
        with tempfile.TemporaryDirectory() as directory:
            decision_path = Path(directory) / "m16_retrieval_owner_decision.json"
            manifest = {
                "files": [
                    {"path": "retrieval_extensions.sql"},
                    {"path": "m16_retrieval_extensions.sql"},
                ]
            }
            readme = "P0-A-09 conflict; 不得自动选择或执行任一脚本。"
            old_sql = "ALTER TABLE fm_v14.m16_knowledge_chunks ADD COLUMN embedding public.vector;"
            new_sql = "-- NEW synthetic DB only; use this M16 canonical entry point."
            findings = validator.check_m16_retrieval_entry(
                manifest, readme, old_sql, new_sql, decision_path
            )
            self.assertEqual(findings[0]["status"], "BLOCKED_OWNER")


class SourceParserTests(unittest.TestCase):
    def test_xlsx_reader_extracts_field_column(self):
        main_ns = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
        rel_ns = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
        package_ns = "http://schemas.openxmlformats.org/package/2006/relationships"
        workbook = (
            f'<workbook xmlns="{main_ns}" xmlns:r="{rel_ns}">'
            '<sheets><sheet name="01_核心字段Crosswalk" sheetId="1" r:id="rId1"/>'
            "</sheets></workbook>"
        )
        relationships = (
            f'<Relationships xmlns="{package_ns}">'
            '<Relationship Id="rId1" Type="worksheet" Target="worksheets/sheet1.xml"/>'
            "</Relationships>"
        )
        worksheet = (
            f'<worksheet xmlns="{main_ns}"><sheetData>'
            '<row r="1"><c r="A1" t="inlineStr"><is><t>字段</t></is></c>'
            '<c r="B1" t="inlineStr"><is><t>语义</t></is></c></row>'
            '<row r="2"><c r="A2" t="inlineStr"><is><t>account_ref</t></is></c></row>'
            '<row r="3"><c r="A3" t="inlineStr"><is><t>subject_ref</t></is></c></row>'
            "</sheetData></worksheet>"
        )
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "matrix.xlsx"
            with zipfile.ZipFile(path, "w") as archive:
                archive.writestr("xl/workbook.xml", workbook)
                archive.writestr("xl/_rels/workbook.xml.rels", relationships)
                archive.writestr("xl/worksheets/sheet1.xml", worksheet)
            self.assertEqual(
                validator.xlsx_field_values(path),
                ["account_ref", "subject_ref"],
            )

    def test_docx_reader_extracts_document_text(self):
        namespace = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
        document = (
            f'<w:document xmlns:w="{namespace}"><w:body><w:p>'
            "<w:r><w:t>FactSnapshot OWNED (candidate)</w:t></w:r>"
            "</w:p></w:body></w:document>"
        )
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "sample.docx"
            with zipfile.ZipFile(path, "w") as archive:
                archive.writestr("word/document.xml", document)
            self.assertIn("FactSnapshot OWNED (candidate)", validator.docx_text(path))


class StatusTests(unittest.TestCase):
    def test_fail_has_precedence_over_blockers(self):
        findings = [
            {"status": "BLOCKED_CR"},
            {"status": "BLOCKED_OWNER"},
            {"status": "FAIL"},
            {"status": "NOT_RUN"},
        ]
        self.assertEqual(validator.aggregate_status(findings), "FAIL")

    def test_all_pass_is_the_only_pass_state(self):
        self.assertEqual(
            validator.aggregate_status([{"status": "PASS"}, {"status": "PASS"}]),
            "PASS",
        )
        self.assertEqual(
            validator.aggregate_status([{"status": "NOT_RUN"}]),
            "NOT_RUN",
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
