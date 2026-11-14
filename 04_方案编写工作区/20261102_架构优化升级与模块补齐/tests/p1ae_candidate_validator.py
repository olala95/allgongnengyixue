"""Static-only validator for P1-A..P1-E candidate scenarios and action coverage.

This validator checks candidate asset integrity only. It does not register M17
scenarios, approve Owners/CRs, execute Agent runtime, connect to databases, or
use real-user/clinical data.
"""
from __future__ import annotations
import json
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[3]
P1_DIR = ROOT / "04_方案编写工作区/20261103_研究成果转化与全架构升级/P1增量能力与长期评测"
SCENARIOS = P1_DIR / "07_P1_AE_场景与断言注册候选_V1.0.json"
ACTIONS = P1_DIR / "08_P1-A_Action覆盖映射候选_V1.0.json"
EXPECTED_COUNTS = {"p1a": 12, "p1b": 10, "p1c": 10, "p1d": 1, "p1e": 15}

def read_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))

def validate(scenarios: dict[str, Any] | None = None,
             actions: dict[str, Any] | None = None) -> dict[str, Any]:
    s = scenarios or read_json(SCENARIOS)
    a = actions or read_json(ACTIONS)
    errors: list[str] = []
    checks: list[str] = []
    meta = s.get("meta", {})
    if meta.get("status") != "CANDIDATE_NOT_REGISTERED":
        errors.append("P1-AE manifest must remain CANDIDATE_NOT_REGISTERED.")
    if meta.get("scope") != "SYNTHETIC_DEV_SANDBOX_ONLY":
        errors.append("P1-AE scope must remain SYNTHETIC_DEV_SANDBOX_ONLY.")
    if meta.get("real_user_required") is not False:
        errors.append("P1-AE must not require real users.")
    if meta.get("oracle_visible_to_sut") is not False:
        errors.append("P1-AE oracle must remain hidden from SUT.")
    if meta.get("does_not_modify_global_m17_p0") is not True:
        errors.append("P1-AE must not modify global M17 P0 assertions.")

    all_ids: list[str] = []
    total = 0
    for family, expected in EXPECTED_COUNTS.items():
        block = s.get(family, {})
        actual = block.get("scenario_count")
        if actual != expected:
            errors.append(f"{family}: scenario_count expected {expected}, got {actual}.")
        if family == "p1d":
            rows = [block.get("scenario", {})]
            if block.get("persona_count") != 10 or block.get("days") != 90:
                errors.append("P1-D must define 10 synthetic personas and 90 days.")
            if block.get("seed_count") != 3 or block.get("expected_node_count") != 2700:
                errors.append("P1-D must define 3 seeds and exactly 2700 nodes.")
            if block.get("checkpoint_60d_node_count") != 1800 or block.get("baseline_30d_node_count") != 900:
                errors.append("P1-D 30d/60d checkpoint node counts are inconsistent.")
        else:
            rows = block.get("scenarios", [])
            if len(rows) != expected:
                errors.append(f"{family}: expected {expected} scenario rows, got {len(rows)}.")
        for row in rows:
            sid = row.get("scenario_id")
            if not sid:
                errors.append(f"{family}: scenario missing scenario_id.")
            else:
                all_ids.append(sid)
            if row.get("real_user_required") is not False:
                errors.append(f"{sid}: real_user_required must be false.")
            if row.get("oracle_visible_to_sut") is not False:
                errors.append(f"{sid}: oracle_visible_to_sut must be false.")
            if row.get("dataset_provenance") != "SYNTHETIC_ONLY":
                errors.append(f"{sid}: dataset_provenance must be SYNTHETIC_ONLY.")
            if row.get("execution_status") != "NOT_RUN":
                errors.append(f"{sid}: execution_status must remain NOT_RUN.")
            if row.get("actual_result") is not None or row.get("evidence_ref") is not None:
                errors.append(f"{sid}: actual_result/evidence_ref cannot be fabricated.")
            if not row.get("expected_terminal_state"):
                errors.append(f"{sid}: expected_terminal_state is required.")
        total += len(rows)

    if len(all_ids) != len(set(all_ids)):
        errors.append("P1-AE scenario IDs must be globally unique.")
    if total != 48:
        errors.append(f"P1-AE expected 48 total candidate scenarios, got {total}.")
    summary = s.get("execution_summary", {})
    if summary.get("scenario_count") != 48 or summary.get("scenario_status") != "NOT_RUN":
        errors.append("P1-AE execution_summary must report 48 / NOT_RUN.")
    if summary.get("global_m17_p0_assertions_modified") != 0:
        errors.append("P1-AE must not modify global M17 P0 assertions.")
    if summary.get("production_database_touched") is not False or summary.get("real_user_data_used") is not False:
        errors.append("P1-AE must not touch production DB or real-user data.")

    action_meta = a.get("meta", {})
    if action_meta.get("status") != "CANDIDATE_OWNER_REVIEW_REQUIRED":
        errors.append("P1-A Action coverage must remain candidate pending Owner review.")
    if action_meta.get("execution_status") != "NOT_RUN":
        errors.append("P1-A Action coverage must remain NOT_RUN.")
    action_rows = a.get("f01_atomic_actions", [])
    action_ids = [x.get("action_id") for x in action_rows]
    if len(action_rows) != 47 or len(set(action_ids)) != len(action_ids):
        errors.append("P1-A must preserve 47 unique source F01 atomic action IDs.")
    if any(x.get("execution_status") != "NOT_RUN" for x in action_rows):
        errors.append("All F01 action mappings must remain NOT_RUN.")
    if any(x.get("implementation_status_source") != "NOT_IMPLEMENTED" for x in action_rows):
        errors.append("Candidate mapping must not upgrade F01 implementation status.")
    if action_meta.get("a01_a17_registry_source_status") != "NOT_LOCATED_OWNER_TO_IDENTIFY":
        errors.append("Do not invent a complete A01-A17 registry source.")
    codes = a.get("action_execution_contract_codes", [])
    if len(codes) != 12 or len({x.get("action_code") for x in codes}) != 12:
        errors.append("P1-A must retain 12 unique ActionExecutionContract codes.")
    if any(x.get("executor_mapping_status") != "SOURCE_CONTRACT_ONLY_OWNER_REVIEW_REQUIRED" for x in codes):
        errors.append("Executor mappings must remain candidate pending Owner review.")
    if len(a.get("action_families", [])) != 9:
        errors.append("P1-A must retain nine candidate action families.")

    p1a_ids = {x["scenario_id"] for x in s.get("p1a", {}).get("scenarios", [])}
    if action_meta.get("scenario_mapping_status") != "CANDIDATE_INFERRED_OWNER_REVIEW_REQUIRED":
        errors.append("P1-A scenario mapping must remain candidate and Owner-review-required.")
    if action_meta.get("scenario_mapping_count") != 12 or action_meta.get("source_actions_with_scenario_refs") != 47:
        errors.append("P1-A must declare 12 scenario mappings and all 47 source actions referenced.")
    if action_meta.get("action_execution_contract_mapping_status") != "OWNER_REVIEW_REQUIRED_UNMAPPED":
        errors.append("Do not fabricate ActionExecutionContract-to-F01 executor mappings.")
    for action in action_rows:
        refs = action.get("scenario_refs", [])
        if not refs:
            errors.append(f"{action.get('action_id')}: missing P1-A scenario coverage.")
        if any(ref not in p1a_ids for ref in refs):
            errors.append(f"{action.get('action_id')}: scenario_refs contain unknown P1-A scenario.")
        if action.get("scenario_mapping_status") != "CANDIDATE_INFERRED_OWNER_REVIEW_REQUIRED":
            errors.append(f"{action.get('action_id')}: mapping must remain candidate pending Owner review.")
        if action.get("action_execution_contract_code_refs"):
            errors.append(f"{action.get('action_id')}: unapproved executor code mapping must not be fabricated.")
    coverage = a.get("scenario_coverage", [])
    coverage_ids = {x.get("scenario_id") for x in coverage}
    if len(coverage) != 12 or coverage_ids != p1a_ids:
        errors.append("P1-A scenario_coverage must cover all 12 P1-A scenarios exactly once.")
    reverse = {sid: sorted(x["action_id"] for x in action_rows if sid in x.get("scenario_refs", [])) for sid in p1a_ids}
    for row in coverage:
        sid = row.get("scenario_id")
        if sorted(row.get("source_action_ids", [])) != reverse.get(sid, []):
            errors.append(f"{sid}: reverse source_action_ids do not match F01 action scenario_refs.")
        if row.get("owner_review_required") is not True:
            errors.append(f"{sid}: Owner review must remain required.")
        if sid == "P1A-007":
            if row.get("source_action_ids") != [] or row.get("coverage_scope") != "CROSS_MODULE_M07_EXECUTION_CONTRACT":
                errors.append("P1A-007 must be explicitly cross-module, not falsely mapped to F01.")
            if set(row.get("related_action_execution_contract_codes", [])) != {"NUTRIENT_ARITHMETIC", "MEAL_SOLVER"}:
                errors.append("P1A-007 must identify M07 arithmetic/meal-solver contract references.")
        elif not row.get("source_action_ids"):
            errors.append(f"{sid}: F01-backed P1-A scenario has no source action coverage.")

    if not errors:
        checks.extend([
            "48 synthetic P1-A..P1-E candidate scenarios are unique and NOT_RUN",
            "P1-D 10x90x3=2700 node plan and 30d/60d checkpoints are consistent",
            "47 F01 atomic actions map to 12 candidate scenarios; M07-only P1A-007 is explicitly cross-module",
            "12 ActionExecutionContract codes remain unmapped pending Owner review",
            "global M17 P0, production DB and real-user data remain untouched",
        ])
    return {"status": "STATIC_ASSETS_VALID_OWNER_AND_RUNTIME_GATES_OPEN" if not errors else "FAIL",
            "scenario_count": total, "action_count": len(action_rows),
            "checks": checks, "errors": errors}

if __name__ == "__main__":
    report = validate()
    print(json.dumps(report, ensure_ascii=False, indent=2))
    raise SystemExit(0 if not report["errors"] else 1)
