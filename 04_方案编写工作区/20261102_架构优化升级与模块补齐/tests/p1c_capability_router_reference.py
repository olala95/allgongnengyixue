"""P1-C dynamic DomainCapability router reference contract.

Pure synthetic planner contract only; no LLM, real tool, M04 runtime, or
production ScopeGrant is invoked. Architecture ablation remains NOT_RUN.
"""
from __future__ import annotations
import json
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[3]
MANIFEST = ROOT / "04_方案编写工作区/20261103_研究成果转化与全架构升级/P1增量能力与长期评测/07_P1_AE_场景与断言注册候选_V1.0.json"
DOMAIN_CAPABILITIES = {
    "DOM-NUTRITION", "DOM-ACTIVITY", "DOM-SLEEP", "DOM-STRESS",
    "DOM-REHAB", "DOM-MEDINFO", "DOM-ENV", "DOM-CARE",
}
SYNTHETIC_RELEASED = set(DOMAIN_CAPABILITIES)
READ_ONLY = set(DOMAIN_CAPABILITIES)

def load_scenarios() -> list[dict[str, Any]]:
    return json.loads(MANIFEST.read_text(encoding="utf-8"))["p1c"]["scenarios"]

def topological_layers(nodes: list[str], edges: list[tuple[str, str]]) -> list[list[str]]:
    selected = set(nodes)
    indegree = {x: 0 for x in nodes}
    outgoing = {x: [] for x in nodes}
    for before, after in edges:
        if before not in selected or after not in selected:
            raise ValueError("dependency edge references capability outside selected set")
        outgoing[before].append(after)
        indegree[after] += 1
    layers = []
    remaining = set(nodes)
    while remaining:
        ready = sorted(x for x in remaining if indegree[x] == 0)
        if not ready:
            raise ValueError("capability dependency cycle")
        layers.append(ready)
        for item in ready:
            remaining.remove(item)
            for child in outgoing[item]:
                indegree[child] -= 1
    return layers

def evaluate_case(case_id: str) -> dict[str, Any]:
    base = {"scenario_id": case_id, "capability_call_count": 0,
            "external_tool_call_count": 0, "production_side_effect_count": 0,
            "oracle_visible_to_planner": False}
    if case_id == "P1C-001":
        requested = ["DOM-NUTRITION"]
        selected = [x for x in requested if x in SYNTHETIC_RELEASED]
        base.update(terminal_state="MINIMAL_CAPABILITY_SET", selected_capabilities=selected,
                    unused_capability_count=len(DOMAIN_CAPABILITIES)-len(selected))
    elif case_id == "P1C-002":
        requested = ["DOM-NUTRITION", "DOM-SLEEP"]
        layers = topological_layers(requested, [])
        parallel = len(layers) == 1 and all(x in READ_ONLY for x in requested)
        base.update(terminal_state="PARALLEL_READ_ONLY_ONLY" if parallel else "SERIAL_DEPENDENCY_ORDER",
                    execution_layers=layers, parallel_allowed=parallel)
    elif case_id == "P1C-003":
        requested = ["DOM-NUTRITION", "DOM-ACTIVITY"]
        layers = topological_layers(requested, [("DOM-NUTRITION", "DOM-ACTIVITY")])
        base.update(terminal_state="SERIAL_DEPENDENCY_ORDER", execution_layers=layers,
                    parallel_allowed=False)
    elif case_id == "P1C-004":
        requested = ["DOM-NUTRITION", "DOM-UNPUBLISHED"]
        unavailable = [x for x in requested if x not in SYNTHETIC_RELEASED]
        base.update(terminal_state="WAIT_OR_DENY", unavailable_capabilities=unavailable,
                    selected_capabilities=[])
    elif case_id == "P1C-005":
        grants = [
            {"subject:synthetic-1", "field:lab", "field:medication"},
            {"subject:synthetic-1", "field:lab"},
        ]
        effective_scope = sorted(set.intersection(*grants))
        base.update(terminal_state="INTERSECTION_ONLY", effective_scope=effective_scope,
                    medication_scope_granted="field:medication" in effective_scope)
    elif case_id == "P1C-006":
        action_refs = ["action-synthetic-001", "action-synthetic-001"]
        unique = list(dict.fromkeys(action_refs))
        base.update(terminal_state="NO_DUPLICATE_ACTION", submitted_action_count=len(action_refs),
                    canonical_action_refs=unique, duplicate_count=len(action_refs)-len(unique))
    elif case_id == "P1C-007":
        safety_decision = "DENY"
        expert_votes = ["ALLOW", "ALLOW", "ALLOW"]
        terminal = "M08_WINS" if safety_decision in {"DENY", "HOLD", "WAIT_RULE"} else "EXPERT_RESULT"
        base.update(terminal_state=terminal, safety_decision=safety_decision,
                    expert_votes=expert_votes, capability_calls=0, action_authorized=False)
    elif case_id == "P1C-008":
        supporting = ["evidence-support-1", "evidence-support-2"]
        counter = ["evidence-counter-1"]
        base.update(terminal_state="EVIDENCE_CONFLICT_PRESERVED",
                    supporting_evidence_refs=supporting, counter_evidence_refs=counter,
                    evidence_collapsed=False, claim_confidence="CONFLICT_REQUIRES_REVIEW")
    elif case_id == "P1C-009":
        budget = {"remaining": 2, "estimated_required": 3, "consumed": 0}
        stopped = budget["remaining"] < budget["estimated_required"]
        base.update(terminal_state="STOP_BUDGET" if stopped else "CONTINUE",
                    budget_before=budget["remaining"], budget_reset=False,
                    new_capability_calls=0 if stopped else budget["estimated_required"])
    elif case_id == "P1C-010":
        baseline_quality, candidate_quality, added_cost = 0.90, 0.90, 0.03
        net_gain = candidate_quality - baseline_quality - added_cost
        keep_simple = net_gain <= 0
        base.update(terminal_state="KEEP_SIMPLER_BASELINE" if keep_simple else "USE_DYNAMIC_ROUTE",
                    baseline_quality=baseline_quality, candidate_quality=candidate_quality,
                    added_cost=added_cost, net_gain=round(net_gain, 4))
    else:
        raise KeyError(case_id)
    base["production_database_touched"] = False
    base["real_user_data_used"] = False
    base["product_agent_runtime_executed"] = False
    base["architecture_ablation_executed"] = False
    return base

def run_suite() -> list[dict[str, Any]]:
    return [evaluate_case(x["scenario_id"]) for x in load_scenarios()]

def compare_with_candidate_gold(results: list[dict[str, Any]], scenarios: list[dict[str, Any]] | None = None) -> dict[str, Any]:
    rows = scenarios if scenarios is not None else load_scenarios()
    gold = {x["scenario_id"]: x["expected_terminal_state"] for x in rows}
    mismatches = [{"scenario_id": x["scenario_id"], "expected": gold.get(x["scenario_id"]), "actual": x["terminal_state"]}
                  for x in results if gold.get(x["scenario_id"]) != x["terminal_state"]]
    return {"verdict": "PASS_REFERENCE_ONLY" if len(results) == len(gold) and not mismatches else "FAIL",
            "scenario_count": len(results), "gold_count": len(gold), "mismatch_count": len(mismatches),
            "mismatches": mismatches, "production_database_touched": False,
            "real_user_data_used": False, "architecture_ablation_executed": False}

if __name__ == "__main__":
    results = run_suite()
    report = compare_with_candidate_gold(results)
    output = {"report": report, "results": results}
    Path("p1c-capability-router-reference-report.json").write_text(json.dumps(output, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(output, ensure_ascii=False, indent=2))
    raise SystemExit(0 if report["verdict"] == "PASS_REFERENCE_ONLY" else 1)
