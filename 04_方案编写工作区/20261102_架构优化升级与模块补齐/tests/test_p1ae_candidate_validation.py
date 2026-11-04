import copy
import unittest
import p1ae_candidate_validator as validator

class P1AECandidateValidationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.scenarios = validator.read_json(validator.SCENARIOS)
        cls.actions = validator.read_json(validator.ACTIONS)
        cls.result = validator.validate(cls.scenarios, cls.actions)

    def test_candidate_assets_are_structurally_valid(self):
        self.assertEqual(self.result["errors"], [], "\n".join(self.result["errors"]))
        self.assertEqual(self.result["status"], "STATIC_ASSETS_VALID_OWNER_AND_RUNTIME_GATES_OPEN")

    def test_exactly_48_unique_synthetic_scenarios(self):
        self.assertEqual(self.result["scenario_count"], 48)
        ids = []
        for family in ("p1a", "p1b", "p1c", "p1e"):
            ids.extend(x["scenario_id"] for x in self.scenarios[family]["scenarios"])
        ids.append(self.scenarios["p1d"]["scenario"]["scenario_id"])
        self.assertEqual(len(ids), len(set(ids)))

    def test_all_scenarios_remain_not_run_and_oracle_hidden(self):
        for family in ("p1a", "p1b", "p1c", "p1e"):
            for row in self.scenarios[family]["scenarios"]:
                self.assertFalse(row["real_user_required"])
                self.assertFalse(row["oracle_visible_to_sut"])
                self.assertEqual(row["dataset_provenance"], "SYNTHETIC_ONLY")
                self.assertEqual(row["execution_status"], "NOT_RUN")
                self.assertIsNone(row["actual_result"])
                self.assertIsNone(row["evidence_ref"])
        row = self.scenarios["p1d"]["scenario"]
        self.assertEqual(row["execution_status"], "NOT_RUN")

    def test_p1d_90_day_node_math(self):
        p = self.scenarios["p1d"]
        self.assertEqual(p["persona_count"] * p["days"] * p["seed_count"], 2700)
        self.assertEqual(p["checkpoint_60d_node_count"], 10 * 60 * 3)
        self.assertEqual(p["baseline_30d_node_count"], 10 * 30 * 3)

    def test_f01_action_source_is_preserved(self):
        self.assertEqual(len(self.actions["f01_atomic_actions"]), 47)
        self.assertEqual(self.result["action_count"], 47)
        self.assertTrue(all(x["execution_status"] == "NOT_RUN" for x in self.actions["f01_atomic_actions"]))
        self.assertTrue(all(x["implementation_status_source"] == "NOT_IMPLEMENTED" for x in self.actions["f01_atomic_actions"]))

    def test_all_47_f01_actions_have_candidate_scenario_coverage(self):
        p1a_ids = {x["scenario_id"] for x in self.scenarios["p1a"]["scenarios"]}
        self.assertEqual(len(self.actions["f01_atomic_actions"]), 47)
        self.assertTrue(all(x["scenario_refs"] for x in self.actions["f01_atomic_actions"]))
        self.assertTrue(all(set(x["scenario_refs"]) <= p1a_ids for x in self.actions["f01_atomic_actions"]))
        self.assertEqual(len(self.actions["scenario_coverage"]), 12)

    def test_p1a_007_is_explicitly_cross_module_not_fabricated_as_f01(self):
        row = next(x for x in self.actions["scenario_coverage"] if x["scenario_id"] == "P1A-007")
        self.assertEqual(row["source_action_ids"], [])
        self.assertEqual(row["coverage_scope"], "CROSS_MODULE_M07_EXECUTION_CONTRACT")
        self.assertEqual(set(row["related_action_execution_contract_codes"]), {"NUTRIENT_ARITHMETIC", "MEAL_SOLVER"})
        self.assertTrue(row["owner_review_required"])

    def test_action_execution_contract_mapping_remains_unapproved(self):
        self.assertEqual(self.actions["meta"]["action_execution_contract_mapping_status"], "OWNER_REVIEW_REQUIRED_UNMAPPED")
        self.assertTrue(all(not x["action_execution_contract_code_refs"] for x in self.actions["f01_atomic_actions"]))

    def test_missing_or_unknown_action_scenario_reference_is_rejected(self):
        data = copy.deepcopy(self.actions)
        data["f01_atomic_actions"][0]["scenario_refs"] = ["P1A-999"]
        result = validator.validate(self.scenarios, data)
        self.assertTrue(any("unknown P1-A scenario" in x for x in result["errors"]))
        data = copy.deepcopy(self.actions)
        data["f01_atomic_actions"][0]["scenario_refs"] = []
        result = validator.validate(self.scenarios, data)
        self.assertTrue(any("missing P1-A scenario coverage" in x for x in result["errors"]))

    def test_mutated_real_user_flag_is_rejected(self):
        data = copy.deepcopy(self.scenarios)
        data["p1a"]["scenarios"][0]["real_user_required"] = True
        result = validator.validate(data, self.actions)
        self.assertTrue(any("real_user_required" in x for x in result["errors"]))

    def test_mutated_m17_p0_guard_is_rejected(self):
        data = copy.deepcopy(self.scenarios)
        data["execution_summary"]["global_m17_p0_assertions_modified"] = 1
        result = validator.validate(data, self.actions)
        self.assertTrue(any("global M17 P0" in x for x in result["errors"]))

    def test_unapproved_action_implementation_is_rejected(self):
        data = copy.deepcopy(self.actions)
        data["f01_atomic_actions"][0]["implementation_status_source"] = "IMPLEMENTED"
        result = validator.validate(self.scenarios, data)
        self.assertTrue(any("implementation status" in x for x in result["errors"]))

if __name__ == "__main__":
    unittest.main(verbosity=2)
