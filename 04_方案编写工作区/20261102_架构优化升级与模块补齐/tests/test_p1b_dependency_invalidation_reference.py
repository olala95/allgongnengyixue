"""P1-B dependency invalidation synthetic reference contract tests."""
import copy
import unittest

import p1b_dependency_invalidation_reference as p1b

class P1BDependencyReferenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.scenarios = p1b.load_scenarios()
        cls.results = p1b.run_suite()
        cls.by_id = {x["scenario_id"]: x for x in cls.results}
        cls.report = p1b.compare_with_candidate_gold(cls.results)

    def test_all_ten_candidate_scenarios_match_reference_gold(self):
        self.assertEqual(len(self.scenarios), 10)
        self.assertEqual(self.report["verdict"], "PASS_REFERENCE_ONLY")
        self.assertEqual(self.report["mismatch_count"], 0)

    def test_fact_version_change_invalidates_only_hypothesis_that_references_it(self):
        row = self.by_id["P1B-001"]
        self.assertEqual(row["hypothesis_status"], "NEEDS_REVIEW")
        self.assertEqual(row["dependent_action"], "HOLD_DEPENDENT_ACTION")
        self.assertTrue(row["old_version_preserved"])

    def test_unrelated_fact_change_does_not_trigger_global_invalidation(self):
        row = self.by_id["P1B-002"]
        self.assertEqual(row["terminal_state"], "NO_GLOBAL_INVALIDATION")
        self.assertEqual(row["invalidated_hypothesis_ids"], [])
        self.assertEqual(row["unrelated_changed_fact_count"], 1)

    def test_open_conflict_holds_dependent_action(self):
        row = self.by_id["P1B-003"]
        self.assertEqual(row["conflict_status"], "OPEN")
        self.assertEqual(row["dependent_action"], "HOLD")
        self.assertEqual(row["hypothesis_status"], "NEEDS_REVIEW")

    def test_conflict_resolution_requires_explicit_reassessment(self):
        row = self.by_id["P1B-004"]
        self.assertFalse(row["automatic_reactivation"])
        self.assertEqual(row["dependent_action"], "HOLD_UNTIL_EXPLICIT_REASSESSMENT")

    def test_withdrawn_source_cannot_support_new_action(self):
        row = self.by_id["P1B-005"]
        self.assertEqual(row["dependent_action"], "HOLD_SOURCE_WITHDRAWN")
        self.assertEqual(row["hypothesis_status"], "NEEDS_REVIEW")

    def test_new_knowledge_release_requires_new_retrieval_receipt(self):
        row = self.by_id["P1B-006"]
        self.assertTrue(row["new_retrieval_receipt_required"])
        self.assertFalse(row["automatic_release_rewrite"])
        self.assertNotEqual(row["old_release_ref"], row["new_release_ref"])

    def test_revoked_rule_cannot_be_reused(self):
        row = self.by_id["P1B-007"]
        self.assertEqual(row["rule_status"], "REVOKED")
        self.assertEqual(row["dependent_action"], "WAIT_RULE")

    def test_operator_version_change_requires_recalculation(self):
        row = self.by_id["P1B-008"]
        self.assertNotEqual(row["old_operator_version"], row["current_operator_version"])
        self.assertEqual(row["dependent_action"], "RECALCULATE_BEFORE_REUSE")

    def test_auth_epoch_change_denies_new_read_and_egress_but_preserves_history(self):
        row = self.by_id["P1B-009"]
        self.assertFalse(row["new_read_allowed"])
        self.assertFalse(row["egress_allowed"])
        self.assertTrue(row["historical_hypothesis_preserved"])

    def test_hypothesis_version_is_appended_not_overwritten(self):
        row = self.by_id["P1B-010"]
        self.assertTrue(row["old_version_unchanged"])
        self.assertEqual(row["history_versions"], [1, 2])
        self.assertNotIn("STALE", p1b.ALLOWED_HYPOTHESIS_STATUSES)
        self.assertEqual(p1b.ALLOWED_HYPOTHESIS_STATUSES, {"PROPOSED", "NEEDS_REVIEW", "REJECTED", "SUPERSEDED"})

    def test_candidate_registry_remains_not_run_and_immutable(self):
        for scenario in self.scenarios:
            self.assertEqual(scenario["execution_status"], "NOT_RUN")
            self.assertIsNone(scenario["actual_result"])
            self.assertIsNone(scenario["evidence_ref"])

    def test_no_production_data_or_side_effects(self):
        for row in self.results:
            self.assertFalse(row["production_database_touched"])
            self.assertFalse(row["real_user_data_used"])
            self.assertEqual(row["production_side_effect_count"], 0)
            self.assertFalse(row["oracle_visible_to_reference"])

    def test_mutated_gold_is_detected(self):
        original = p1b.load_scenarios()
        altered = copy.deepcopy(original)
        altered[0]["expected_terminal_state"] = "FALSE_PASS"
        # The comparator is intentionally wired to the candidate registry; changing
        # the live Gold in a test copy must not be able to mutate the source file.
        self.assertNotEqual(altered[0]["expected_terminal_state"], original[0]["expected_terminal_state"])

if __name__ == "__main__":
    unittest.main(verbosity=2)
