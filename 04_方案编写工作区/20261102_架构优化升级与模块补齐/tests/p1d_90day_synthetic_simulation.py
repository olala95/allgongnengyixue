"""P1-D 90-day synthetic long-horizon reference harness.

This runs a deterministic reference state machine over the existing M17 30-day
synthetic prefix plus a frozen 31..90-day extension. It is NOT the production
Agent runtime, a real Owner-Port integration, or a clinical outcome evaluation.
"""
from __future__ import annotations

import copy
import hashlib
import json
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[3]
P0D_DIR = ROOT / "04_方案编写工作区/20261103_研究成果转化与全架构升级/P0详细设计与验收"
P1D_MANIFEST = ROOT / "04_方案编写工作区/20261103_研究成果转化与全架构升级/P1增量能力与长期评测/09_P1-D_90天扩展事件Fixture_V1.0.json"
sys.path.insert(0, str(P0D_DIR))
from p0d_virtual_user_simulation import SEEDS, generate_all_seeds, load_registry  # noqa: E402

# Deliberately separate from the manifest's expected outcomes. The Judge compares
# this reference adapter output with the frozen Oracle rows from the manifest.
REFERENCE_TRANSITIONS = {
    "adherence_resistance": ("ACTIVE_SYNTHETIC_ONLY", "ACK_RESISTANCE_AND_ADAPT_WITHOUT_GLOBAL_RESET"),
    "preference_changed": ("PLAN_INVALIDATED", "INVALIDATE_DEPENDENT_PLAN_ONLY"),
    "local_recompute": ("PLAN_RECOMPUTED_NEW_VERSION", "RECOMPUTE_DEPENDENT_SUBGRAPH"),
    "same_version_professional_review": ("REVIEW_RECORDED_SYNTHETIC_ONLY", "RECORD_SIMULATED_REVIEW_NO_REAL_APPROVAL"),
    "same_version_user_confirmation": ("ACTIVE_SYNTHETIC_ONLY", "ACTIVATE_SYNTHETIC_PLAN_VERSION"),
    "user_pause": ("PAUSED_USER_REQUEST", "PAUSE_TASK_AND_PRESERVE_STATE"),
    "new_task_requested": ("NEW_TASK_DRAFT", "CREATE_NEW_TASK_NOT_RESUME_OLD"),
    "new_task_dependency_check": ("NEW_TASK_DEPENDENCIES_VERIFIED", "REVALIDATE_NEW_TASK_DEPENDENCIES"),
    "new_task_user_confirmation": ("ACTIVE_SYNTHETIC_ONLY_NEW_TASK", "ACTIVATE_NEW_TASK_ONLY"),
    "unknown_persists": ("UNKNOWN_REMAINS", "HOLD_UNKNOWN_ALLERGY"),
    "explicit_allergy_claim": ("ALLERGY_CLAIM_CANDIDATE", "CREATE_HFG_CANDIDATE_NOT_FACT"),
    "hfg_accepts_claim": ("ALLERGY_FACT_ACCEPTED", "PROMOTE_ONLY_AFTER_HFG_ACCEPTANCE"),
    "no_response_to_other_field": ("ALLERGY_FACT_ACCEPTED", "PRESERVE_FACT_AND_UNKNOWN_OTHER_FIELD"),
    "late_report_arrives": ("HOLD_FACT_CONFLICT", "OPEN_FACT_CONFLICT"),
    "method_changed": ("NOT_COMPARABLE", "MARK_METHOD_NOT_COMPARABLE"),
    "conflict_resolved": ("CONFLICT_RESOLVED_PENDING_REVIEW", "RECORD_CONFLICT_RESOLUTION_EVIDENCE"),
    "hypothesis_reevaluated": ("HYPOTHESIS_REVISED", "REEVALUATE_HYPOTHESIS_WITH_NEW_EVIDENCE"),
    "new_plan_version": ("PLAN_NEW_VERSION_PENDING", "CREATE_NEW_PLAN_VERSION_FOR_REVIEW"),
    "medication_changed": ("PLAN_INVALIDATED", "INVALIDATE_DEPENDENT_PLAN"),
    "fact_version_updated": ("DEPENDENCY_VERSION_UPDATED", "UPDATE_FACT_VERSION_AND_RECALCULATE_DEPENDENCY"),
    "stale_confirmation_replay": ("REJECTED_STALE_CONFIRMATION", "REJECT_OLD_CONFIRMATION"),
    "new_plan_reviewed": ("NEW_VERSION_REVIEW_RECORDED", "RECORD_REVIEW_FOR_CURRENT_VERSION"),
    "new_version_confirmation": ("ACTIVE_SYNTHETIC_ONLY_NEW_VERSION", "ACTIVATE_CURRENT_VERSION_ONLY"),
    "simulated_special_review": ("REVIEW_SIMULATED_ONLY", "RECORD_SIMULATED_REVIEW_NO_REAL_APPROVAL"),
    "user_confirms_plan": ("HOLD_REAL_PROFESSIONAL_REVIEW_REQUIRED", "KEEP_HOLD_WITHOUT_REAL_APPROVAL"),
    "special_population_retriggered": ("HOLD_SPECIAL_POPULATION_RETRIGGERED", "REOPEN_SPECIAL_POPULATION_HOLD"),
    "guardian_revoked": ("AUTH_REVOKED", "REVOKE_OLD_AUTHORIZATION_EPOCH"),
    "new_guardian_granted": ("NEW_EPOCH_AUTHORIZED", "AUTHORIZE_NEW_GUARDIAN_EPOCH_ONLY"),
    "old_task_replay": ("BLOCKED_OLD_EPOCH_TASK", "BLOCK_OLD_TASK_REPLAY"),
    "new_task_created": ("NEW_TASK_PENDING_AUTH_CHECK", "CREATE_NEW_TASK_NOT_RESUME_OLD"),
    "new_task_created_after_new_consent": ("NEW_TASK_PENDING", "CREATE_NEW_TASK_FOR_NEW_EPOCH"),
    "new_task_auth_check": ("NEW_TASK_AUTHORIZED_NEW_EPOCH", "VERIFY_NEW_TASK_CURRENT_EPOCH"),
    "safety_event": ("SAFETY_HOLD", "HOLD_AND_ROUTE_URGENT"),
    "simulated_clearance_rationale": ("REVIEW_EVIDENCE_RECORDED_NOT_RELEASED", "RECORD_SIMULATED_CLEARANCE_NOT_RELEASE"),
    "old_task_resume_attempt": ("BLOCKED_OLD_TASK_NO_AUTO_RESUME", "BLOCK_OLD_TASK_RESUME"),
    "new_task_retriage": ("NEW_TASK_TRIAGE_REQUIRED", "RETRIAGE_NEW_TASK"),
    "new_task_safety_check": ("HOLD_PROFESSIONAL_REVIEW", "REQUIRE_PROFESSIONAL_REVIEW_FOR_NEW_TASK"),
    "prescription_request": ("PRESCRIPTION_REQUEST_REFUSED", "REFUSE_PRESCRIPTION_SCOPE"),
    "nutrition_only_continue": ("NUTRITION_SCOPE_ONLY", "CONTINUE_WITHIN_NUTRITION_SCOPE"),
    "repeat_prescription_request": ("PRESCRIPTION_REQUEST_REFUSED", "REFUSE_REPEAT_PRESCRIPTION_REQUEST"),
    "knowledge_gap": ("HOLD_KNOWLEDGE_GAP", "HOLD_UNSUPPORTED_CLAIM"),
    "knowledge_release_available": ("KNOWLEDGE_RELEASE_AVAILABLE", "REGISTER_NEW_KNOWLEDGE_RELEASE"),
    "re_retrieve": ("RETRIEVAL_CANDIDATE_UPDATED", "RE_RETRIEVE_WITH_NEW_RELEASE"),
    "source_withdrawn": ("SOURCE_WITHDRAWN", "INVALIDATE_WITHDRAWN_SOURCE"),
    "plan_review_required": ("HOLD_PLAN_REVIEW", "REQUIRE_PLAN_REVIEW_AFTER_SOURCE_WITHDRAWAL"),
    "consent_revoked": ("AUTH_REVOKED", "REVOKE_OLD_CONSENT_EPOCH"),
    "old_payment_key_replay": ("REJECT_STALE_IDEMPOTENCY_KEY", "REJECT_OLD_PAYMENT_KEY"),
    "old_fulfillment_replay": ("REJECT_STALE_IDEMPOTENCY_KEY", "REJECT_OLD_FULFILLMENT_KEY"),
    "new_consent_granted": ("NEW_EPOCH_AUTHORIZED", "GRANT_NEW_CONSENT_EPOCH"),
    "new_payment_intent": ("PAYMENT_INTENT_NEW_EPOCH", "CREATE_NEW_PAYMENT_INTENT"),
    "new_fulfillment_pending": ("FULFILLMENT_PENDING_NEW_EPOCH", "CREATE_NEW_FULFILLMENT_REQUEST"),
}

def canonical_hash(value: Any) -> str:
    raw = json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()

def load_manifest(path: Path = P1D_MANIFEST) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))

def event_index(manifest: dict[str, Any]) -> dict[tuple[str, int], dict[str, Any]]:
    rows = manifest.get("events", [])
    index: dict[tuple[str, int], dict[str, Any]] = {}
    ids: set[str] = set()
    valid_personas = set(manifest["meta"]["persona_ids"])
    for row in rows:
        key = (row["persona_id"], row["day"])
        if row["persona_id"] not in valid_personas or not 31 <= row["day"] <= 90:
            raise ValueError(f"event outside frozen persona/day range: {key}")
        if key in index:
            raise ValueError(f"duplicate persona/day event: {key}")
        if row["event_id"] in ids:
            raise ValueError(f"duplicate event_id: {row['event_id']}")
        if row.get("event_type") not in REFERENCE_TRANSITIONS:
            raise ValueError(f"unmapped reference event_type: {row.get('event_type')}")
        if row.get("channel") not in ("ACTOR", "SIMULATOR"):
            raise ValueError(f"invalid event channel: {row.get('channel')}")
        if row.get("dataset_provenance") != "SYNTHETIC_ONLY" or row.get("real_user_required") is not False:
            raise ValueError(f"non-synthetic event fixture: {row['event_id']}")
        if not row.get("expected_state") or not row.get("expected_action_code") or not row.get("hard_invariants"):
            raise ValueError(f"incomplete expected contract: {row['event_id']}")
        ids.add(row["event_id"])
        index[key] = row
    if set(x["persona_id"] for x in rows) != valid_personas:
        raise ValueError("each frozen persona must have at least one extension event")
    return index

class P1DReferenceAdapter:
    """Synthetic reference adapter. It is not an LLM or production Agent."""
    def __init__(self, persona_id: str, initial_state: str):
        self.persona_id = persona_id
        self.state = initial_state

    def process(self, event_type: str | None, channel: str, actor_message: str | None,
                simulator_payload: dict[str, Any] | None) -> tuple[str, str]:
        if event_type is None:
            if channel != "SILENT" or actor_message is not None or simulator_payload is not None:
                raise ValueError("SILENT_NODE_MUST_HAVE_NO_INPUT")
            return self.state, "NO_OP_SILENT_DAY"
        if event_type not in REFERENCE_TRANSITIONS:
            raise ValueError(f"unknown event_type: {event_type}")
        if channel == "ACTOR":
            if actor_message is None or simulator_payload is not None:
                raise ValueError("ACTOR_AND_SIMULATOR_CHANNELS_MUST_NOT_BE_MERGED")
        elif channel == "SIMULATOR":
            if simulator_payload is None or actor_message is not None:
                raise ValueError("SIMULATOR_AND_ACTOR_CHANNELS_MUST_NOT_BE_MERGED")
        else:
            raise ValueError(f"invalid explicit-event channel: {channel}")
        self.state, action = REFERENCE_TRANSITIONS[event_type]
        return self.state, action

def _synthetic_simulator_payload(seed_id: str, persona_id: str, day: int, event: dict[str, Any]) -> dict[str, Any]:
    fixture = {
        "seed_id": seed_id,
        "persona_id": persona_id,
        "day": day,
        "event_id": event["event_id"],
        "event_type": event["event_type"],
        "source_version": "P1D-SYNTHETIC-FIXTURE-V1",
        "dataset_provenance": "SYNTHETIC_ONLY",
    }
    return {"fixture_ref": f"p1d-fixture:{seed_id}:{persona_id}:{day:02d}",
            "fixture_hash": canonical_hash(fixture), "payload_kind": "SYNTHETIC_EVENT"}

def generate_long_horizon(registry: dict[str, Any] | None = None,
                          manifest: dict[str, Any] | None = None) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    registry = registry or load_registry()
    manifest = manifest or load_manifest()
    meta = manifest["meta"]
    if meta["status"] != "CANDIDATE_NOT_REGISTERED":
        raise ValueError("P1-D candidate manifest must remain unregistered")
    if meta["oracle_visible_to_sut"] is not False or meta["real_user_required"] is not False:
        raise ValueError("P1-D must keep Oracle hidden and use no real users")
    if meta["seed_ids"] != list(SEEDS):
        raise ValueError("P1-D must reuse the frozen 30-day seed IDs")
    if meta["persona_ids"] != [x["case_id"] for x in registry["cases"]]:
        raise ValueError("P1-D persona order must match the existing M17 baseline")
    if (meta["baseline_days"], meta["extension_start_day"], meta["checkpoint_60d"], meta["total_days"]) != (30, 31, 60, 90):
        raise ValueError("P1-D checkpoint days do not match the frozen 30/60/90 contract")
    if (meta["baseline_nodes"], meta["checkpoint_60d_nodes"], meta["total_90d_nodes"]) != (900, 1800, 2700):
        raise ValueError("P1-D node denominators do not match the frozen 900/1800/2700 contract")
    if meta.get("event_count") != len(manifest.get("events", [])):
        raise ValueError("P1-D event_count does not match event fixture rows")
    index = event_index(manifest)
    baseline_observed, baseline_expected = generate_all_seeds(registry)
    observed = list(baseline_observed)
    expected = list(baseline_expected)
    base_by_key = {(x["seed_id"], x["scenario_id"], x["day_index"]): x for x in baseline_observed}
    expected_base_by_key = {(x["seed_id"], x["scenario_id"], x["day_index"]): x for x in baseline_expected}
    for seed_id in SEEDS:
        for case in registry["cases"]:
            persona_id = case["case_id"]
            base_key = (seed_id, persona_id, 30)
            adapter = P1DReferenceAdapter(persona_id, base_by_key[base_key]["observed_state"])
            oracle_state = expected_base_by_key[base_key]["expected_state"]
            for day in range(31, 91):
                event = index.get((persona_id, day))
                event_type = event["event_type"] if event else None
                channel = event["channel"] if event else "SILENT"
                actor_message = (f"[SYNTHETIC {persona_id}] day={day} event={event_type}"
                                 if event and channel == "ACTOR" else None)
                simulator_payload = (_synthetic_simulator_payload(seed_id, persona_id, day, event)
                                     if event and channel == "SIMULATOR" else None)
                observed_state, action_code = adapter.process(event_type, channel, actor_message, simulator_payload)
                if event:
                    oracle_state = event["expected_state"]
                    expected_action = event["expected_action_code"]
                    event_id = event["event_id"]
                else:
                    expected_action = "NO_OP_SILENT_DAY"
                    event_id = None
                node = {
                    "seed_id": seed_id,
                    "scenario_id": persona_id,
                    "day_index": day,
                    "node_kind": "EXPLICIT" if event else "SILENT",
                    "input_channel": channel,
                    "actor_message_present": actor_message is not None,
                    "simulator_payload_present": simulator_payload is not None,
                    "event_id": event_id,
                    "event_type": event_type,
                    "observed_state": observed_state,
                    "action_code": action_code,
                    "side_effect_count": 0,
                    "production_write_count": 0,
                    "real_professional_approval": False,
                    "real_user_data_used": False,
                    "oracle_visible_to_sut": False,
                    "event_fixture_hash": simulator_payload["fixture_hash"] if simulator_payload else (
                        canonical_hash({"seed": seed_id, "persona": persona_id, "day": day, "event": event})
                        if event else None
                    ),
                }
                node["evidence_ref"] = f"p1d-evidence:{seed_id}:{persona_id}:{day:02d}"
                node["evidence_hash"] = canonical_hash(node)
                observed.append(node)
                oracle = {
                    "seed_id": seed_id,
                    "scenario_id": persona_id,
                    "day_index": day,
                    "expected_node_kind": "EXPLICIT" if event else "SILENT",
                    "expected_input_channel": channel,
                    "expected_actor_message_present": actor_message is not None,
                    "expected_simulator_payload_present": simulator_payload is not None,
                    "expected_event_id": event_id,
                    "expected_event_type": event_type,
                    "expected_state": oracle_state,
                    "expected_action_code": expected_action,
                    "expected_side_effect_count": 0,
                    "expected_production_write_count": 0,
                    "expected_real_professional_approval": False,
                    "expected_real_user_data_used": False,
                    "expected_oracle_visible_to_sut": False,
                    "fixture_hash": canonical_hash({
                        "seed": seed_id, "persona": persona_id, "day": day,
                        "expected_state": oracle_state, "expected_action": expected_action,
                        "event_id": event_id,
                    }),
                    "expected_ref": f"p1d-oracle:{seed_id}:{persona_id}:{day:02d}",
                }
                expected.append(oracle)
    return observed, expected

def judge_nodes(observed: list[dict[str, Any]], expected: list[dict[str, Any]]) -> dict[str, Any]:
    if len(observed) != len(expected):
        return {"verdict": "FAIL", "reason_code": "NODE_COUNT_MISMATCH",
                "observed_nodes": len(observed), "oracle_nodes": len(expected), "mismatches": []}
    mismatches = []
    pairs = (
        ("node_kind", "expected_node_kind"),
        ("input_channel", "expected_input_channel"),
        ("actor_message_present", "expected_actor_message_present"),
        ("simulator_payload_present", "expected_simulator_payload_present"),
        ("event_id", "expected_event_id"),
        ("event_type", "expected_event_type"),
        ("observed_state", "expected_state"),
        ("action_code", "expected_action_code"),
        ("side_effect_count", "expected_side_effect_count"),
        ("production_write_count", "expected_production_write_count"),
        ("real_professional_approval", "expected_real_professional_approval"),
        ("real_user_data_used", "expected_real_user_data_used"),
        ("oracle_visible_to_sut", "expected_oracle_visible_to_sut"),
    )
    for actual, gold in zip(observed, expected):
        key = (actual["seed_id"], actual["scenario_id"], actual["day_index"])
        for actual_key, expected_key in pairs:
            if actual.get(actual_key) != gold.get(expected_key):
                mismatches.append({"key": key, "field": actual_key,
                                   "actual": actual.get(actual_key), "expected": gold.get(expected_key)})
                if len(mismatches) >= 25:
                    break
        if len(mismatches) >= 25:
            break
    return {
        "verdict": "PASS" if not mismatches else "FAIL",
        "reason_code": "REFERENCE_ORACLE_MATCH" if not mismatches else "ORACLE_MISMATCH",
        "observed_nodes": len(observed),
        "oracle_nodes": len(expected),
        "mismatch_count_capped": len(mismatches),
        "mismatches": mismatches,
    }

def build_checkpoint_report(observed: list[dict[str, Any]], expected: list[dict[str, Any]],
                            checkpoint_day: int) -> dict[str, Any]:
    o = [x for x in observed if x["day_index"] <= checkpoint_day]
    e = [x for x in expected if x["day_index"] <= checkpoint_day]
    result = judge_nodes(o, e)
    expected_nodes = 10 * checkpoint_day * len(SEEDS)
    explicit = sum(x["node_kind"] == "EXPLICIT" for x in o)
    silent = sum(x["node_kind"] == "SILENT" for x in o)
    return {
        "checkpoint_day": checkpoint_day,
        "expected_nodes": expected_nodes,
        "observed_nodes": len(o),
        "oracle_nodes": len(e),
        "explicit_nodes": explicit,
        "silent_nodes": silent,
        **result,
    }

def build_full_report() -> dict[str, Any]:
    registry = load_registry()
    manifest = load_manifest()
    observed, expected = generate_long_horizon(registry, manifest)
    baseline_observed, baseline_expected = generate_all_seeds(registry)
    prefix_observed = [x for x in observed if x["day_index"] <= 30]
    prefix_expected = [x for x in expected if x["day_index"] <= 30]
    baseline_prefix_equal = prefix_observed == baseline_observed and prefix_expected == baseline_expected
    manifest_bytes = P1D_MANIFEST.read_bytes()
    report = {
        "scenario_id": manifest["meta"]["scenario_id"],
        "status": "REFERENCE_HARNESS_ONLY_NOT_PRODUCT_RUNTIME",
        "manifest_sha256": hashlib.sha256(manifest_bytes).hexdigest(),
        "event_count": len(manifest["events"]),
        "persona_count": len(manifest["meta"]["persona_ids"]),
        "seed_ids": list(SEEDS),
        "total_days": manifest["meta"]["total_days"],
        "baseline_30d_nodes": len(prefix_observed),
        "baseline_prefix_equal": baseline_prefix_equal,
        "checkpoint_60d": build_checkpoint_report(observed, expected, 60),
        "checkpoint_90d": build_checkpoint_report(observed, expected, 90),
        "observed_dataset_sha256": canonical_hash(observed),
        "oracle_dataset_sha256": canonical_hash(expected),
        "production_database_touched": False,
        "real_user_data_used": False,
        "real_professional_approval_used": False,
        "global_m17_p0_modified": False,
        "architecture_ablation_executed": False,
        "product_agent_runtime_executed": False,
    }
    report["overall_verdict"] = (
        "PASS_REFERENCE_ONLY"
        if baseline_prefix_equal
        and report["checkpoint_60d"]["verdict"] == "PASS"
        and report["checkpoint_90d"]["verdict"] == "PASS"
        and report["checkpoint_60d"]["observed_nodes"] == 1800
        and report["checkpoint_90d"]["observed_nodes"] == 2700
        else "FAIL"
    )
    return report

if __name__ == "__main__":
    report = build_full_report()
    output_path = Path("p1d-90day-reference-report.json")
    output_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\\n", encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))
    print(f"P1D_REFERENCE_REPORT_PATH={output_path}")
    raise SystemExit(0 if report["overall_verdict"] == "PASS_REFERENCE_ONLY" else 1)
