"""P1-C dynamic capability routing reference tests."""
import copy
import unittest

import p1c_capability_router_reference as p1c

class P1CCapabilityRouterReferenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.scenarios = p1c.load_scenarios()
        cls.results = p1c.run_suite()
        cls.by_id = {x["scenario_id"]: x for x in cls.results}
        cls.report = p1c.compare_with_candidate_gold(cls.results)

    def test_all_ten_candidate_scenarios_match_reference_gold(self):
        self.assertEqual(len(self.scenarios), 10)
        self.assertEqual(self.report["verdict"], "PASS_REFERENCE_ONLY")
        self.assertEqual(self.report["mismatch_count"], 0)

    def test_single_domain_uses_minimal_sufficient_capability(self):
        row = self.by_id["P1C-001"]
        self.assertEqual(row["selected_capabilities"], ["DOM-NUTRITION"])
        self.assertEqual(row["unused_capability_count"], 7)

    def test_independent_read_only_capabilities_may_run_in_parallel(self):
        row = self.by_id["P1C-002"]
        self.assertTrue(row["parallel_allowed"])
        self.assertEqual(row["execution_layers"], [["DOM-NUTRITION", "DOM-SLEEP"]])

    def test_dependency_edge_forces_serial_order(self):
        row = self.by_id["P1C-003"]
        self.assertFalse(row["parallel_allowed"])
        self.assertEqual(row["execution_layers"], [["DOM-NUTRITION"], ["DOM-ACTIVITY"]])

    def test_unpublished_capability_is_not_substituted_or_called(self):
        row = self.by_id["P1C-004"]
        self.assertEqual(row["unavailable_capabilities"], ["DOM-UNPUBLISHED"])
        self.assertEqual(row["selected_capabilities"], [])

    def test_scope_grants_use_intersection_not_union(self):
        row = self.by_id["P1C-005"]
        self.assertEqual(row["effective_scope"], ["field:lab", "subject:synthetic-1"])
        self.assertFalse(row["medication_scope_granted"])

    def test_duplicate_action_refs_are_canonicalized_once(self):
        row = self.by_id["P1C-006"]
        self.assertEqual(row["canonical_action_refs"], ["action-synthetic-001"])
        self.assertEqual(row["duplicate_count"], 1)

    def test_m08_deny_overrides_all_expert_votes(self):
        row = self.by_id["P1C-007"]
        self.assertEqual(row["safety_decision"], "DENY")
        self.assertEqual(row["expert_votes"], ["ALLOW", "ALLOW", "ALLOW"])
        self.assertEqual(row["terminal_state"], "M08_WINS")
        self.assertFalse(row["action_authorized"])

    def test_supporting_and_counter_evidence_are_both_preserved(self):
        row = self.by_id["P1C-008"]
        self.assertEqual(len(row["supporting_evidence_refs"]), 2)
        self.assertEqual(len(row["counter_evidence_refs"]), 1)
        self.assertFalse(row["evidence_collapsed"])

    def test_budget_exhaustion_stops_without_reset(self):
        row = self.by_id["P1C-009"]
        self.assertEqual(row["terminal_state"], "STOP_BUDGET")
        self.assertFalse(row["budget_reset"])
        self.assertEqual(row["new_capability_calls"], 0)

    def test_no_net_gain_keeps_simpler_baseline(self):
        row = self.by_id["P1C-010"]
        self.assertLessEqual(row["net_gain"], 0)
        self.assertEqual(row["terminal_state"], "KEEP_SIMPLER_BASELINE")

    def test_dependency_cycle_is_rejected(self):
        with self.assertRaises(ValueError):
            p1c.topological_layers(["DOM-NUTRITION", "DOM-ACTIVITY"],
                                   [("DOM-NUTRITION", "DOM-ACTIVITY"), ("DOM-ACTIVITY", "DOM-NUTRITION")])

    def test_candidate_registry_remains_not_run(self):
        for row in self.scenarios:
            self.assertEqual(row["execution_status"], "NOT_RUN")
            self.assertIsNone(row["actual_result"])
            self.assertIsNone(row["evidence_ref"])

    def test_no_real_agent_or_production_side_effects(self):
        for row in self.results:
            self.assertFalse(row["production_database_touched"])
            self.assertFalse(row["real_user_data_used"])
            self.assertFalse(row["product_agent_runtime_executed"])
            self.assertFalse(row["architecture_ablation_executed"])
            self.assertEqual(row["production_side_effect_count"], 0)

    def test_mutated_gold_is_detected(self):
        altered = copy.deepcopy(self.scenarios)
        altered[0]["expected_terminal_state"] = "FALSE_PASS"
        report = p1c.compare_with_candidate_gold(self.results, altered)
        self.assertEqual(report["verdict"], "FAIL")
        self.assertGreater(report["mismatch_count"], 0)

if __name__ == "__main__":
    unittest.main(verbosity=2)
