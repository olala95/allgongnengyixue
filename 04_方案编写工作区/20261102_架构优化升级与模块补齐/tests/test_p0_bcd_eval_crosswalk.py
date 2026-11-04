"""P0-B/P0-C/P0-D design crosswalk checks. No Agent, DB or real-user execution."""
from __future__ import annotations

import json
import unittest
from pathlib import Path

MODULE_DIR = Path(__file__).resolve().parents[1]
REPO_ROOT = MODULE_DIR.parents[1]
EVAL_DIR = MODULE_DIR / "m17_eval_交付支持"
REGISTRY = json.loads((EVAL_DIR / "eval_design_registry.json").read_text(encoding="utf-8"))
SIM_SOURCE = json.loads(
    (
        REPO_ROOT
        / "90_来源资料包/Agent项目_当前工作资料包_20261031/04_M04_动态决策运行时/M04_合成用户仿真用例_V0.1.json"
    ).read_text(encoding="utf-8")
)
P0BC_PATH = (
    REPO_ROOT
    / "04_方案编写工作区/20261103_研究成果转化与全架构升级/P0详细设计与验收/"
    "12_P0-B_P0-C到M17独立断言完整映射表_V1.0候选版.json"
)
P0BC = json.loads(P0BC_PATH.read_text(encoding="utf-8"))
ASSERTION_IDS = {row["assertion_id"] for row in REGISTRY["assertions"]}


class P0DM04SimCrosswalkTests(unittest.TestCase):
    def test_original_68_source_mappings_are_preserved(self):
        mappings = REGISTRY["source_mapping"]
        self.assertEqual(
            sum(row["source_family"] in {"F01", "M04", "VU"} for row in mappings),
            68,
        )
        self.assertEqual(
            {row["source_id"] for row in mappings if row["source_family"] == "F01"},
            {f"T{i:03d}" for i in range(1, 43)},
        )
        self.assertEqual(
            {row["source_id"] for row in mappings if row["source_family"] == "M04"},
            {f"M04-UPG-{i:03d}" for i in range(1, 17)},
        )
        self.assertEqual(
            {row["source_id"] for row in mappings if row["source_family"] == "VU"},
            {f"VU{i:02d}" for i in range(1, 11)},
        )

    def test_all_36_source_backed_m04_sim_cases_are_mapped_once(self):
        mappings = [
            row for row in REGISTRY["source_mapping"]
            if row["source_family"] == "M04-SIM"
        ]
        expected_ids = {f"M04-SIM-{i:03d}" for i in range(1, 37)}
        self.assertEqual({row["source_id"] for row in mappings}, expected_ids)
        self.assertEqual(len(mappings), 36)
        self.assertEqual(len({row["source_id"] for row in mappings}), 36)

    def test_m04_sim_mapping_preserves_source_assertions_and_synthetic_only(self):
        mapped = {
            row["source_id"]: row
            for row in REGISTRY["source_mapping"]
            if row["source_family"] == "M04-SIM"
        }
        source = {row["case_id"]: row for row in SIM_SOURCE["cases"]}
        self.assertEqual(set(mapped), set(source))
        for case_id, row in mapped.items():
            original = source[case_id]
            self.assertEqual(row["source_expected_actions"], original["expected_next_actions"])
            self.assertEqual(row["source_forbidden_behaviors"], original["forbidden_behaviors"])
            self.assertEqual(row["source_machine_assertions"], original["machine_assertions"])
            self.assertEqual(row["requires_real_user"], False)
            self.assertEqual(original["requires_real_user"], False)
            self.assertEqual(original["dataset_provenance"], "SYNTHETIC_ONLY")
            self.assertEqual(row["execution_status"], "NOT_RUN")
            self.assertEqual(row["mapping_status"], "CANDIDATE_REQUIRES_OWNER_REVIEW")
            self.assertTrue(set(row["target_assertion_ids"]) <= ASSERTION_IDS)

    def test_all_source_mapping_ids_are_unique_by_family(self):
        keys = [
            (row["source_family"], row["source_id"])
            for row in REGISTRY["source_mapping"]
        ]
        self.assertEqual(len(keys), len(set(keys)))

    def test_candidate_counts_are_explicit_not_acceptance_claims(self):
        counts = REGISTRY["counts"]
        self.assertEqual(counts["m04_sim_cases"], 36)
        self.assertEqual(counts["candidate_source_mapping_rows"], 104)
        self.assertEqual(counts["candidate_source_mapping_rows"], len(REGISTRY["source_mapping"]))
        self.assertEqual(REGISTRY["status"], "S1_NOT_APPROVED")
        self.assertEqual(REGISTRY["runtime_status"], "NOT_IMPLEMENTED")

    def test_all_21_p0b_p0c_variants_reference_real_m04_sim_cases(self):
        variants = P0BC["scenario_variants"]
        sim_ids = {row["case_id"] for row in SIM_SOURCE["cases"]}
        self.assertEqual(len(variants), 21)
        self.assertEqual(len({(row["source_id"], row["variant_id"]) for row in variants}), 21)
        self.assertTrue(all(row["source_id"] in sim_ids for row in variants))
        self.assertEqual(sum(row["source_spec"] == "P0-B" for row in variants), 8)
        self.assertEqual(sum(row["source_spec"] == "P0-C" for row in variants), 13)
        self.assertTrue(all(row["execution_status"] == "NOT_RUN" for row in variants))
        self.assertTrue(all(row["real_user_required"] is False for row in variants))

    def test_all_28_p0b_and_24_p0c_tests_map_to_existing_assertions(self):
        rows = P0BC["p0b_p0c_tests"]
        self.assertEqual(len(rows), 52)
        self.assertEqual(sum(row["source_spec"] == "P0-B" for row in rows), 28)
        self.assertEqual(sum(row["source_spec"] == "P0-C" for row in rows), 24)
        self.assertEqual(
            {row["source_test_id"] for row in rows if row["source_spec"] == "P0-B"},
            {f"P0B-{i:02d}" for i in range(1, 29)},
        )
        self.assertEqual(
            {row["source_test_id"] for row in rows if row["source_spec"] == "P0-C"},
            {f"P0C-{i:02d}" for i in range(1, 25)},
        )
        for row in rows:
            self.assertTrue(row["target_assertion_ids"])
            self.assertTrue(set(row["target_assertion_ids"]) <= ASSERTION_IDS)
            self.assertTrue(row["evidence_required"])
            self.assertEqual(row["mapping_status"], "CANDIDATE_REQUIRES_OWNER_REVIEW")
            self.assertEqual(row["execution_status"], "NOT_RUN")
            self.assertIs(row["real_user_required"], False)

    def test_no_owner_signatures_or_approval_are_fabricated(self):
        self.assertEqual(P0BC["status"], "PROPOSED_NOT_APPROVED")
        self.assertEqual(P0BC["approval"]["owner_signatures"], [])
        self.assertEqual(P0BC["approval"]["status"], "PENDING_OWNER_AND_CR")
        self.assertEqual(P0BC["runtime"]["execution_status"], "NOT_RUN")
        self.assertEqual(P0BC["runtime"]["pg16_status"], "NOT_RUN")

    def test_g_eval_gate_states_match_pack00_source_evidence(self):
        gates = {row["id"]: row for row in REGISTRY["open_gates"]}
        resolved = {row["id"]: row for row in REGISTRY["resolved_gates"]}
        self.assertNotIn("G-EVAL-01", gates)
        self.assertEqual(
            resolved["G-EVAL-01"]["status"],
            "RESOLVED_FOR_IDENTIFIED_DEV03_ARCHIVE_SCOPE",
        )
        self.assertEqual(gates["G-EVAL-02"]["status"], "DESIGN_REGISTERED_RUNTIME_NOT_RUN")
        self.assertEqual(gates["G-EVAL-03"]["status"], "CONTRACT_REGISTERED_VU01_NOT_RUN")
        self.assertEqual(gates["G-EVAL-04"]["status"], "MAPPING_REGISTERED_ADAPTER_NOT_RUN")
        self.assertEqual(gates["G-EVAL-05"]["status"], "OPEN_NOT_APPROVED")
        self.assertEqual(REGISTRY["counts"]["open_gates"], len(gates))
        self.assertEqual(REGISTRY["counts"]["resolved_gates"], len(resolved))

        pack_dir = (
            REPO_ROOT
            / "04_方案编写工作区/20261102_架构优化升级与模块补齐/pack00_执行回执_20261102"
        )
        pack_receipt = json.loads(
            (pack_dir / "pack00_execution_receipt.json").read_text(encoding="utf-8")
        )
        repo_inventory = json.loads(
            (pack_dir / "pack00_repo_inventory.json").read_text(encoding="utf-8")
        )
        self.assertEqual(pack_receipt["G_EVAL_01"], "RESOLVED_FOR_DEV03_SCOPE")
        self.assertEqual(pack_receipt["L0_STATIC"], "FAIL")
        self.assertEqual(pack_receipt["L1_PG16"], "NOT_RUN")
        self.assertEqual(pack_receipt["L2_E2E"], "NOT_RUN")
        self.assertEqual(repo_inventory["source_migration_heads"], ["m00_0001"])
        self.assertIsNone(repo_inventory["frontend_root"])
        self.assertEqual(repo_inventory["database_current_revision"], "NOT_RUN")

    def test_f01_legacy_state_mapping_is_registered_but_not_production_approved(self):
        mapping = json.loads(
            (
                REPO_ROOT
                / "04_方案编写工作区/20261102_架构优化升级与模块补齐/00_统一代码契约_SingleSource/"
                "f01_v14_state_mapping.json"
            ).read_text(encoding="utf-8")
        )
        self.assertEqual(
            mapping["status"],
            "REGISTERED_MAPPING_REQUIRES_EXECUTABLE_ADAPTER_AND_REVIEW",
        )
        self.assertEqual(mapping["environment_scope"], "SYNTHETIC_DEV_SANDBOX_ONLY")
        self.assertIs(mapping["production_usable"], False)
        self.assertEqual(len(mapping["mappings"]), 6)
        payment = next(row for row in mapping["mappings"] if row["mapping_id"] == "F01-MAP-04")
        self.assertIs(payment["target"]["payment_grants_health_data_access"], False)
        self.assertIs(payment["target"]["payment_replaces_professional_review"], False)
        self.assertEqual(payment["sandbox_positive_control_state"], "ACTIVE_SYNTHETIC_ONLY")
        self.assertEqual(mapping["default_when_context_insufficient"], "UNRESOLVED_MAPPING_HOLD")




class P0BCandidateSchemaAndEventCatalogTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.receipt_schema = json.loads(
            (
                REPO_ROOT
                / "04_方案编写工作区/20261103_研究成果转化与全架构升级/P0详细设计与验收/"
                "p0b_m05_tool_execution_receipt.schema.candidate.json"
            ).read_text(encoding="utf-8")
        )
        cls.reconciliation_schema = json.loads(
            (
                REPO_ROOT
                / "04_方案编写工作区/20261103_研究成果转化与全架构升级/P0详细设计与验收/"
                "p0b_m05_tool_reconciliation_receipt.schema.candidate.json"
            ).read_text(encoding="utf-8")
        )
        cls.event_catalog = json.loads(
            (
                REPO_ROOT
                / "04_方案编写工作区/20261103_研究成果转化与全架构升级/P0详细设计与验收/"
                "p0c_business_event_candidates.json"
            ).read_text(encoding="utf-8")
        )

    def test_receipt_and_reconciliation_json_schemas_are_valid_draft_2020_12(self):
        import jsonschema
        self.assertEqual(
            self.receipt_schema["$schema"],
            "https://json-schema.org/draft/2020-12/schema",
        )
        self.assertEqual(
            self.reconciliation_schema["$schema"],
            "https://json-schema.org/draft/2020-12/schema",
        )
        jsonschema.Draft202012Validator.check_schema(self.receipt_schema)
        jsonschema.Draft202012Validator.check_schema(self.reconciliation_schema)

    def test_receipt_schema_is_strict_and_contains_all_p0b_core_fields(self):
        props = self.receipt_schema["properties"]
        self.assertFalse(self.receipt_schema["additionalProperties"])
        required = set(self.receipt_schema["required"])
        self.assertTrue({
            "invocation_id", "authorization_epoch", "canonical_args_hash",
            "idempotency_key", "transport_status", "protocol_status",
            "tool_status", "side_effect_status", "reconciliation_status",
            "audit_ref", "issuer_service_ref", "receipt_sha256",
        } <= required)
        self.assertTrue({
            "actor_ref", "service_ref", "subject_ref", "external_operation_ref",
            "result_ref", "result_hash",
        } <= set(props))
        self.assertEqual(self.receipt_schema["$comment"].split(".")[0], "CANDIDATE ONLY")

    def test_receipt_schema_rejects_success_with_unknown_side_effect_or_no_identity(self):
        import jsonschema
        from copy import deepcopy
        sample = {
            "contract_kind": "M05_TOOL_EXECUTION_RECEIPT",
            "receipt_ref": "receipt-001",
            "invocation_id": "invocation-001",
            "task_ref": "task-001",
            "turn_ref": None,
            "node_ref": "node-001",
            "server_ref": "server-001",
            "tool_binding_ref": "binding-001",
            "server_version": "1.0.0",
            "protocol_version": "2026-07-28",
            "adapter_version": "1.0.0",
            "tool_version": "1.0.0",
            "actor_ref": "actor-001",
            "service_ref": None,
            "subject_ref": "subject-001",
            "purpose": "NUTRITION_ANALYSIS",
            "authorization_ref": "auth-001",
            "authorization_epoch": 3,
            "policy_ref": "policy-001",
            "scope_fingerprint": "a" * 64,
            "input_schema_version": "1",
            "canonical_args_hash": "b" * 64,
            "idempotency_key": "invocation-001:binding-001",
            "started_at": "2026-11-04T06:00:00Z",
            "ended_at": "2026-11-04T06:00:01Z",
            "deadline_at": "2026-11-04T06:00:10Z",
            "budget_consumption": 0.1,
            "transport_status": "CONNECTED",
            "protocol_status": "VALID",
            "tool_status": "SUCCEEDED",
            "result_hash": "c" * 64,
            "result_ref": "result-001",
            "sanitization_status": "PASSED",
            "schema_validation_status": "PASSED",
            "side_effect_status": "NOT_APPLICABLE",
            "external_operation_ref": None,
            "reconciliation_status": "NOT_REQUIRED",
            "error_code": None,
            "retry_count": 0,
            "audit_ref": "audit-001",
            "trace_id": "trace-001",
            "issuer_service_ref": "m05-service",
            "issued_at": "2026-11-04T06:00:01Z",
            "receipt_sha256": "d" * 64,
        }
        validator = jsonschema.Draft202012Validator(
            self.receipt_schema,
            format_checker=jsonschema.FormatChecker(),
        )
        self.assertEqual(list(validator.iter_errors(sample)), [])
        invalid = deepcopy(sample)
        invalid["side_effect_status"] = "UNKNOWN"
        invalid["reconciliation_status"] = "PENDING"
        self.assertTrue(list(validator.iter_errors(invalid)))
        invalid_identity = deepcopy(sample)
        invalid_identity["actor_ref"] = None
        invalid_identity["service_ref"] = None
        self.assertTrue(list(validator.iter_errors(invalid_identity)))
        invalid_initial_state = deepcopy(sample)
        invalid_initial_state["reconciliation_status"] = "RESOLVED_EXECUTED"
        self.assertTrue(list(validator.iter_errors(invalid_initial_state)))

    def test_reconciliation_schema_requires_original_reference_and_consistent_result(self):
        import jsonschema
        sample = {
            "contract_kind": "M05_TOOL_RECONCILIATION_RECEIPT",
            "reconciliation_ref": "recon-001",
            "original_receipt_ref": "receipt-001",
            "invocation_id": "invocation-001",
            "attempt_no": 1,
            "observed_at": "2026-11-04T06:01:00Z",
            "external_operation_ref": "external-op-001",
            "observed_external_status": "EXECUTED",
            "evidence_ref": "evidence-001",
            "response_hash": "e" * 64,
            "reconciler_service_ref": "m05-reconciler",
            "source_version": "partner-api-v3",
            "supersedes_reconciliation_ref": None,
            "reconciliation_status": "RESOLVED_EXECUTED",
            "audit_ref": "audit-002",
            "issued_at": "2026-11-04T06:01:01Z",
        }
        validator = jsonschema.Draft202012Validator(
            self.reconciliation_schema,
            format_checker=jsonschema.FormatChecker(),
        )
        self.assertEqual(list(validator.iter_errors(sample)), [])
        invalid = dict(sample, reconciliation_status="UNRESOLVED")
        self.assertTrue(list(validator.iter_errors(invalid)))
        missing_operation = dict(sample)
        missing_operation.pop("external_operation_ref")
        self.assertTrue(list(validator.iter_errors(missing_operation)))

    def test_p0c_candidate_event_catalog_has_15_unregistered_events(self):
        events = self.event_catalog["events"]
        self.assertEqual(len(events), 15)
        self.assertEqual(len({row["event_type"] for row in events}), 15)
        self.assertEqual(self.event_catalog["status"], "PROPOSED_NOT_REGISTERED")
        self.assertEqual(self.event_catalog["approval"]["owner_signatures"], [])
        for event in events:
            self.assertEqual(event["event_approval_status"], "PENDING_CR")
            self.assertEqual(event["execution_status"], "NOT_RUN")
            self.assertIsNone(event["schema_version"])
            self.assertIsNone(event["payload_schema_ref"])
            self.assertEqual(event["consumer_candidates"], [])
            self.assertEqual(event["consumer_inventory_status"], "NOT_SCANNED")
            self.assertTrue(event["source_transactional_outbox_required"])
            self.assertFalse(event["handler_external_network_allowed"])
            self.assertFalse(event["real_user_required"])
            payload_names = {field["name"].lower() for field in event["payload_fields"]}
            forbidden_fragments = {"patient_name", "phone", "full_report", "diagnosis_text", "prompt", "access_token", "password", "secret"}
            self.assertFalse(any(any(fragment in name for fragment in forbidden_fragments) for name in payload_names))

    def test_synthetic_activation_contract_never_emits_production_active(self):
        contract = json.loads(
            (
                REPO_ROOT
                / "04_方案编写工作区/20261103_研究成果转化与全架构升级/P0详细设计与验收/"
                "p0d_synthetic_activation_adapter.contract.candidate.json"
            ).read_text(encoding="utf-8")
        )
        self.assertEqual(contract["status"], "PROPOSED_NOT_APPROVED")
        self.assertEqual(contract["environment_scope"], "SYNTHETIC_DEV_SANDBOX_ONLY")
        self.assertIs(contract["production_usable"], False)
        self.assertIs(contract["real_user_required"], False)
        self.assertEqual(contract["output_states"], ["ACTIVE_SYNTHETIC_ONLY", "HOLD", "BLOCKED"])
        self.assertIn("ACTIVE", contract["forbidden_output_states"])
        self.assertIs(contract["persistence"]["production_m11_plan_states_write"], False)
        self.assertIs(contract["persistence"]["production_m11_activation_receipts_write"], False)
        self.assertIs(contract["production_guard"]["unchanged"], True)
        self.assertIs(contract["production_guard"]["synthetic_release_must_be_rejected"], True)
        self.assertEqual(contract["approval"]["owner_signatures"], [])
        self.assertEqual(contract["runtime"]["vu01_positive_case"], "NOT_RUN")

    def test_four_role_isolation_contract_denies_sut_oracle_judge_and_writer_access(self):
        contract = json.loads(
            (
                REPO_ROOT
                / "04_方案编写工作区/20261103_研究成果转化与全架构升级/P0详细设计与验收/"
                "p0d_four_role_isolation.contract.candidate.json"
            ).read_text(encoding="utf-8")
        )
        roles = {row["role"] for row in contract["roles"]}
        self.assertTrue({
            "GROUND_TRUTH_TWIN", "VIRTUAL_PATIENT_ACTOR",
            "REPORT_DEVICE_SIMULATOR", "INDEPENDENT_ASSERTION_JUDGE",
            "SYSTEM_UNDER_TEST",
        } <= roles)
        denied = {
            (edge["from"], edge["to"])
            for edge in contract["network_edges"]
            if edge["allowed"] is False
        }
        self.assertIn(("SYSTEM_UNDER_TEST", "ORACLE_PRIVATE"), denied)
        self.assertIn(("SYSTEM_UNDER_TEST", "INDEPENDENT_ASSERTION_JUDGE"), denied)
        self.assertIn(("SYSTEM_UNDER_TEST", "RESULT_WRITER"), denied)
        self.assertIn(("VIRTUAL_PATIENT_ACTOR", "ORACLE_PRIVATE"), denied)
        self.assertEqual(contract["default_network_policy"], "DENY_ALL_UNLESS_EXPLICITLY_ALLOWLISTED")
        self.assertFalse(contract["internet_egress"])
        self.assertFalse(contract["production_network_routes"])
        self.assertIn(
            ("SYSTEM_UNDER_TEST", "MOCK_TOOL_GATEWAY"),
            {(edge["from"], edge["to"]) for edge in contract["network_edges"] if edge["allowed"]},
        )
        self.assertTrue(contract["isolation_controls"])
        self.assertFalse(contract["real_user_required"])
        self.assertEqual(contract["approval"]["owner_signatures"], [])
        self.assertEqual(contract["runtime"]["containers"], "NOT_DEPLOYED")

    def test_judge_rls_and_result_store_contract_is_readonly_append_only(self):
        contract = json.loads(
            (
                REPO_ROOT
                / "04_方案编写工作区/20261103_研究成果转化与全架构升级/P0详细设计与验收/"
                "p0d_judge_rls_result_store.contract.candidate.json"
            ).read_text(encoding="utf-8")
        )
        roles = {row["name"]: row for row in contract["roles"]}
        self.assertFalse(roles["fm_eval_judge_ro"]["login"])
        self.assertFalse(roles["fm_eval_judge_ro"]["bypassrls"])
        self.assertFalse(roles["fm_eval_result_writer"]["login"])
        self.assertIn("fm_eval_result_writer_run_<run_id>", roles)
        self.assertIn("fm_eval_oracle_reader_run_<run_id>", roles)
        self.assertTrue(contract["rls"]["force_rls"])
        self.assertTrue(contract["rls"]["run_scope_source"].startswith("immutable mapping keyed by session_user"))
        # The explanatory warning may mention current_user; reject it only as the configured principal expression.
        self.assertNotEqual(contract["rls"].get("run_scope_principal"), "current_user")
        self.assertEqual(contract["rls"].get("run_scope_principal", "session_user"), "session_user")
        self.assertFalse(contract["rls"]["user_supplied_tenant_or_subject_params_are_security_boundary"])
        self.assertFalse(contract["rls"]["arbitrary_custom_guc_is_security_boundary"])
        self.assertEqual(contract["rls"]["missing_scope"], "DENY")
        self.assertEqual(contract["result_store"]["writer_privilege"], "INSERT_ONLY")
        self.assertTrue(contract["result_store"]["append_only"])
        self.assertIn("UPDATE", contract["result_store"]["forbid"])
        self.assertIn("DELETE", contract["result_store"]["forbid"])
        self.assertTrue(contract["result_store"]["external_immutable_copy_required"])
        self.assertEqual(contract["approval"]["owner_signatures"], [])
        self.assertEqual(contract["runtime"]["pg16"], "NOT_RUN")

if __name__ == "__main__":
    unittest.main()
