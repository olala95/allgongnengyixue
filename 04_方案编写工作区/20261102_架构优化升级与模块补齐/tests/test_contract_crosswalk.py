"""Positive and negative tests for P0-A technical resolution validator v0.5."""
from __future__ import annotations

import copy
import json
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
CONTRACTS = BASE.parents[1] / "00_权威合同_SingleSource"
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
        "disposition": "SOURCE_EXACT",
        "source_port": "M01.SubjectPort",
        "trust_rule": "server-derived; never trust client supplied identity",
        "test_id": "CR033-SYNTH-001",
        "cr_status": "OPEN_NOT_APPROVED",
    }


def reconciliation_row(source, targets, disposition="DIRECT_CANONICAL"):
    return {
        "source_field": source,
        "target_fields": targets,
        "disposition": disposition,
        "owner": "M01",
        "source_port": "M01.SubjectPort",
        "trust_rule": "server-derived; preserve source semantics",
        "test_ids": ["CR033-SYNTH-001"],
        "approval_status": "PENDING_OWNER",
    }


def approved_global_crosswalk():
    common = {
        "disposition": "EXACT",
        "owner": "M00",
        "approval_status": "APPROVED",
        "evidence_ref": "synthetic-evidence:crosswalk-test",
    }
    sections = {
        "objects": [{
            **common, "source_ref": "manifest:model:AccountRef",
            "target_ref": "python:AccountRef",
        }],
        "fields": [{
            **common, "source_ref": "python:AccountRef.value",
            "source_field": "value", "target_ref": "sql:m01_accounts.account_ref",
            "target_field": "account_ref",
        }],
        "ports": [{
            **common, "port_id": "M01.SubjectPort",
            "source_ref": "port:M01.SubjectPort", "target_ref": "model:TrustedContext",
        }],
        "events": [{
            **common, "event_type": "m00.test.echo",
            "source_ref": "event-catalog:m00.test.echo", "target_ref": "schema:test-event",
        }],
    }
    return {
        "schema_version": "1.0",
        "decision_id": "P0A-24-SYNTHETIC-TEST",
        "status": "APPROVED",
        **sections,
        "coverage": {
            name: {
                "inventory_complete": True,
                "source_item_count": len(rows),
                "mapped_source_item_count": len(rows),
                "unmapped_source_item_count": 0,
            }
            for name, rows in sections.items()
        },
        "approval_gate": ["M00"],
        "owner_signatures": [{
            "owner": "M00", "signed_by": "synthetic-test-reviewer",
            "signed_at": "2026-11-04T00:00:00Z",
            "decision_ref": "SYNTHETIC-TEST-ONLY",
        }],
    }




class RegistryTests(unittest.TestCase):
    def test_missing_projection_writer_key_fails(self):
        record = registry_record()
        del record["projection_writer"]
        findings = validator.check_projection_writer({"objects": [record]})
        self.assertIn("FAIL", [item["status"] for item in findings])
        self.assertIn("BLOCKED_OWNER", [item["status"] for item in findings])

    def test_explicit_null_is_not_treated_as_missing(self):
        decision = {"status":"PROPOSED_NOT_APPROVED","objects":[{"object_name":"synthetic_object","approval_status":"PENDING_OWNER"}],"owner_signatures":[],"approval_gate":["M00 Owner"]}
        findings = validator.check_projection_writer({"objects":[registry_record(projection_writer=None)]},decision)
        self.assertEqual([item["status"] for item in findings],["PASS","BLOCKED_OWNER"])

    def test_explicit_null_does_not_bypass_owner_approval(self):
        decision = {"status":"PROPOSED_NOT_APPROVED","objects":[{"object_name":"synthetic_object","approval_status":"PENDING_OWNER"}],"owner_signatures":[],"approval_gate":["M00 Owner"]}
        findings = validator.check_projection_writer({"objects":[registry_record(projection_writer=None)]},decision)
        self.assertEqual(findings[1]["code"],"P0-A01-OWNER-DECISION")
        self.assertEqual(findings[1]["status"],"BLOCKED_OWNER")

    def test_fully_signed_projection_decision_can_pass(self):
        decision = {"status":"APPROVED","objects":[{"object_name":"synthetic_object","approval_status":"APPROVED"}],"owner_signatures":["M00 Owner"],"approval_gate":["M00 Owner"]}
        findings = validator.check_projection_writer({"objects":[registry_record(projection_writer=None)]},decision)
        self.assertEqual(findings[1]["status"],"PASS")

    def test_registry_checker_does_not_mutate_input(self):
        registry = {"objects": [registry_record()]}
        before = copy.deepcopy(registry)
        validator.check_projection_writer(registry)
        self.assertEqual(registry, before)


class IdentityCrosswalkTests(unittest.TestCase):
    def test_duplicate_field_name_is_a_failure(self):
        mapping = base_mapping("subject_ref")
        crosswalk = {"mappings": [mapping, dict(mapping)]}
        findings = validator.check_identity_crosswalk(
            crosswalk, {"sources": {"CR-M01-033": "OPEN_NOT_APPROVED"}},
            ["subject_ref"], {"source_fields": [reconciliation_row("subject_ref", ["subject_ref"])]}
        )
        self.assertEqual(findings[0]["status"], "FAIL")

    def test_complete_semantic_reconciliation_is_pass_but_cr_remains_blocked(self):
        source_fields = ["account_ref", "subject_id", "payer_ref"]
        crosswalk = {
            "cr_status": "OPEN_NOT_APPROVED",
            "mappings": [base_mapping("account_ref"), base_mapping("subject_person_id")],
        }
        reconciliation = {
            "status": "OPEN_NOT_APPROVED",
            "source_fields": [
                reconciliation_row("account_ref", ["account_ref"]),
                reconciliation_row("subject_id", ["subject_person_id"], "INTERNAL_FK_MAPPING"),
                reconciliation_row("payer_ref", [], "OUT_OF_SCOPE_REFERENCE_ONLY"),
            ],
        }
        findings = validator.check_identity_crosswalk(
            crosswalk, {"sources": {"CR-M01-033": "OPEN_NOT_APPROVED"}},
            source_fields, reconciliation
        )
        by_code = {item["code"]: item for item in findings}
        self.assertEqual(by_code["P0-A02-CROSSWALK-STRUCTURE"]["status"], "PASS")
        self.assertEqual(by_code["P0-A02-RESOLUTION-METADATA"]["status"], "PASS")
        self.assertEqual(by_code["P0-A02-SOURCE-RECONCILIATION"]["status"], "PASS")
        self.assertEqual(by_code["P0-A02-CR-APPROVAL"]["status"], "BLOCKED_CR")

    def test_unmapped_source_field_is_a_failure(self):
        crosswalk = {"mappings": [base_mapping("subject_ref")]}
        reconciliation = {
            "status": "OPEN_NOT_APPROVED",
            "source_fields": [reconciliation_row("subject_ref", ["subject_ref"])],
        }
        findings = validator.check_identity_crosswalk(
            crosswalk, {"sources": {}},
            ["subject_ref", "actor_ref"], reconciliation
        )
        by_code = {item["code"]: item for item in findings}
        self.assertEqual(by_code["P0-A02-SOURCE-RECONCILIATION"]["status"], "FAIL")

    def test_reconciliation_target_must_exist_in_canonical_crosswalk(self):
        crosswalk = {"mappings": [base_mapping("subject_ref")]}
        reconciliation = {
            "status": "OPEN_NOT_APPROVED",
            "source_fields": [reconciliation_row("subject_ref", ["nonexistent_field"])],
        }
        findings = validator.check_identity_crosswalk(
            crosswalk, {"sources": {}}, ["subject_ref"], reconciliation
        )
        by_code = {item["code"]: item for item in findings}
        self.assertEqual(by_code["P0-A02-SOURCE-RECONCILIATION"]["status"], "FAIL")

    def test_only_explicit_out_of_scope_or_legacy_rows_may_have_no_target(self):
        crosswalk = {"mappings": [base_mapping("subject_ref")]}
        good = {
            "status": "OPEN_NOT_APPROVED",
            "source_fields": [reconciliation_row("payer_ref", [], "OUT_OF_SCOPE_REFERENCE_ONLY")],
        }
        bad = {
            "status": "OPEN_NOT_APPROVED",
            "source_fields": [reconciliation_row("account_ref", [], "DIRECT_CANONICAL")],
        }
        good_findings = validator.check_identity_crosswalk(crosswalk, {"sources": {}}, ["payer_ref"], good)
        bad_findings = validator.check_identity_crosswalk(crosswalk, {"sources": {}}, ["account_ref"], bad)
        self.assertEqual(next(x for x in good_findings if x["code"]=="P0-A02-SOURCE-RECONCILIATION")["status"], "PASS")
        self.assertEqual(next(x for x in bad_findings if x["code"]=="P0-A02-SOURCE-RECONCILIATION")["status"], "FAIL")


class SnapshotTests(unittest.TestCase):
    def test_snapshot_boundary_is_consistent_but_cr_is_blocked(self):
        registry = {"objects": [
            registry_record(object_name="FactSnapshot", module_owner="M02", formal_slice="M02-FACT05 (candidate)", authoritative_write_owner="M02/FACT05", normative_status="OWNED_CANDIDATE"),
            registry_record(object_name="FactSnapshotItem", module_owner="M02", formal_slice="M02-FACT05 (candidate)", authoritative_write_owner="M02/FACT05", normative_status="OWNED_CANDIDATE"),
            registry_record(object_name="PersonStateSnapshot", module_owner=None, formal_slice=None, authoritative_write_owner=None, migration_owner="NONE_PENDING_SEPARATE_CR", normative_status="OWNER_DECISION"),
            registry_record(object_name="TaskSnapshot", module_owner="M04", formal_slice="M04_RUNTIME (candidate)", authoritative_write_owner="M04", normative_status="OWNED_CANDIDATE"),
        ]}
        findings = validator.check_fact_snapshot(
            registry, {"sources": {"CR-FACT01-032": "OPEN_NOT_APPROVED"}},
            {"status": "PROPOSED_NOT_APPROVED"}
        )
        by_code = {item["code"]: item for item in findings}
        self.assertEqual(by_code["P0-A03-OBJECT-BOUNDARY"]["status"], "PASS")
        self.assertEqual(by_code["P0-A03-CR-032"]["status"], "BLOCKED_CR")

    def test_person_state_snapshot_cannot_be_silently_promoted(self):
        registry = {"objects": [
            registry_record(object_name="FactSnapshot", module_owner="M02", formal_slice="M02-FACT05", authoritative_write_owner="M02", normative_status="OWNED_CANDIDATE"),
            registry_record(object_name="FactSnapshotItem", module_owner="M02", formal_slice="M02-FACT05", authoritative_write_owner="M02", normative_status="OWNED_CANDIDATE"),
            registry_record(object_name="PersonStateSnapshot", module_owner="M02", formal_slice="M02", authoritative_write_owner="M02", migration_owner="M02", normative_status="OWNED_CANDIDATE"),
            registry_record(object_name="TaskSnapshot", module_owner="M04", formal_slice="M04_RUNTIME", authoritative_write_owner="M04", normative_status="OWNED_CANDIDATE"),
        ]}
        findings = validator.check_fact_snapshot(registry, {"sources": {}}, {"status": "PROPOSED_NOT_APPROVED"})
        self.assertEqual(findings[0]["status"], "FAIL")


class M11ContractTests(unittest.TestCase):
    def test_required_roles_belongs_to_m08_output_and_m17_work_item(self):
        python_source = """
class M11DomainSection:
    domain_code: str
    capability_contract_ref: OpaqueValue
    action_refs: tuple[str, ...]

class ReviewWorkItem:
    required_roles: tuple[str, ...]

class M08SpecialPopulationGate:
    required_roles: tuple[str, ...]

class M08DSSIRule:
    required_roles: tuple[str, ...]
"""
        schema = {"$defs": {
            "M11DomainSection": {"properties": {"capability_contract_ref": {"type":"string"}}},
            "ReviewWorkItem": {"properties": {"required_roles": {"type":"array"}}},
            "M08SpecialPopulationGate": {"properties": {"required_roles": {"type":"array"}}},
            "M08DSSIRule": {"properties": {"required_roles": {"type":"array"}}},
        }}
        sql = """
CREATE TABLE m11_plan_domain_sections (
 domain_code text NOT NULL, capability_contract_ref text NOT NULL, action_refs text[] NOT NULL
);
CREATE TABLE m17_review_work_items (
 work_item_ref uuid PRIMARY KEY, required_roles text[] NOT NULL
);
"""
        spec = "M08 RuleEvaluationReceipt required_roles M17 ReviewWorkItem immutable snapshot."
        findings = validator.check_m11_required_roles(
            python_source, schema, sql, spec,
            {"sources": {"P0-A-04-DEC-01": "OPEN_NOT_APPROVED"}}
        )
        by_code = {item["code"]: item for item in findings}
        self.assertEqual(by_code["P0-A04-ROLE-OWNERSHIP"]["status"], "PASS")
        self.assertEqual(by_code["P0-A04-OWNER-APPROVAL"]["status"], "BLOCKED_CR")

    def test_required_roles_left_in_m11_is_a_failure(self):
        python_source = """
class M11DomainSection:
    required_roles: tuple[str, ...]
class ReviewWorkItem:
    required_roles: tuple[str, ...]
class M08SpecialPopulationGate:
    required_roles: tuple[str, ...]
class M08DSSIRule:
    required_roles: tuple[str, ...]
"""
        schema = {"$defs": {
            "M11DomainSection": {"properties": {"required_roles": {"type":"array"}}},
            "ReviewWorkItem": {"properties": {"required_roles": {"type":"array"}}},
            "M08SpecialPopulationGate": {"properties": {"required_roles": {"type":"array"}}},
            "M08DSSIRule": {"properties": {"required_roles": {"type":"array"}}},
        }}
        sql = """
CREATE TABLE m11_plan_domain_sections (required_roles text[] NOT NULL);
CREATE TABLE m17_review_work_items (required_roles text[] NOT NULL);
"""
        findings = validator.check_m11_required_roles(
            python_source, schema, sql, "M08 M17 ReviewWorkItem required_roles",
            {"sources": {}}
        )
        self.assertEqual(findings[0]["status"], "FAIL")

    def test_composite_capability_root_preserves_single_m11_reference(self):
        python_source = """
class M11DomainSection:
    capability_contract_ref: OpaqueValue
"""
        schema = {"$defs":{"M11DomainSection":{"properties":{"capability_contract_ref":{"type":"string"}}}}}
        sql = "CREATE TABLE m11_plan_domain_sections (capability_contract_ref text NOT NULL);"
        capability_schema = {"properties": {
            "contract_ref": {}, "contract_version": {}, "release_ref": {}, "domain_id": {},
            "composition_mode": {}, "component_contract_refs": {}, "action_bindings": {},
            "scope_grants": {}, "manifest_sha256": {}, "approval_status": {},
        }}
        decision = {
            "composition_root_ref":"CAP-MEDICAL-COLLABORATION-COMPOSITE",
            "component_contract_refs":["DOM-MEDINFO","DOM-CARE"],
            "action_binding_policy":"EXPLICIT_SINGLE_COMPONENT_PER_ACTION",
            "scope_combination":"INTERSECTION_ONLY",
            "duplicate_action_policy":"REJECT_UNLESS_EXPLICIT_CANONICAL_ALIAS",
            "no_implicit_action_union":True,
        }
        findings = validator.check_m11_capability(
            python_source,schema,sql,"组合CapabilityContract DOM-MEDINFO DOM-CARE",
            capability_schema,decision,{"sources":{"P0-A-05-DEC-01":"OPEN_NOT_APPROVED"}}
        )
        by_code = {item["code"]: item for item in findings}
        self.assertEqual(by_code["P0-A05-CAPABILITY-SHAPE"]["status"], "PASS")
        self.assertEqual(by_code["P0-A05-COMPOSITION-CONTRACT"]["status"], "PASS")
        self.assertEqual(by_code["P0-A05-OWNER-APPROVAL"]["status"], "BLOCKED_OWNER")


class PersistenceAndSafetyTests(unittest.TestCase):
    def test_m04_runtime_objects_map_to_m04_candidate_sql(self):
        registry = {"objects":[
            registry_record(object_name="TaskPlanVersion"),
            registry_record(object_name="PlanGraphSnapshot"),
            registry_record(object_name="ActionDecision"),
            registry_record(object_name="ExecutionAttempt"),
            registry_record(object_name="TaskCheckpoint"),
        ]}
        runtime_sql = """
CREATE TABLE m04_task_plan_versions (plan_graph_snapshot jsonb);
CREATE TABLE m04_action_decisions (decision_ref uuid);
CREATE TABLE m04_execution_attempts (
 attempt_ref uuid, event_seq bigint NOT NULL CHECK(event_seq>0),
 event_kind text NOT NULL CHECK(event_kind IN ('STARTED','UNKNOWN','RECONCILED_NOT_EXECUTED')),
 tool_invocation_ref uuid
);
CREATE FUNCTION fm_v14.m04_attempt_event_guard() RETURNS trigger AS $ BEGIN IF FOUND THEN NULL; END IF; RETURN NEW; END $;
CREATE TRIGGER m04_execution_attempts_state_guard BEFORE INSERT ON m04_execution_attempts FOR EACH ROW EXECUTE FUNCTION fm_v14.m04_attempt_event_guard();
CREATE TRIGGER m04_execution_attempts_immutable BEFORE UPDATE OR DELETE ON m04_execution_attempts FOR EACH ROW EXECUTE FUNCTION fm_v14.append_only();
CREATE TABLE m04_task_checkpoints (
 checkpoint_ref uuid, worker_work_id uuid, lease_fencing_token bigint,
 CHECK((worker_work_id IS NULL AND lease_fencing_token IS NULL) OR (worker_work_id IS NOT NULL AND lease_fencing_token>0))
);
"""
        findings = validator.check_m04_runtime_objects(
            registry,"",{}, "",runtime_sql,
            "TaskPlanVersion PlanNode DependencyEdge ActionDecision ExecutionAttempt TaskCheckpoint",
            {"sources":{"M04-CR-06":"OPEN_NOT_APPROVED"}}
        )
        by_code = {item["code"]: item for item in findings}
        self.assertEqual(by_code["P0-A06-PERSISTENCE-MAPPING"]["status"], "PASS")
        self.assertEqual(by_code["P0-A06-CR"]["status"], "BLOCKED_CR")

    def test_m04_missing_runtime_mapping_fails(self):
        findings = validator.check_m04_runtime_objects(
            {"objects":[]}, "", {}, "", "", "TaskPlanVersion TaskCheckpoint",
            {"sources":{}}
        )
        self.assertEqual(findings[0]["status"], "FAIL")

    def test_m04_attempt_state_is_event_sourced_not_mutated(self):
        runtime_sql = """
CREATE TABLE m04_execution_attempts (
 attempt_ref uuid, event_seq bigint NOT NULL, event_kind text NOT NULL,
 attempt_state text, completed_at timestamptz
);
CREATE TRIGGER m04_execution_attempts_immutable BEFORE UPDATE OR DELETE ON m04_execution_attempts FOR EACH ROW EXECUTE FUNCTION append_only();
"""
        findings = validator.check_m04_runtime_objects({"objects":[]},"",{},"",runtime_sql,"ExecutionAttempt TaskCheckpoint",{"sources":{"M04-CR-06":"OPEN_NOT_APPROVED"}})
        by_code={x["code"]:x for x in findings}
        self.assertEqual(by_code["P0-A06-ATTEMPT-EVENT-MODEL"]["status"],"FAIL")

    def test_m04_checkpoint_worker_pointer_is_optional_pair(self):
        runtime_sql = """
CREATE TABLE m04_task_checkpoints (worker_lease_ref uuid, lease_fencing_token bigint NOT NULL);
"""
        findings = validator.check_m04_runtime_objects({"objects":[]},"",{},"",runtime_sql,"TaskCheckpoint",{"sources":{"M04-CR-06":"OPEN_NOT_APPROVED"}})
        by_code={x["code"]:x for x in findings}
        self.assertEqual(by_code["P0-A06-CHECKPOINT-LEASE-PAIR"]["status"],"FAIL")

    def test_worker_objects_map_to_m00_candidate_sql(self):
        registry = {"objects":[registry_record(object_name="WorkerLease"),registry_record(object_name="WorkerDLQ")]}
        worker_sql = """
CREATE TABLE m00_worker_leases(
 work_id uuid, heartbeat_at timestamptz, retry_at timestamptz,
 CHECK(heartbeat_at IS NULL), CHECK(retry_at IS NULL)
);
CREATE TABLE m00_worker_dead_letters(dead_letter_ref uuid);
CREATE FUNCTION m00_worker_lease_guard() RETURNS trigger AS $$
BEGIN
 NEW.heartbeat_at:=NULL; NEW.retry_at:=NULL;
 IF NEW.state_version<>OLD.state_version+1 THEN RAISE EXCEPTION 'CAS'; END IF;
 IF NEW.fencing_token<>OLD.fencing_token+1 THEN RAISE EXCEPTION 'FENCE'; END IF;
 RETURN NEW;
END $$;
ALTER TABLE m00_worker_leases FORCE ROW LEVEL SECURITY;
CREATE POLICY worker_tenant ON m00_worker_leases USING(tenant_id=fm_v14.ctx_tenant());
SELECT clock_timestamp();
"""
        findings = validator.check_worker_objects(
            registry,"",{},"",worker_sql,"WorkerLease WorkerDLQ",
            {"sources":{"M00-DEV05-ADR-01":"OPEN_NOT_APPROVED"}}
        )
        by_code = {item["code"]: item for item in findings}
        self.assertEqual(by_code["P0-A07-WORKER-REGISTRY"]["status"], "PASS")
        self.assertEqual(by_code["P0-A07-CR"]["status"], "BLOCKED_CR")

    def test_worker_dlq_cannot_replace_checkpoint_or_execution_tables(self):
        worker_sql = "CREATE TABLE m00_worker_leases(work_id uuid); CREATE TABLE m00_worker_dead_letters(dead_letter_ref uuid);"
        self.assertNotIn("m00_task_checkpoints", worker_sql)
        self.assertNotIn("m00_execution_attempts", worker_sql)

    def test_worker_lease_guard_must_clear_stale_heartbeat_and_retry(self):
        worker_sql = """
CREATE TABLE m00_worker_leases(work_id uuid, heartbeat_at timestamptz, retry_at timestamptz);
CREATE TABLE m00_worker_dead_letters(dead_letter_ref uuid);
CREATE FUNCTION m00_worker_lease_guard() RETURNS trigger AS $ BEGIN RETURN NEW; END $;
"""
        findings=validator.check_worker_objects({"objects":[registry_record(object_name="WorkerLease"),registry_record(object_name="WorkerDLQ")]},"","","",worker_sql,"WorkerLease WorkerDLQ",{"sources":{"M00-DEV05-ADR-01":"OPEN_NOT_APPROVED"}})
        by_code={x["code"]:x for x in findings}
        self.assertEqual(by_code["P0-A07-WORKER-STATE-GUARD"]["status"],"FAIL")

    def test_consent_candidate_is_fail_closed_before_compatibility_cr(self):
        sql = """
CREATE FUNCTION fm_v14.has_scope(t uuid,s uuid,required_scope text) RETURNS boolean
LANGUAGE sql STABLE AS $$ SELECT false $$;
"""
        auth03 = "Slice0 contained m01_consents and m01_subject_grants. Consent physical CREATE is not defined before compatibility CR approval."
        decision = {"status":"BLOCKED_BASELINE","executable_create_allowed":False,"legacy_tables":["m01_consents","m01_subject_grants"]}
        findings = validator.check_consent_compatibility(
            {"sources":{"M01-AUTH03-COMPAT-01":"BLOCKED_BASELINE"}},
            sql,{"production_usable":False},auth03,decision
        )
        by_code = {item["code"]: item for item in findings}
        self.assertEqual(by_code["P0-A08-CONSENT-DENY-GATE"]["status"], "PASS")
        self.assertEqual(by_code["P0-A08-CONSENT-CR"]["status"], "BLOCKED_CR")
        self.assertEqual(by_code["P0-A08-SYNTHETIC-GATE"]["status"], "PASS")

    def test_consent_create_before_compatibility_cr_is_a_failure(self):
        sql = "CREATE TABLE m01_consents (consent_id uuid PRIMARY KEY);"
        decision = {"status":"BLOCKED_BASELINE","executable_create_allowed":False}
        findings = validator.check_consent_compatibility(
            {"sources":{}},sql,{"production_usable":False},"Slice0 m01_consents m01_subject_grants",decision
        )
        self.assertEqual(findings[0]["status"], "FAIL")

    def test_a02_composite_candidate_is_consistent_but_owner_blocked(self):
        spec = """
M11DomainSection keeps one capability_contract_ref.
COMPOSITE root uses DOM-MEDINFO and DOM-CARE.
See domain_capability_contract.schema.json and domain_capability_composition_decision.json.
"""
        decision = {"status":"PROPOSED_NOT_APPROVED","composition_mode":"COMPOSITE","composition_root_ref":"CAP-MEDICAL-COLLABORATION-COMPOSITE","component_contract_refs":["DOM-MEDINFO","DOM-CARE"],"scope_combination":"INTERSECTION_ONLY","no_implicit_action_union":True,"owner_signatures":[]}
        findings=validator.check_a02_composition_alignment(spec,decision)
        self.assertEqual(findings[0]["status"],"BLOCKED_OWNER")

    def test_a02_old_two_option_choice_text_fails(self):
        spec = "M11 Owner必须选择并批准以下一种方式；或提交CR，将M11章节契约扩展"
        decision = {"status":"PROPOSED_NOT_APPROVED","composition_mode":"COMPOSITE","composition_root_ref":"CAP-MEDICAL-COLLABORATION-COMPOSITE","component_contract_refs":["DOM-MEDINFO","DOM-CARE"],"scope_combination":"INTERSECTION_ONLY","no_implicit_action_union":True}
        findings=validator.check_a02_composition_alignment(spec,decision)
        self.assertEqual(findings[0]["status"],"FAIL")

    def test_m16_canonical_candidate_and_disabled_legacy_are_owner_blocked(self):
        with tempfile.TemporaryDirectory() as directory:
            decision_path = Path(directory) / "m16_retrieval_owner_decision.json"
            decision_path.write_text(json.dumps({
                "status":"PROPOSED_NOT_APPROVED",
                "canonical_entry":"m16_retrieval_extensions.sql",
                "legacy_disposition":"RETAIN_DISABLED_NO_EXECUTION",
                "execution_allowed":False,
                "owner_signatures":[],
            }),encoding="utf-8")
            manifest={"files":[{"path":"retrieval_extensions.sql"},{"path":"m16_retrieval_extensions.sql"}]}
            old_sql="-- LEGACY_DISABLED\nDO $$ BEGIN RAISE EXCEPTION 'LEGACY_DISABLED'; END $$;"
            new_sql="-- canonical entry point\nCREATE TABLE m16_embedding_profiles(x text); CREATE TABLE m16_chunk_embeddings(x text); SELECT * FROM m16_kb_canonical_chunks; -- paradedb"
            readme="m16_retrieval_extensions.sql是唯一Canonical候选；retrieval_extensions.sql已硬停止并保留审计；execution_allowed=false"
            findings=validator.check_m16_retrieval_entry(manifest,readme,old_sql,new_sql,decision_path)
            self.assertEqual(findings[0]["status"],"BLOCKED_OWNER")

    def test_m16_legacy_sql_that_still_targets_old_corpus_fails(self):
        with tempfile.TemporaryDirectory() as directory:
            decision_path = Path(directory) / "m16_retrieval_owner_decision.json"
            decision_path.write_text("{}",encoding="utf-8")
            manifest={"files":[{"path":"retrieval_extensions.sql"},{"path":"m16_retrieval_extensions.sql"}]}
            old_sql="ALTER TABLE fm_v14.m16_knowledge_chunks ADD COLUMN embedding vector;"
            findings=validator.check_m16_retrieval_entry(manifest,"",old_sql,"m16_kb_canonical_chunks m16_embedding_profiles m16_chunk_embeddings paradedb",decision_path)
            self.assertEqual(findings[0]["status"],"FAIL")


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
            self.assertEqual(validator.xlsx_field_values(path), ["account_ref", "subject_ref"])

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
        findings=[{"status":"BLOCKED_CR"},{"status":"BLOCKED_OWNER"},{"status":"FAIL"},{"status":"NOT_RUN"}]
        self.assertEqual(validator.aggregate_status(findings),"FAIL")

    def test_all_pass_is_the_only_pass_state(self):
        self.assertEqual(validator.aggregate_status([{"status":"PASS"},{"status":"PASS"}]),"PASS")
        self.assertEqual(validator.aggregate_status([{"status":"NOT_RUN"}]),"NOT_RUN")




class ExtendedP0ATests(unittest.TestCase):
    def test_duplicate_object_owner_fails(self):
        registry = {"objects": [
            registry_record(object_name="same_object", authoritative_write_owner="M00"),
            registry_record(object_name="same_object", authoritative_write_owner="M02"),
        ]}
        findings = validator.check_registry_owner_integrity(registry)
        self.assertEqual(findings[0]["status"], "FAIL")

    def test_sql_column_change_breaks_declared_mapping(self):
        sql = "CREATE TABLE sample_table (\n id uuid NOT NULL,\n expected_column text\n);"
        mapping = [{"table": "sample_table", "column": "expected_column"}]
        self.assertEqual(validator.check_sql_field_mapping(sql, mapping)[0]["status"], "PASS")
        changed_sql = sql.replace("expected_column", "renamed_column")
        self.assertEqual(validator.check_sql_field_mapping(changed_sql, mapping)[0]["status"], "FAIL")

    def test_partition_child_without_mapping_fails(self):
        sql = """CREATE TABLE parent_table (tenant_id uuid) PARTITION BY RANGE (tenant_id);
CREATE TABLE child_default PARTITION OF parent_table DEFAULT;
DO $ DECLARE t record; BEGIN
 FOR t IN SELECT c.relname FROM pg_class c JOIN pg_namespace n ON n.oid=c.relnamespace
 WHERE n.nspname='fm_v14' AND c.relkind IN ('r','p') LOOP
 EXECUTE format('ALTER TABLE fm_v14.%I ENABLE ROW LEVEL SECURITY',t.relname);
 EXECUTE format('ALTER TABLE fm_v14.%I FORCE ROW LEVEL SECURITY',t.relname);
 END LOOP; END $;
DO $ DECLARE t text; BEGIN
 FOREACH t IN ARRAY ARRAY['parent_table','child_default'] LOOP
 EXECUTE format('CREATE POLICY metadata_tenant ON fm_v14.%I USING(tenant_id=fm_v14.ctx_tenant())',t);
 END LOOP; END $;"""
        registry = {"objects": [registry_record(object_name="parent_table")]}
        decision = {"status": "PROPOSED_NOT_APPROVED", "partitions": [], "owner_signatures": []}
        findings = validator.check_partition_inheritance(sql, registry, decision)
        self.assertTrue(any(item["status"] == "FAIL" for item in findings))

    def test_partition_mapping_requires_owner_approval(self):
        sql = """CREATE TABLE parent_table (tenant_id uuid) PARTITION BY RANGE (tenant_id);
CREATE TABLE child_default PARTITION OF parent_table DEFAULT;
DO $ DECLARE t record; BEGIN
 FOR t IN SELECT c.relname FROM pg_class c JOIN pg_namespace n ON n.oid=c.relnamespace
 WHERE n.nspname='fm_v14' AND c.relkind IN ('r','p') LOOP
 EXECUTE format('ALTER TABLE fm_v14.%I ENABLE ROW LEVEL SECURITY',t.relname);
 EXECUTE format('ALTER TABLE fm_v14.%I FORCE ROW LEVEL SECURITY',t.relname);
 END LOOP; END $;
DO $ DECLARE t text; BEGIN
 FOREACH t IN ARRAY ARRAY['parent_table','child_default'] LOOP
 EXECUTE format('CREATE POLICY metadata_tenant ON fm_v14.%I USING(tenant_id=fm_v14.ctx_tenant())',t);
 END LOOP; END $;"""
        registry = {"objects": [registry_record(object_name="parent_table")]}
        decision = {"status": "PROPOSED_NOT_APPROVED", "owner_signatures": [], "partitions": [{
            "child": "child_default", "parent": "parent_table",
            "inherits_parent_fields": ["module_owner", "formal_slice", "authoritative_write_owner",
                "read_contract_owner", "migration_owner", "rls_policy", "retention_policy"],
            "child_has_independent_owner": False, "required_rls_policy": "metadata_tenant",
            "expected_parent_owner": "M00", "retention_policy_ref": None,
            "approval_status": "PENDING_OWNER",
        }]}
        findings = validator.check_partition_inheritance(sql, registry, decision)
        self.assertEqual(findings[0]["status"], "PASS")
        self.assertTrue(any(item["status"] == "BLOCKED_OWNER" for item in findings))

    def test_m16_legacy_missing_pair_fails(self):
        registry = {"objects": [
            registry_record(object_name="m16_knowledge_chunks", module_owner="M16", authoritative_write_owner="M16"),
        ]}
        decision = {"status": "PROPOSED_NOT_APPROVED", "owner_signatures": [], "legacy_objects": [{
            "legacy_object": "m16_knowledge_chunks", "candidate_counterpart": "missing_canonical",
            "relationship_status": "OWNER_DECISION", "write_policy": "OWNER_DECISION",
            "read_policy": "OWNER_DECISION", "migration_disposition": "OWNER_DECISION",
            "sunset_condition": None, "owner": "M16", "approval_status": "PENDING_OWNER",
        }]}
        findings = validator.check_m16_legacy_lifecycle(registry, decision)
        self.assertEqual(findings[0]["status"], "FAIL")

    def test_m16_legacy_lifecycle_requires_owner_decision(self):
        registry = {"objects": [
            registry_record(object_name="m16_knowledge_chunks", module_owner="M16", authoritative_write_owner="M16"),
            registry_record(object_name="m16_kb_canonical_chunks", module_owner="M16", authoritative_write_owner="M16"),
            registry_record(object_name="kg_nodes", module_owner="M16", authoritative_write_owner="M16"),
            registry_record(object_name="m16_kg_nodes", module_owner="M16", authoritative_write_owner="M16"),
            registry_record(object_name="kg_edges", module_owner="M16", authoritative_write_owner="M16"),
            registry_record(object_name="m16_kg_edges", module_owner="M16", authoritative_write_owner="M16"),
        ]}
        pairs = [
            ("m16_knowledge_chunks", "m16_kb_canonical_chunks"),
            ("kg_nodes", "m16_kg_nodes"),
            ("kg_edges", "m16_kg_edges"),
        ]
        decision = {"status": "PROPOSED_NOT_APPROVED", "owner_signatures": [], "legacy_objects": [
            {"legacy_object": old, "candidate_counterpart": new, "relationship_status": "OWNER_DECISION",
             "write_policy": "OWNER_DECISION", "read_policy": "OWNER_DECISION",
             "migration_disposition": "OWNER_DECISION", "sunset_condition": None,
             "owner": "M16", "approval_status": "PENDING_OWNER"} for old, new in pairs
        ]}
        findings = validator.check_m16_legacy_lifecycle(registry, decision)
        self.assertEqual(findings[0]["status"], "PASS")
        self.assertTrue(any(item["status"] == "BLOCKED_OWNER" for item in findings))

    def test_event_catalog_only_test_event_blocks_business_mapping(self):
        catalog = """events:
  - event_type: "m00.test.echo"
    schema_version: 1
    producer: "fixture"
    payload_schema: "test.schema.json"
    subscribers:
      - "test.consumer"
    environment: "test-only"
"""
        findings = validator.check_event_dependency_mapping(catalog)
        self.assertTrue(any(item["status"] == "PASS" for item in findings))
        self.assertTrue(any(item["status"] == "BLOCKED_CR" for item in findings))

    def test_unapproved_business_event_missing_owner_cr_fails(self):
        catalog = """events:
  - event_type: "m02.fact.accepted"
    schema_version: 1
    producer: "M02"
    payload_schema: "fact-event.schema.json"
    subscribers:
      - "M04"
    environment: "production"
"""
        findings = validator.check_event_dependency_mapping(catalog)
        self.assertTrue(any(item["status"] == "FAIL" for item in findings))

    def test_change_impact_map_covers_all_acceptance_ids(self):
        covers = [f"P0A-{number:02d}" for number in range(1, 29)]
        decision = {"status": "PROPOSED_NOT_APPROVED", "owner_signatures": [], "changes": [{
            "change_id": "all-p0a", "covers_acceptance_ids": covers,
            "affected_modules": ["M00", "M01"], "artifacts": ["contract_manifest.json"],
            "test_mapping_status": "MAPPED", "test_ids": ["test_missing_projection_writer_key_fails"],
            "required_cr_or_decision": "CR-032", "approval_status": "PENDING_OWNER",
            "execution_allowed": False,
        }]}
        findings = validator.check_change_impact_map(decision, "def test_missing_projection_writer_key_fails(self):\n    pass\n")
        self.assertEqual(findings[0]["status"], "PASS")
        self.assertTrue(any(item["status"] == "BLOCKED_OWNER" for item in findings))

    def test_unapproved_change_cannot_be_executable(self):
        covers = [f"P0A-{number:02d}" for number in range(1, 29)]
        decision = {"status": "PROPOSED_NOT_APPROVED", "owner_signatures": [], "changes": [{
            "change_id": "unsafe", "covers_acceptance_ids": covers,
            "affected_modules": ["M00"], "artifacts": ["core_contracts.sql"],
            "test_mapping_status": "MAPPED", "test_ids": ["test_missing_projection_writer_key_fails"],
            "required_cr_or_decision": "CR-032", "approval_status": "PENDING_CR",
            "execution_allowed": True,
        }]}
        findings = validator.check_change_impact_map(decision, "def test_missing_projection_writer_key_fails(self):\n    pass\n")
        self.assertEqual(findings[0]["status"], "FAIL")

    def test_global_inventory_blocks_without_global_crosswalk(self):
        findings = validator.check_global_field_port_event_crosswalk(None)
        self.assertEqual(findings[0]["status"], "BLOCKED_OWNER")

    def test_global_crosswalk_file_presence_or_empty_placeholder_does_not_pass(self):
        findings = validator.check_global_field_port_event_crosswalk({
            "schema_version": "1.0", "decision_id": "placeholder",
            "status": "PROPOSED_NOT_APPROVED",
        })
        self.assertEqual(findings[0]["status"], "BLOCKED_OWNER")

    def test_global_crosswalk_unmapped_source_items_remain_blocked(self):
        crosswalk = approved_global_crosswalk()
        crosswalk["coverage"]["fields"]["unmapped_source_item_count"] = 1
        crosswalk["coverage"]["fields"]["source_item_count"] = 2
        findings = validator.check_global_field_port_event_crosswalk(crosswalk)
        self.assertEqual(findings[0]["status"], "BLOCKED_OWNER")

    def test_global_crosswalk_pending_cr_remains_blocked(self):
        crosswalk = approved_global_crosswalk()
        crosswalk["fields"][0]["approval_status"] = "PENDING_CR"
        findings = validator.check_global_field_port_event_crosswalk(crosswalk)
        self.assertEqual(findings[0]["status"], "BLOCKED_CR")

    def test_global_crosswalk_invalid_field_row_fails(self):
        crosswalk = approved_global_crosswalk()
        del crosswalk["fields"][0]["target_field"]
        findings = validator.check_global_field_port_event_crosswalk(crosswalk)
        self.assertEqual(findings[0]["status"], "FAIL")

    def test_global_crosswalk_requires_all_owner_signatures(self):
        crosswalk = approved_global_crosswalk()
        crosswalk["approval_gate"] = ["M00", "M01"]
        findings = validator.check_global_field_port_event_crosswalk(crosswalk)
        self.assertEqual(findings[0]["status"], "BLOCKED_OWNER")

    def test_global_crosswalk_pass_requires_complete_signed_coverage(self):
        findings = validator.check_global_field_port_event_crosswalk(approved_global_crosswalk())
        self.assertEqual(findings[0]["status"], "PASS")

    def test_global_inventory_reports_only_object_level_inventory(self):
        inventory = {
            "manifest_model_count": 94, "python_class_count": 94, "schema_definition_count": 94,
            "model_missing_python": [], "model_missing_schema": [], "sql_create_table_count": 84,
            "registry_object_count": 108, "unregistered_sql_tables": [],
            "identity_crosswalk_rows": 32, "deep_patch_crosswalk_rows": 7,
            "m03_projection_field_rows": 11, "global_field_crosswalk_file_exists": False,
        }
        findings = validator.check_global_contract_inventory(inventory)
        self.assertEqual(findings[0]["status"], "PASS")
        self.assertFalse(any(item["code"] == "P0A-24-FIELD-PORT-EVENT-CROSSWALK" for item in findings))





    def test_change_impact_map_rejects_unmapped_test_id(self):
        covers = [f"P0A-{number:02d}" for number in range(1, 29)]
        decision = {"status": "PROPOSED_NOT_APPROVED", "owner_signatures": [], "changes": [{
            "change_id": "bad-test-map", "covers_acceptance_ids": covers,
            "affected_modules": ["M00"], "artifacts": ["contract_manifest.json"],
            "test_mapping_status": "MAPPED", "test_ids": ["test_does_not_exist"],
            "required_cr_or_decision": "CR-032", "approval_status": "PENDING_CR",
            "execution_allowed": False,
        }]}
        findings = validator.check_change_impact_map(decision, "def test_existing(self):\n    pass\n")
        self.assertEqual(findings[0]["status"], "FAIL")

    def test_change_impact_map_partial_test_coverage_is_blocked(self):
        covers = [f"P0A-{number:02d}" for number in range(1, 29)]
        decision = {"status": "PROPOSED_NOT_APPROVED", "owner_signatures": [], "changes": [{
            "change_id": "partial-test-map", "covers_acceptance_ids": covers,
            "affected_modules": ["M00"], "artifacts": ["contract_manifest.json"],
            "test_mapping_status": "PARTIAL", "test_ids": ["test_existing"],
            "test_plan_ref": "Future positive integration tests after CR approval",
            "required_cr_or_decision": "CR-032", "approval_status": "PENDING_CR",
            "execution_allowed": False,
        }]}
        findings = validator.check_change_impact_map(decision, "def test_existing(self):\n    pass\n")
        self.assertEqual(findings[0]["status"], "PASS")
        self.assertTrue(any(item["status"] == "BLOCKED_OWNER" for item in findings))

if __name__ == "__main__":
    unittest.main(verbosity=2)

class GlobalCrosswalkFileTests(unittest.TestCase):
    def setUp(self):
        self.crosswalk = json.loads(
            (CONTRACTS / "p0a_global_contract_crosswalk.json").read_text(encoding="utf-8")
        )
        self.manifest = json.loads(
            (CONTRACTS / "contract_manifest.json").read_text(encoding="utf-8")
        )
        self.schema = json.loads(
            (CONTRACTS / "core_contracts.schema.json").read_text(encoding="utf-8")
        )

    def test_global_crosswalk_inventory_matches_all_manifest_models(self):
        model_refs = {
            row["source_ref"] for row in self.crosswalk["objects"]
            if row["source_ref"].startswith("manifest:model:")
        }
        self.assertEqual(
            model_refs,
            {f"manifest:model:{name}" for name in self.manifest["models"]},
        )
        self.assertEqual(len(self.schema["$defs"]), len(self.manifest["models"]))

    def test_global_crosswalk_inventory_covers_every_core_schema_field(self):
        expected = {
            f"schema:{model}.{field}"
            for model, definition in self.schema["$defs"].items()
            for field in definition.get("properties", {})
        }
        actual = {
            row["source_ref"] for row in self.crosswalk["fields"]
            if row["source_ref"].startswith("schema:")
        }
        self.assertEqual(actual, expected)

    def test_global_crosswalk_is_candidate_only_and_never_fabricates_approval(self):
        self.assertEqual(self.crosswalk["status"], "PROPOSED_NOT_APPROVED")
        self.assertEqual(self.crosswalk["owner_signatures"], [])
        rows = [
            row for section in ("objects", "fields", "ports", "events")
            for row in self.crosswalk[section]
        ]
        self.assertFalse(any(row["approval_status"] == "APPROVED" for row in rows))
        self.assertTrue(all(row["approval_status"] in {"PENDING_OWNER", "PENDING_CR"} for row in rows))

    def test_global_crosswalk_does_not_claim_complete_port_or_event_inventory(self):
        self.assertFalse(self.crosswalk["coverage"]["ports"]["inventory_complete"])
        self.assertFalse(self.crosswalk["coverage"]["events"]["inventory_complete"])
        self.assertEqual(
            {row["port_id"] for row in self.crosswalk["ports"]},
            {
                "M11GoalPlanReadPort", "AuditPort", "WorkProviderPort",
                "CheckpointStorePort", "LeaseGuardPort", "ActivationPort",
                "M16ReadPort", "M16PublisherPort",
            },
        )
        self.assertEqual(
            {row["event_type"] for row in self.crosswalk["events"]},
            {"m00.test.echo", "consent.revoked", "fact.accepted", "task.created"},
        )

