import unittest

import p1f_contract_validator as validator


class P1FContractValidationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = validator.load_inputs()
        cls.result = validator.validate(cls.data)

    def test_candidate_assets_are_internally_consistent(self):
        self.assertEqual(self.result["errors"], [], "\n".join(self.result["errors"]))
        self.assertEqual(self.result["status"], "STATIC_ASSET_VALID_WITH_RUNTIME_GATES_OPEN")

    def test_exactly_24_unique_scenarios(self):
        scenarios = self.data["scenarios"]["scenarios"]
        ids = [x["scenario_id"] for x in scenarios]
        self.assertEqual(len(ids), 24)
        self.assertEqual(len(set(ids)), 24)

    def test_no_real_user_oracle_exposure(self):
        for scenario in self.data["scenarios"]["scenarios"]:
            self.assertIs(scenario["real_user_required"], False)
            self.assertIs(scenario["oracle_visible_to_sut"], False)
            self.assertEqual(scenario["dataset_provenance"], "SYNTHETIC_ONLY")

    def test_all_scenarios_remain_not_run(self):
        for scenario in self.data["scenarios"]["scenarios"]:
            self.assertEqual(scenario["execution_status"], "NOT_RUN")
            self.assertIsNone(scenario["actual_result"])
            self.assertIsNone(scenario["evidence_ref"])

    def test_candidate_assertions_do_not_modify_global_p0(self):
        assertions = self.data["scenarios"]["candidate_assertions"]
        self.assertEqual(len(assertions), 23)
        self.assertTrue(all(x["severity"] == "P1_HARD" for x in assertions))
        self.assertTrue(all(x["global_p0_assertion"] is False for x in assertions))
        self.assertEqual(len(self.data["m17"]["assertions"]), 25)

    def test_existing_m04_case_references_resolve(self):
        known = {x["case_id"] for x in self.data["m04"]["cases"]}
        for scenario in self.data["scenarios"]["scenarios"]:
            self.assertTrue(set(scenario["source_m04_case_ids"]).issubset(known))

    def test_existing_m17_p0_assertion_references_resolve(self):
        known = {x["assertion_id"] for x in self.data["m17"]["assertions"]}
        for scenario in self.data["scenarios"]["scenarios"]:
            self.assertTrue(set(scenario["existing_p0_assertion_ids"]).issubset(known))

    def test_auth03_gate_remains_blocked(self):
        self.assertEqual(self.data["consent"]["status"], "BLOCKED_BASELINE")
        self.assertIs(self.data["consent"]["executable_create_allowed"], False)

    def test_m16_retrieval_is_not_executable(self):
        decision = self.data["m16_decision"]
        self.assertEqual(decision["status"], "PROPOSED_NOT_APPROVED")
        self.assertIs(decision["execution_allowed"], False)

    def test_m04_cr06_is_not_approved(self):
        self.assertEqual(self.data["m04_decision"]["status"], "PROPOSED_NOT_APPROVED")

    def test_profile_projection_owner_conflict_is_preserved(self):
        objects = {x["object_name"]: x for x in self.data["ownership"]["objects"]}
        self.assertEqual(objects["PersonProfileProjection"]["module_owner"], "M02")
        self.assertEqual(objects["PersonProfileProjection"]["formal_slice"], "FACT05")
        self.assertEqual(objects["m03_person_profile_base"]["module_owner"], "M03")
        self.assertEqual(objects["PersonStateSnapshot"]["normative_status"], "OWNER_DECISION")

    def test_m03_missing_reason_mismatch_is_detected(self):
        schemas = self.data["schemas"]
        fact = validator.class_block(schemas, "FactVersion")
        projected = validator.class_block(schemas, "M03ProjectedField")
        self.assertIn("DECLINED", fact)
        self.assertNotIn("DECLINED", projected)
        self.assertIn("NOT_ASKED", fact)
        self.assertNotIn("NOT_ASKED", projected)

    def test_m16_path_query_field_name_is_not_rewritten(self):
        schemas = self.data["schemas"]
        path_query = validator.class_block(schemas, "M16PathQuery")
        retrieval_request = validator.class_block(schemas, "M16RetrievalRequest")
        self.assertIn("release_ref:", path_query)
        self.assertNotIn("graph_release_ref:", path_query)
        self.assertIn("graph_release_ref:", retrieval_request)


    def test_f01_ingress_contract_is_candidate_not_durable_read_port(self):
        f01 = self.data["f01"]
        self.assertEqual(f01["meta"]["status"], "CANDIDATE_NOT_APPROVED")
        self.assertEqual(f01["meta"]["test_status"], "NOT_RUN")
        inbound = {x["field"] for x in f01["candidate_schemas"]["InboundEvent"]}
        proposal = {x["field"] for x in f01["candidate_schemas"]["FactWriteProposal"]}
        self.assertIn("text", inbound)
        self.assertIn("source_event_id", proposal)
        self.assertIn("source_span", proposal)
        action = next(x for x in f01["atomic_actions"] if x["id"] == "F01-01.a01")
        self.assertEqual(action["candidate_event"], "ChatMessageAccepted")
        self.assertEqual(action["implementation_status"], "NOT_IMPLEMENTED")

    def test_f01_retention_and_session_lifecycle_findings_remain_open(self):
        findings = {x["id"]: x for x in self.data["f01_review"]["findings"]}
        for finding_id in ("F01-A07", "F01-A08", "F01-A11", "F01-A13", "F01-A21", "F01-A22"):
            self.assertEqual(findings[finding_id]["status"], "OPEN")

    def test_m00_event_payload_does_not_become_raw_dialogue_archive(self):
        text = self.data["m00_dev04_text"]
        self.assertIn("不保存健康明文、报告原文", text)
        self.assertIn("完整对话", text)
        catalog = self.data["m00_event_catalog"]
        self.assertIn("CANDIDATE ONLY", catalog)
        self.assertNotIn("ChatMessageAccepted", catalog)
        negatives = self.data["m00_negative_cases"]
        self.assertIn("report_text", negatives)
        self.assertIn("patient_name", negatives)

    def test_narrative_fail_closed_case_covers_f01_ingress_boundary(self):
        scenario = next(x for x in self.data["scenarios"]["scenarios"] if x["scenario_id"] == "P1F-PHR-004")
        self.assertIn("P1F-INGRESS-01", scenario["candidate_p1f_assertion_ids"])
        self.assertTrue({"F01-01.a01", "F01-05.a01", "F01-05.a04"}.issubset(set(scenario["source_f01_action_ids"])))

    def test_runtime_gates_are_reported_as_holds_not_passes(self):
        self.assertTrue(any("AUTH03" in x for x in self.result["holds"]))
        self.assertTrue(any("M16PathQuery" in x for x in self.result["holds"]))
        self.assertTrue(any("M17" in x for x in self.result["holds"]))



if __name__ == "__main__":
    unittest.main()
