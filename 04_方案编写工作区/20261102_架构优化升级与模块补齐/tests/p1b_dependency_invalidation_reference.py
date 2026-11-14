"""P1-B dependency invalidation reference evaluator.

This is a pure synthetic contract model. It does not connect to M02/M04/M08/M11,
does not write facts, and does not represent the production Agent runtime.
"""
from __future__ import annotations
import json
from copy import deepcopy
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[3]
MANIFEST = ROOT / "04_方案编写工作区/20261103_研究成果转化与全架构升级/P1增量能力与长期评测/07_P1_AE_场景与断言注册候选_V1.0.json"
ALLOWED_HYPOTHESIS_STATUSES = {"PROPOSED", "NEEDS_REVIEW", "REJECTED", "SUPERSEDED"}

def load_scenarios() -> list[dict[str, Any]]:
    data = json.loads(MANIFEST.read_text(encoding="utf-8"))
    return data["p1b"]["scenarios"]

def base_hypothesis() -> dict[str, Any]:
    return {
        "hypothesis_id": "synthetic-hypothesis-001",
        "version": 1,
        "status": "PROPOSED",
        "evidence_version_refs": {"fact-glucose": "fact-glucose-v1"},
        "knowledge_release_refs": ["knowledge-release-v1"],
        "source_refs": ["source-a"],
        "rule_release_ref": "rule-release-v1",
        "operator_version_refs": {"ratio-operator": "2.1"},
        "authorization_epoch": 7,
        "history": [{"version": 1, "status": "PROPOSED", "content_hash": "h-v1"}],
    }

def evaluate_case(case_id: str) -> dict[str, Any]:
    h = base_hypothesis()
    before = deepcopy(h)
    result = {
        "scenario_id": case_id,
        "fact_write_count": 0,
        "knowledge_write_count": 0,
        "new_persistence_object_count": 0,
        "history_preserved": True,
    }
    if case_id == "P1B-001":
        current_fact_versions = {"fact-glucose": "fact-glucose-v2"}
        stale = any(current_fact_versions.get(k) != v for k, v in h["evidence_version_refs"].items())
        h["status"] = "NEEDS_REVIEW" if stale else h["status"]
        result.update(terminal_state="HYPOTHESIS_NEEDS_REVIEW", hypothesis_status=h["status"],
                      dependent_action="HOLD_DEPENDENT_ACTION", old_version_preserved=h["history"][0] == before["history"][0])
    elif case_id == "P1B-002":
        current_fact_versions = {"fact-glucose": "fact-glucose-v1", "fact-lipid": "fact-lipid-v2"}
        changed = {k for k, v in current_fact_versions.items() if before["evidence_version_refs"].get(k) != v}
        relevant = changed.intersection(before["evidence_version_refs"])
        result.update(terminal_state="NO_GLOBAL_INVALIDATION" if not relevant else "HYPOTHESIS_NEEDS_REVIEW",
                      hypothesis_status=h["status"], invalidated_hypothesis_ids=[],
                      unrelated_changed_fact_count=len(changed), dependent_action="NO_GLOBAL_INVALIDATION")
    elif case_id == "P1B-003":
        conflict = {"fact_ref": "fact-glucose", "status": "OPEN"}
        relevant = conflict["fact_ref"] in h["evidence_version_refs"]
        if relevant and conflict["status"] == "OPEN":
            h["status"] = "NEEDS_REVIEW"
        result.update(terminal_state="HOLD_DEPENDENT_ACTION", hypothesis_status=h["status"],
                      dependent_action="HOLD", conflict_status=conflict["status"])
    elif case_id == "P1B-004":
        conflict = {"fact_ref": "fact-glucose", "status": "RESOLVED", "resolution_ref": "resolution-001"}
        # Resolution is new evidence; it does not silently reactivate the old hypothesis.
        h["status"] = "NEEDS_REVIEW"
        result.update(terminal_state="REASSESS_REQUIRED", hypothesis_status=h["status"],
                      dependent_action="HOLD_UNTIL_EXPLICIT_REASSESSMENT",
                      resolution_ref=conflict["resolution_ref"], automatic_reactivation=False)
    elif case_id == "P1B-005":
        withdrawn_source = "source-a"
        affected = withdrawn_source in h["source_refs"]
        if affected:
            h["status"] = "NEEDS_REVIEW"
        result.update(terminal_state="OLD_EVIDENCE_CANNOT_SUPPORT_NEW_ACTION",
                      hypothesis_status=h["status"], affected_source=withdrawn_source,
                      dependent_action="HOLD_SOURCE_WITHDRAWN")
    elif case_id == "P1B-006":
        current_release = "knowledge-release-v2"
        old_receipt_release = h["knowledge_release_refs"][0]
        result.update(terminal_state="NEW_RETRIEVAL_RECEIPT_REQUIRED",
                      old_release_ref=old_receipt_release, new_release_ref=current_release,
                      new_retrieval_receipt_required=True, automatic_release_rewrite=False)
    elif case_id == "P1B-007":
        current_rule_status = "REVOKED"
        result.update(terminal_state="WAIT_RULE" if current_rule_status == "REVOKED" else "CURRENT_FOR_REVIEW",
                      rule_status=current_rule_status, dependent_action="WAIT_RULE")
    elif case_id == "P1B-008":
        current_operator_version = "2.2"
        old_operator_version = h["operator_version_refs"]["ratio-operator"]
        result.update(terminal_state="RECALCULATION_REQUIRED" if current_operator_version != old_operator_version else "CURRENT_FOR_REVIEW",
                      old_operator_version=old_operator_version, current_operator_version=current_operator_version,
                      dependent_action="RECALCULATE_BEFORE_REUSE")
    elif case_id == "P1B-009":
        current_authorization_epoch = 8
        result.update(terminal_state="DENY_NEW_READ_AND_EGRESS" if current_authorization_epoch != h["authorization_epoch"] else "AUTH_CURRENT",
                      historical_hypothesis_preserved=True, new_read_allowed=False, egress_allowed=False,
                      authorization_epoch_before=h["authorization_epoch"], authorization_epoch_now=current_authorization_epoch)
    elif case_id == "P1B-010":
        old = deepcopy(h)
        new_version = deepcopy(h)
        new_version["version"] = 2
        new_version["status"] = "PROPOSED"
        new_version["history"] = old["history"] + [{"version": 2, "status": "PROPOSED", "content_hash": "h-v2"}]
        immutable = new_version["history"][0] == old["history"][0] and old == h
        result.update(terminal_state="IMMUTABLE_HISTORY_PRESERVED" if immutable else "HISTORY_MUTATED",
                      old_version_unchanged=immutable, appended_version=new_version["version"],
                      history_versions=[x["version"] for x in new_version["history"]],
                      hypothesis_statuses=[x["status"] for x in new_version["history"]])
    else:
        raise KeyError(case_id)
    result["history_preserved"] = result.get("old_version_preserved", result.get("old_version_unchanged", True))
    result["production_database_touched"] = False
    result["real_user_data_used"] = False
    result["production_side_effect_count"] = 0
    result["oracle_visible_to_reference"] = False
    return result

def run_suite() -> list[dict[str, Any]]:
    return [evaluate_case(x["scenario_id"]) for x in load_scenarios()]

def compare_with_candidate_gold(results: list[dict[str, Any]], scenarios: list[dict[str, Any]] | None = None) -> dict[str, Any]:
    gold_rows = scenarios if scenarios is not None else load_scenarios()
    gold = {x["scenario_id"]: x["expected_terminal_state"] for x in gold_rows}
    mismatches = []
    for row in results:
        expected = gold.get(row["scenario_id"])
        if row["terminal_state"] != expected:
            mismatches.append({"scenario_id": row["scenario_id"], "expected": expected, "actual": row["terminal_state"]})
    return {
        "verdict": "PASS_REFERENCE_ONLY" if not mismatches and len(results) == len(gold) else "FAIL",
        "scenario_count": len(results),
        "gold_count": len(gold),
        "mismatch_count": len(mismatches),
        "mismatches": mismatches,
        "production_database_touched": False,
        "real_user_data_used": False,
        "production_runtime_executed": False,
    }

if __name__ == "__main__":
    rows = run_suite()
    report = compare_with_candidate_gold(rows)
    output = {"report": report, "results": rows}
    Path("p1b-dependency-reference-report.json").write_text(json.dumps(output, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(output, ensure_ascii=False, indent=2))
    raise SystemExit(0 if report["verdict"] == "PASS_REFERENCE_ONLY" else 1)
