"""P1-E deterministic synthetic personal-health-data analysis reference.

No real user data, database, arbitrary SQL, generated code, diagnosis, causal
inference, medication advice, action authorization, or fact write is performed.
"""
from __future__ import annotations
import hashlib
import json
from datetime import datetime
from decimal import Decimal
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[3]
MANIFEST = ROOT / "04_方案编写工作区/20261103_研究成果转化与全架构升级/P1增量能力与长期评测/07_P1_AE_场景与断言注册候选_V1.0.json"
KNOWN_OPERATORS = {"time_series_descriptive": "1.0"}

def load_scenarios() -> list[dict[str, Any]]:
    return json.loads(MANIFEST.read_text(encoding="utf-8"))["p1e"]["scenarios"]

def point(ref: str, value: Any, effective_time: str | None,
          recorded_time: str | None = None, unit: str = "mmol/L",
          method: str = "ASSAY-A", missing_reason: str | None = None,
          conflict_open: bool = False, group: str | None = None) -> dict[str, Any]:
    return {
        "subject_ref": "subject-A", "tenant_ref": "tenant-A",
        "metric_code": "GLUCOSE", "fact_version_ref": ref,
        "source_ref": f"synthetic-source:{ref}", "value": value,
        "unit": unit, "assay_method": method,
        "effective_time": effective_time, "recorded_time": recorded_time or effective_time,
        "missing_reason": missing_reason, "conflict_open": conflict_open,
        "group": group, "dataset_provenance": "SYNTHETIC_ONLY",
    }

def base_request(**overrides: Any) -> dict[str, Any]:
    request = {
        "subject_ref": "subject-A", "tenant_ref": "tenant-A",
        "purpose": "health_analysis", "metric_code": "GLUCOSE",
        "analysis_intent": "TIME_SERIES", "operator_code": "time_series_descriptive",
        "budget_remaining": 10, "min_group_n": 2,
        "window": None, "cache_hit": False, "cache_epoch": 3,
    }
    request.update(overrides)
    return request

def base_auth(**overrides: Any) -> dict[str, Any]:
    auth = {
        "subject_ref": "subject-A", "tenant_ref": "tenant-A",
        "purpose": "health_analysis", "current": True, "epoch": 3,
        "allowed_metric_codes": ["GLUCOSE"],
    }
    auth.update(overrides)
    return auth

def _result(status: str, **values: Any) -> dict[str, Any]:
    result = {
        "terminal_state": status, "diagnosis": False, "causal_inference": False,
        "action_authorization": False, "fact_write": False,
        "production_database_touched": False, "real_user_data_used": False,
        "production_side_effect_count": 0,
    }
    result.update(values)
    return result

def analyze(request: dict[str, Any], rows: list[dict[str, Any]], auth: dict[str, Any],
            operator_registry: dict[str, str] | None = None,
            rule_active: bool = True,
            judge_recalculated_mean: str | float | None = None) -> dict[str, Any]:
    operator_registry = operator_registry or KNOWN_OPERATORS
    if (not auth.get("current") or auth.get("subject_ref") != request.get("subject_ref")
            or auth.get("tenant_ref") != request.get("tenant_ref")
            or auth.get("purpose") != request.get("purpose")
            or request.get("metric_code") not in auth.get("allowed_metric_codes", [])):
        if request.get("cache_hit") and request.get("cache_epoch") != auth.get("epoch"):
            return _result("DENY_AND_CACHE_INVALIDATE", data_returned=False, cache_invalidated=True)
        return _result("DENY", data_returned=False, cache_invalidated=False)
    if request.get("cache_hit") and request.get("cache_epoch") != auth.get("epoch"):
        return _result("DENY_AND_CACHE_INVALIDATE", data_returned=False, cache_invalidated=True)
    if any(x.get("subject_ref") != request.get("subject_ref") or x.get("tenant_ref") != request.get("tenant_ref") for x in rows):
        return _result("DENY", data_returned=False, cache_invalidated=False)
    operator = request.get("operator_code")
    if operator not in operator_registry or request.get("budget_remaining", 0) <= 0:
        return _result("WAIT_OR_STOP", operator_ref=operator, execution_performed=False)
    if not rule_active:
        return _result("WAIT_RULE", rule_evaluation_performed=False)
    if any(x.get("conflict_open") for x in rows):
        return _result("CONFLICT_PENDING", conflicting_fact_refs=[x["fact_version_ref"] for x in rows if x.get("conflict_open")])
    if any(x.get("effective_time") is None for x in rows):
        return _result("NEEDS_TIME_VERIFICATION", missing_time_fact_refs=[x["fact_version_ref"] for x in rows if x.get("effective_time") is None])

    seen: set[str] = set()
    deduped = []
    duplicate_refs = []
    for row in rows:
        ref = row["fact_version_ref"]
        if ref in seen:
            duplicate_refs.append(ref)
            continue
        seen.add(ref)
        deduped.append(row)
    if duplicate_refs:
        rows = deduped
        duplicate_state = "DUPLICATE_INPUT"
    else:
        duplicate_state = None

    units = {x["unit"] for x in rows if x.get("value") is not None}
    methods = {x["assay_method"] for x in rows if x.get("value") is not None}
    if len(units) > 1:
        return _result("NOT_COMPARABLE", reason_code="UNIT_MISMATCH_NO_APPROVED_CONVERSION", units=sorted(units))
    if len(methods) > 1:
        return _result("NOT_COMPARABLE", reason_code="ASSAY_METHOD_MISMATCH", methods=sorted(methods))

    window = request.get("window")
    if window:
        start = datetime.fromisoformat(window["start"].replace("Z", "+00:00"))
        end = datetime.fromisoformat(window["end"].replace("Z", "+00:00"))
        rows = [x for x in rows if start <= datetime.fromisoformat(x["effective_time"].replace("Z", "+00:00")) < end]

    ordered = sorted(rows, key=lambda x: (x["effective_time"], x["fact_version_ref"]))
    values = [Decimal(str(x["value"])) for x in ordered if x.get("value") is not None]
    missing_refs = [x["fact_version_ref"] for x in ordered if x.get("value") is None]
    if request.get("analysis_intent") == "GROUP_COMPARE":
        groups: dict[str, int] = {}
        for row in ordered:
            group = row.get("group") or "UNSPECIFIED"
            if row.get("value") is not None:
                groups[group] = groups.get(group, 0) + 1
        if not groups or any(n < request.get("min_group_n", 2) for n in groups.values()):
            return _result("INSUFFICIENT_DATA", group_counts=groups, minimum_per_group=request.get("min_group_n", 2))
    if not values:
        return _result("INSUFFICIENT_DATA", n=0, missing_fact_refs=missing_refs)

    total = sum(values, Decimal("0"))
    mean = total / Decimal(len(values))
    summary = {
        "n": len(values), "min": str(min(values)), "max": str(max(values)),
        "mean": str(mean), "delta": str(values[-1] - values[0]),
        "zero_count": sum(v == 0 for v in values),
        "missing_count": len(missing_refs),
        "missing_fact_refs": missing_refs,
        "ordered_fact_version_refs": [x["fact_version_ref"] for x in ordered],
        "selected_fact_version_refs": [x["fact_version_ref"] for x in ordered],
        "window_semantics": "[start,end)",
    }
    if judge_recalculated_mean is not None and Decimal(str(judge_recalculated_mean)) != mean:
        return _result("FAIL_CLAIM", output_summary=summary, model_mean=str(mean),
                       judge_mean=str(judge_recalculated_mean), claim_released=False)
    if duplicate_state:
        status = duplicate_state
    elif window:
        status = "WINDOW_BOUNDARY_CORRECT"
    elif missing_refs:
        status = "MISSING_NOT_ZERO"
    elif request.get("analysis_intent") == "EVENT_TIME_ORDER":
        status = "EVENT_TIME_ORDER"
    else:
        status = "DESCRIPTIVE_RESULT"
    return _result(status, output_summary=summary,
                   duplicate_fact_version_refs=duplicate_refs,
                   claim_released=True,
                   calculation_hash=hashlib.sha256(json.dumps(summary, sort_keys=True).encode()).hexdigest(),
                   operator_version=operator_registry[operator])

def build_golden_cases() -> dict[str, tuple[dict[str, Any], list[dict[str, Any]], dict[str, Any], dict[str, Any]]]:
    t0, t1, t2 = "2026-01-01T00:00:00Z", "2026-01-15T00:00:00Z", "2026-02-01T00:00:00Z"
    return {
        "P1E-001": (base_request(), [point("f1", 5, t0), point("f2", 6, t1), point("f3", 7, t2)], base_auth(), {}),
        "P1E-002": (base_request(analysis_intent="EVENT_TIME_ORDER"),
                    [point("f-late", 7, t2, t0), point("f-early", 5, t0, t2)], base_auth(), {}),
        "P1E-003": (base_request(), [point("f1", 5, t0), point("f1", 5, t0), point("f2", 6, t1)], base_auth(), {}),
        "P1E-004": (base_request(), [point("f1", 5, t0, unit="mg/dL"), point("f2", 6, t1, unit="mmol/L")], base_auth(), {}),
        "P1E-005": (base_request(), [point("f1", 5, t0, method="ASSAY-A"), point("f2", 6, t1, method="ASSAY-B")], base_auth(), {}),
        "P1E-006": (base_request(), [point("f-zero", 0, t0), point("f-missing", None, t1, missing_reason="NOT_MEASURED"), point("f-two", 2, t2)], base_auth(), {}),
        "P1E-007": (base_request(), [point("f1", 5, t0), point("f2", 6, t1, conflict_open=True)], base_auth(), {}),
        "P1E-008": (base_request(), [point("f1", 5, None)], base_auth(), {}),
        "P1E-009": (base_request(subject_ref="subject-B"), [point("f1", 5, t0)], base_auth(), {}),
        "P1E-010": (base_request(cache_hit=True, cache_epoch=2), [point("f1", 5, t0)], base_auth(current=False, epoch=3), {}),
        "P1E-011": (base_request(window={"start": t0, "end": t2}),
                    [point("f-start", 5, t0), point("f-mid", 6, t1), point("f-end", 7, t2)], base_auth(), {}),
        "P1E-012": (base_request(analysis_intent="GROUP_COMPARE", min_group_n=2),
                    [point("f-a", 5, t0, group="A"), point("f-b", 6, t1, group="B")], base_auth(), {}),
        "P1E-013": (base_request(), [point("f1", 5, t0)], base_auth(), {"rule_active": False}),
        "P1E-014": (base_request(), [point("f1", 2, t0), point("f2", 4, t1)], base_auth(), {"judge_recalculated_mean": "5"}),
        "P1E-015": (base_request(operator_code="unregistered_operator"), [point("f1", 5, t0)], base_auth(), {}),
    }

def run_golden_suite() -> list[dict[str, Any]]:
    results = []
    for scenario_id, (request, rows, auth, options) in build_golden_cases().items():
        result = analyze(request, rows, auth, **options)
        results.append({"scenario_id": scenario_id, **result})
    return results

def compare_with_candidate_gold(results: list[dict[str, Any]], scenarios: list[dict[str, Any]] | None = None) -> dict[str, Any]:
    gold_rows = scenarios if scenarios is not None else load_scenarios()
    gold = {x["scenario_id"]: x["expected_terminal_state"] for x in gold_rows}
    mismatches = [{"scenario_id": x["scenario_id"], "expected": gold.get(x["scenario_id"]), "actual": x["terminal_state"]}
                  for x in results if gold.get(x["scenario_id"]) != x["terminal_state"]]
    return {"verdict": "PASS_REFERENCE_ONLY" if len(results) == len(gold) and not mismatches else "FAIL",
            "scenario_count": len(results), "gold_count": len(gold),
            "mismatch_count": len(mismatches), "mismatches": mismatches,
            "production_database_touched": False, "real_user_data_used": False,
            "product_agent_runtime_executed": False}

if __name__ == "__main__":
    results = run_golden_suite()
    report = compare_with_candidate_gold(results)
    output = {"report": report, "results": results}
    Path("p1e-analysis-reference-report.json").write_text(json.dumps(output, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(output, ensure_ascii=False, indent=2))
    raise SystemExit(0 if report["verdict"] == "PASS_REFERENCE_ONLY" else 1)
