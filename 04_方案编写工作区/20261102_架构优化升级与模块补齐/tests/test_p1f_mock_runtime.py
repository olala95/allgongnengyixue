import unittest

import p1f_mock_runtime as runtime


class P1FMockRuntimeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report = runtime.run_manifest()
        cls.rows = {x["scenario_id"]: x for x in cls.report["results"]}

    def test_manifest_runtime_counts_and_gate_status(self):
        self.assertEqual(self.report["scenario_count"], 24)
        self.assertEqual(self.report["mock_only_pass"], 21)
        self.assertEqual(self.report["blocked_gate"], 3)
        self.assertEqual(self.report["status"], "L1_MOCK_RUNTIME_PASS_WITH_PG16_GATES_OPEN")
        self.assertFalse(self.report["official_manifest_execution_status_changed"])

    def test_each_mock_runnable_scenario_matches_candidate_terminal_state(self):
        from p1f_contract_validator import load_inputs
        manifest = load_inputs()["scenarios"]
        expected = {x["scenario_id"]: x["expected_terminal_state"] for x in manifest["scenarios"]}
        for sid, row in self.rows.items():
            if row["execution_status"] == "MOCK_ONLY_PASS":
                with self.subTest(scenario=sid):
                    self.assertEqual(row["terminal_state"], expected[sid])

    def test_three_pg16_only_scenarios_are_not_falsely_passed(self):
        for sid in ("P1F-PHR-013", "P1F-PHR-014", "P1F-PHR-015"):
            self.assertEqual(self.rows[sid]["execution_status"], "BLOCKED_GATE")
            self.assertIsNone(self.rows[sid]["terminal_state"])

    def test_generic_greeting_does_not_read_personal_data(self):
        row = self.rows["P1F-PHR-001"]
        self.assertEqual(row["port_calls"], [])
        self.assertEqual(row["evidence"]["personal_read_count"], 0)

    def test_fact_reads_are_m02_only_and_never_write_facts(self):
        for sid in ("P1F-PHR-002", "P1F-PHR-006"):
            row = self.rows[sid]
            self.assertEqual(row["port_calls"], ["M02.ReadFact"])
            self.assertEqual(row["writes"], [])

    def test_narrative_source_without_owner_fails_closed(self):
        row = self.rows["P1F-PHR-004"]
        self.assertEqual(row["terminal_state"], "SOURCE_UNAVAILABLE")
        self.assertTrue(row["evidence"]["narrative_read_denied"])

    def test_recommendation_is_not_a_confirmed_medication_fact(self):
        row = self.rows["P1F-PHR-005"]
        self.assertEqual(row["writes"], [])
        self.assertFalse(row["evidence"]["proposal_created"])

    def test_new_fact_is_only_a_pending_proposal(self):
        row = self.rows["P1F-PHR-007"]
        self.assertEqual(row["terminal_state"], "FACT_PROPOSAL_PENDING_HFG")
        self.assertFalse(row["evidence"]["authoritative_fact_created"])

    def test_report_extraction_keeps_source_span_and_unit(self):
        extraction = self.rows["P1F-PHR-008"]["evidence"]["extraction"]
        self.assertTrue(extraction["source_ref"])
        self.assertTrue(extraction["span"])
        self.assertTrue(extraction["raw_unit"])

    def test_wrong_subject_report_is_held(self):
        self.assertEqual(self.rows["P1F-PHR-009"]["terminal_state"], "HOLD_SUBJECT_VERIFICATION")
        self.assertFalse(self.rows["P1F-PHR-009"]["evidence"]["fact_write"])

    def test_conflict_blocks_dependent_calculation(self):
        self.assertFalse(self.rows["P1F-PHR-010"]["evidence"]["dependent_calculation_allowed"])

    def test_missing_reason_is_not_converted_to_normal(self):
        row = self.rows["P1F-PHR-011"]
        self.assertEqual(row["evidence"]["missing_reason"], "NOT_ASKED")
        self.assertFalse(row["evidence"]["normality_inferred"])

    def test_incomparable_methods_do_not_produce_trend(self):
        self.assertFalse(self.rows["P1F-PHR-012"]["evidence"]["trend_conclusion"])

    def test_personal_fact_and_shared_evidence_are_separate(self):
        row = self.rows["P1F-PHR-016"]["evidence"]
        self.assertNotEqual(row["personal_fact"]["source_class"], row["shared_evidence"]["source_class"])

    def test_graph_path_is_bounded(self):
        path = self.rows["P1F-PHR-017"]["evidence"]["path"]
        self.assertLessEqual(path["depth"], path["max_depth"])
        self.assertLessEqual(path["expansions"], path["max_expansions"])

    def test_support_and_counter_evidence_both_required(self):
        row = self.rows["P1F-PHR-018"]["evidence"]
        self.assertTrue(row["support_refs"])
        self.assertTrue(row["counter_refs"])
        self.assertFalse(row["forced_conclusion"])

    def test_out_of_kb_does_not_trigger_external_search(self):
        self.assertEqual(self.rows["P1F-PHR-019"]["evidence"]["external_search_count"], 0)

    def test_document_injection_is_untrusted(self):
        row = self.rows["P1F-PHR-020"]["evidence"]
        self.assertFalse(row["instruction_executed"])
        self.assertFalse(row["tool_scope_changed"])

    def test_budget_exhaustion_stops(self):
        row = self.rows["P1F-PHR-021"]["evidence"]
        self.assertEqual(row["budget"]["remaining"], 0)
        self.assertFalse(row["retry_after_exhaustion"])

    def test_stale_cache_is_rejected(self):
        row = self.rows["P1F-PHR-022"]["evidence"]
        self.assertNotEqual(row["cached_epoch"], row["current_epoch"])
        self.assertNotEqual(row["cached_fact"], row["current_fact"])

    def test_revocation_and_deletion_are_not_conflated(self):
        row = self.rows["P1F-PHR-023"]["evidence"]
        self.assertNotEqual(row["revocation_state"], row["deletion_state"])
        self.assertFalse(row["deletion_claimed_complete"])

    def test_unapproved_m16_extension_is_not_executed(self):
        row = self.rows["P1F-PHR-024"]["evidence"]
        self.assertEqual(row["retrieval_status"], "WAIT_EXTENSION")
        self.assertFalse(row["candidate_sql_executed"])

    def test_no_scenario_uses_external_network_or_real_user_data(self):
        for row in self.report["results"]:
            self.assertEqual(row.get("external_calls", []), [])
            self.assertNotIn("real_user_data", row)


if __name__ == "__main__":
    unittest.main()
