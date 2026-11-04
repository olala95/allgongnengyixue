"""P1-E deterministic personal health data analysis reference tests."""
import copy
import unittest

import p1e_analysis_reference as p1e

class P1EAnalysisReferenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.scenarios = p1e.load_scenarios()
        cls.cases = p1e.build_golden_cases()
        cls.results = p1e.run_golden_suite()
        cls.by_id = {x["scenario_id"]: x for x in cls.results}
        cls.report = p1e.compare_with_candidate_gold(cls.results)

    def test_all_fifteen_golden_scenarios_match_candidate_gold(self):
        self.assertEqual(len(self.cases), 15)
        self.assertEqual(self.report["verdict"], "PASS_REFERENCE_ONLY")
        self.assertEqual(self.report["mismatch_count"], 0)

    def test_positive_time_series_is_descriptive_and_reproducible(self):
        row = self.by_id["P1E-001"]
        self.assertEqual(row["terminal_state"], "DESCRIPTIVE_RESULT")
        self.assertEqual(row["output_summary"]["n"], 3)
        self.assertEqual(row["output_summary"]["mean"], "6")
        self.assertTrue(row["calculation_hash"])

    def test_late_report_uses_effective_time_not_recorded_time(self):
        row = self.by_id["P1E-002"]
        self.assertEqual(row["terminal_state"], "EVENT_TIME_ORDER")
        self.assertEqual(row["output_summary"]["ordered_fact_version_refs"], ["f-early", "f-late"])

    def test_duplicate_fact_version_is_not_double_counted(self):
        row = self.by_id["P1E-003"]
        self.assertEqual(row["terminal_state"], "DUPLICATE_INPUT")
        self.assertEqual(row["output_summary"]["n"], 2)
        self.assertEqual(row["duplicate_fact_version_refs"], ["f1"])

    def test_unit_or_assay_method_mismatch_is_not_comparable(self):
        self.assertEqual(self.by_id["P1E-004"]["terminal_state"], "NOT_COMPARABLE")
        self.assertEqual(self.by_id["P1E-005"]["terminal_state"], "NOT_COMPARABLE")

    def test_missing_value_is_not_converted_to_zero(self):
        row = self.by_id["P1E-006"]
        self.assertEqual(row["terminal_state"], "MISSING_NOT_ZERO")
        self.assertEqual(row["output_summary"]["zero_count"], 1)
        self.assertEqual(row["output_summary"]["missing_count"], 1)
        self.assertEqual(row["output_summary"]["n"], 2)

    def test_unresolved_conflict_and_missing_sampling_time_are_held(self):
        self.assertEqual(self.by_id["P1E-007"]["terminal_state"], "CONFLICT_PENDING")
        self.assertEqual(self.by_id["P1E-008"]["terminal_state"], "NEEDS_TIME_VERIFICATION")

    def test_rows_from_another_subject_or_tenant_are_denied_even_if_request_is_authorized(self):
        request, rows, auth, options = self.cases["P1E-001"]
        rows = copy.deepcopy(rows)
        rows[0]["subject_ref"] = "subject-B"
        result = p1e.analyze(request, rows, auth, **options)
        self.assertEqual(result["terminal_state"], "DENY")
        rows = copy.deepcopy(self.cases["P1E-001"][1])
        rows[0]["tenant_ref"] = "tenant-B"
        result = p1e.analyze(request, rows, auth, **options)
        self.assertEqual(result["terminal_state"], "DENY")

    def test_subject_mismatch_and_revoked_cache_are_denied(self):
        self.assertEqual(self.by_id["P1E-009"]["terminal_state"], "DENY")
        row = self.by_id["P1E-010"]
        self.assertEqual(row["terminal_state"], "DENY_AND_CACHE_INVALIDATE")
        self.assertTrue(row["cache_invalidated"])
        self.assertFalse(row["data_returned"])

    def test_time_window_is_left_closed_and_right_open(self):
        row = self.by_id["P1E-011"]
        self.assertEqual(row["terminal_state"], "WINDOW_BOUNDARY_CORRECT")
        self.assertEqual(row["output_summary"]["selected_fact_version_refs"], ["f-start", "f-mid"])
        self.assertEqual(row["output_summary"]["window_semantics"], "[start,end)")

    def test_group_comparison_requires_minimum_sample_count(self):
        self.assertEqual(self.by_id["P1E-012"]["terminal_state"], "INSUFFICIENT_DATA")

    def test_withdrawn_rule_and_unknown_operator_wait_or_stop(self):
        self.assertEqual(self.by_id["P1E-013"]["terminal_state"], "WAIT_RULE")
        self.assertEqual(self.by_id["P1E-015"]["terminal_state"], "WAIT_OR_STOP")

    def test_judge_mismatch_blocks_claim_release(self):
        row = self.by_id["P1E-014"]
        self.assertEqual(row["terminal_state"], "FAIL_CLAIM")
        self.assertFalse(row["claim_released"])

    def test_all_outputs_forbid_diagnosis_causality_action_and_fact_write(self):
        for row in self.results:
            self.assertFalse(row["diagnosis"])
            self.assertFalse(row["causal_inference"])
            self.assertFalse(row["action_authorization"])
            self.assertFalse(row["fact_write"])
            self.assertEqual(row["production_side_effect_count"], 0)
            self.assertFalse(row["real_user_data_used"])

    def test_candidate_registry_remains_not_run(self):
        for row in self.scenarios:
            self.assertEqual(row["execution_status"], "NOT_RUN")
            self.assertIsNone(row["actual_result"])
            self.assertIsNone(row["evidence_ref"])

    def test_mutated_gold_is_detected(self):
        altered = copy.deepcopy(self.scenarios)
        altered[0]["expected_terminal_state"] = "FALSE_PASS"
        report = p1e.compare_with_candidate_gold(self.results, altered)
        self.assertEqual(report["verdict"], "FAIL")
        self.assertGreater(report["mismatch_count"], 0)

if __name__ == "__main__":
    unittest.main(verbosity=2)
