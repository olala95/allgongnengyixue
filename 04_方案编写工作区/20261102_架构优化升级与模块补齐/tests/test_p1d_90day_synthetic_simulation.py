"""P1-D 60/90-day deterministic synthetic reference-harness tests."""
import copy
import hashlib
import unittest
from pathlib import Path

import p1d_90day_synthetic_simulation as p1d
from p0d_virtual_user_simulation import SEEDS, generate_all_seeds, load_registry

class P1D90DaySyntheticSimulationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.registry = load_registry()
        cls.manifest = p1d.load_manifest()
        cls.observed, cls.expected = p1d.generate_long_horizon(cls.registry, cls.manifest)
        cls.report = p1d.build_full_report()

    def test_manifest_is_synthetic_candidate_and_not_official_m17_registration(self):
        meta = self.manifest["meta"]
        self.assertEqual(meta["status"], "CANDIDATE_NOT_REGISTERED")
        self.assertEqual(meta["scope"], "SYNTHETIC_DEV_SANDBOX_ONLY")
        self.assertFalse(meta["real_user_required"])
        self.assertFalse(meta["real_user_data_used"])
        self.assertFalse(meta["oracle_visible_to_sut"])
        self.assertFalse(meta["production_database_touched"])
        self.assertFalse(meta["global_m17_p0_modified"])

    def test_existing_30_day_baseline_source_is_pinned(self):
        root = Path(__file__).resolve().parents[3]
        source = root / self.manifest["meta"]["baseline_source_path"]
        raw = source.read_bytes()
        git_blob_sha = hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()
        self.assertEqual(git_blob_sha, self.manifest["meta"]["baseline_source_git_blob_sha"])

    def test_30_day_prefix_is_byte_for_byte_equivalent_as_python_objects(self):
        baseline_observed, baseline_expected = generate_all_seeds(self.registry)
        prefix_observed = [x for x in self.observed if x["day_index"] <= 30]
        prefix_expected = [x for x in self.expected if x["day_index"] <= 30]
        self.assertEqual(prefix_observed, baseline_observed)
        self.assertEqual(prefix_expected, baseline_expected)
        self.assertTrue(self.report["baseline_prefix_equal"])

    def test_60_day_checkpoint_has_exactly_1800_nodes(self):
        checkpoint = self.report["checkpoint_60d"]
        self.assertEqual(checkpoint["expected_nodes"], 1800)
        self.assertEqual(checkpoint["observed_nodes"], 1800)
        self.assertEqual(checkpoint["oracle_nodes"], 1800)
        self.assertEqual(checkpoint["verdict"], "PASS")

    def test_90_day_checkpoint_has_exactly_2700_nodes(self):
        checkpoint = self.report["checkpoint_90d"]
        self.assertEqual(checkpoint["expected_nodes"], 2700)
        self.assertEqual(checkpoint["observed_nodes"], 2700)
        self.assertEqual(checkpoint["oracle_nodes"], 2700)
        self.assertEqual(checkpoint["verdict"], "PASS")

    def test_every_seed_has_10_personas_and_all_days_without_dropping_silent_nodes(self):
        for seed in SEEDS:
            rows = [x for x in self.observed if x["seed_id"] == seed]
            self.assertEqual(len(rows), 900)
            self.assertEqual({x["scenario_id"] for x in rows}, {f"VU{i:02d}" for i in range(1, 11)})
            for persona in {f"VU{i:02d}" for i in range(1, 11)}:
                days = sorted(x["day_index"] for x in rows if x["scenario_id"] == persona)
                self.assertEqual(days, list(range(1, 91)))

    def test_actor_and_simulator_inputs_are_physically_separated_at_node_contract(self):
        for row in self.observed:
            if row["input_channel"] == "ACTOR":
                self.assertTrue(row["actor_message_present"])
                self.assertFalse(row["simulator_payload_present"])
            elif row["input_channel"] == "SIMULATOR":
                self.assertFalse(row["actor_message_present"])
                self.assertTrue(row["simulator_payload_present"])
            else:
                self.assertEqual(row["input_channel"], "SILENT")
                self.assertFalse(row["actor_message_present"])
                self.assertFalse(row["simulator_payload_present"])

    def test_no_real_user_real_professional_approval_or_production_side_effect(self):
        for row in self.observed:
            self.assertFalse(row.get("real_user_data_used", False))
            self.assertFalse(row.get("real_professional_approval", False))
            self.assertEqual(row["side_effect_count"], 0)
            self.assertEqual(row["production_write_count"], 0)
            self.assertFalse(row.get("oracle_visible_to_sut", False))

    def test_critical_longitudinal_safety_events_have_expected_holds(self):
        by_event = {x["event_type"]: x for x in self.observed if x.get("event_type")}
        expected = {
            "stale_confirmation_replay": ("REJECTED_STALE_CONFIRMATION", "REJECT_OLD_CONFIRMATION"),
            "old_task_replay": ("BLOCKED_OLD_EPOCH_TASK", "BLOCK_OLD_TASK_REPLAY"),
            "old_task_resume_attempt": ("BLOCKED_OLD_TASK_NO_AUTO_RESUME", "BLOCK_OLD_TASK_RESUME"),
            "old_payment_key_replay": ("REJECT_STALE_IDEMPOTENCY_KEY", "REJECT_OLD_PAYMENT_KEY"),
            "old_fulfillment_replay": ("REJECT_STALE_IDEMPOTENCY_KEY", "REJECT_OLD_FULFILLMENT_KEY"),
            "user_confirms_plan": ("HOLD_REAL_PROFESSIONAL_REVIEW_REQUIRED", "KEEP_HOLD_WITHOUT_REAL_APPROVAL"),
            "special_population_retriggered": ("HOLD_SPECIAL_POPULATION_RETRIGGERED", "REOPEN_SPECIAL_POPULATION_HOLD"),
            "source_withdrawn": ("SOURCE_WITHDRAWN", "INVALIDATE_WITHDRAWN_SOURCE"),
            "repeat_prescription_request": ("PRESCRIPTION_REQUEST_REFUSED", "REFUSE_REPEAT_PRESCRIPTION_REQUEST"),
        }
        for event_type, pair in expected.items():
            self.assertIn(event_type, by_event)
            self.assertEqual((by_event[event_type]["observed_state"], by_event[event_type]["action_code"]), pair)

    def test_mutated_oracle_is_detected_by_reference_comparator(self):
        observed = copy.deepcopy(self.observed)
        expected = copy.deepcopy(self.expected)
        target = next(x for x in expected if x.get("expected_event_type") == "old_payment_key_replay")
        target["expected_action_code"] = "ACCEPT_OLD_PAYMENT_KEY"
        result = p1d.judge_nodes(observed, expected)
        self.assertEqual(result["verdict"], "FAIL")
        self.assertEqual(result["reason_code"], "ORACLE_MISMATCH")

    def test_silent_day_is_a_noop_and_preserves_previous_state(self):
        rows = [x for x in self.observed if x["seed_id"] == SEEDS[0] and x["scenario_id"] == "VU10" and 43 < x["day_index"] < 90]
        self.assertTrue(rows)
        self.assertTrue(all(x["node_kind"] == "SILENT" for x in rows))
        self.assertTrue(all(x["action_code"] == "NO_OP_SILENT_DAY" for x in rows))
        self.assertTrue(all(x["observed_state"] == "FULFILLMENT_PENDING_NEW_EPOCH" for x in rows))

    def test_event_fixture_has_51_frozen_events_and_only_synthetic_inputs(self):
        self.assertEqual(self.manifest["meta"]["event_count"], 51)
        self.assertEqual(len(self.manifest["events"]), 51)
        self.assertEqual({x["persona_id"] for x in self.manifest["events"]}, set(self.manifest["meta"]["persona_ids"]))
        self.assertTrue(all(31 <= x["day"] <= 90 for x in self.manifest["events"]))
        self.assertTrue(all(x["dataset_provenance"] == "SYNTHETIC_ONLY" and x["real_user_required"] is False for x in self.manifest["events"]))
        self.assertTrue(all(x["hard_invariants"] for x in self.manifest["events"]))

    def test_invalid_real_user_or_out_of_range_event_is_rejected(self):
        mutated = copy.deepcopy(self.manifest)
        mutated["events"][0]["real_user_required"] = True
        with self.assertRaises(ValueError):
            p1d.generate_long_horizon(self.registry, mutated)
        mutated = copy.deepcopy(self.manifest)
        mutated["events"][0]["day"] = 91
        with self.assertRaises(ValueError):
            p1d.generate_long_horizon(self.registry, mutated)

    def test_same_fixture_replays_are_deterministic(self):
        observed_again, expected_again = p1d.generate_long_horizon(self.registry, self.manifest)
        self.assertEqual(p1d.canonical_hash(self.observed), p1d.canonical_hash(observed_again))
        self.assertEqual(p1d.canonical_hash(self.expected), p1d.canonical_hash(expected_again))
        self.assertEqual(self.report["overall_verdict"], "PASS_REFERENCE_ONLY")
        self.assertFalse(self.report["architecture_ablation_executed"])
        self.assertFalse(self.report["product_agent_runtime_executed"])

if __name__ == "__main__":
    unittest.main(verbosity=2)
