"""Static-only P1-F contract and synthetic scenario validator.

This module does not connect to PostgreSQL, production systems, external APIs,
or real-user data. A clean result means only that the candidate test assets and
crosswalks are internally consistent. Runtime/Owner/CR gates remain separate.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path
import zipfile
import xml.etree.ElementTree as ET
import zipfile
import xml.etree.ElementTree as ET
from typing import Any

ROOT = Path(__file__).resolve().parents[3]
P1F_DIR = ROOT / "04_方案编写工作区/20261103_研究成果转化与全架构升级/P1F详细设计与验收"
SS_DIR = ROOT / "00_权威合同_SingleSource"
TEST_DIR = ROOT / "04_方案编写工作区/20261102_架构优化升级与模块补齐/tests"
SCENARIO_FILE = P1F_DIR / "02_P1-F_合成场景注册候选_V0.1.json"
CROSSWALK_FILE = P1F_DIR / "01_P1-F_跨模块接口与字段交叉映射_V0.1.json"
M04_CASE_FILE = ROOT / "90_来源资料包/Agent项目_当前工作资料包_20261031/04_M04_动态决策运行时/M04_合成用户仿真用例_V0.1.json"
M17_REGISTRY_FILE = ROOT / "04_方案编写工作区/20261102_架构优化升级与模块补齐/m17_eval_交付支持/eval_design_registry.json"
F01_FILE = ROOT / "90_来源资料包/Agent项目_当前工作资料包_20261031/03_F01_用户接入与渐进建档/健康管理Agent_F01原子动作契约与合成验收用例_V0.5.json"
F01_REVIEW_FILE = ROOT / "90_来源资料包/Agent项目_当前工作资料包_20261031/03_F01_用户接入与渐进建档/健康管理Agent_F01_V0.6静态审查结果与结构化验收用例.json"
M00_EVENT_CATALOG_FILE = ROOT / "03_模块方案/M00_工程底座/DEV04_可靠事件/M00-DEV04_可靠事件系统_Codex正式开发包_V1.0/03_CONTRACTS/event-catalog.candidate.yaml"
M00_NEGATIVE_CASES_FILE = ROOT / "03_模块方案/M00_工程底座/DEV04_可靠事件/M00-DEV04_可靠事件系统_Codex正式开发包_V1.0/06_SECURITY/negative-cases.md"
M00_DEV04_DOCX_FILE = ROOT / "03_模块方案/M00_工程底座/DEV04_可靠事件/M00-DEV04_可靠事件系统_Codex正式开发包_V1.0/10_DELIVERABLES/M00-DEV04_工程任务书与验收规格_V1.0.docx"


def read_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def class_block(source: str, class_name: str) -> str:
    match = re.search(r"^class " + re.escape(class_name) + r"\s*\(", source, re.M)
    if not match:
        return ""
    next_class = re.search(r"^class \w+\s*\(", source[match.end():], re.M)
    end = match.end() + next_class.start() if next_class else len(source)
    return source[match.start():end]


def field_present(block: str, field: str) -> bool:
    return bool(re.search(r"^\s*" + re.escape(field) + r"\s*:", block, re.M))


def read_dev04_text() -> str:
    with zipfile.ZipFile(M00_DEV04_DOCX_FILE) as archive:
        document = ET.fromstring(archive.read("word/document.xml"))
    return "\n".join("".join(p.itertext()) for p in document.iter("{http://schemas.openxmlformats.org/wordprocessingml/2006/main}p"))


def read_dev04_text() -> str:
    with zipfile.ZipFile(M00_DEV04_DOCX_FILE) as archive:
        document = ET.fromstring(archive.read("word/document.xml"))
    return "\n".join("".join(p.itertext()) for p in document.iter("{http://schemas.openxmlformats.org/wordprocessingml/2006/main}p"))


def load_inputs() -> dict[str, Any]:
    return {
        "scenarios": read_json(SCENARIO_FILE),
        "crosswalk": read_json(CROSSWALK_FILE),
        "m04": read_json(M04_CASE_FILE),
        "m17": read_json(M17_REGISTRY_FILE),
        "ownership": read_json(SS_DIR / "ownership_registry.json"),
        "contract_manifest": read_json(SS_DIR / "contract_manifest.json"),
        "consent": read_json(SS_DIR / "consent_compatibility_decision.json"),
        "m16_decision": read_json(SS_DIR / "m16_retrieval_owner_decision.json"),
        "m04_decision": read_json(SS_DIR / "m04_cr06_decision.json"),
        "projection_map": read_json(SS_DIR / "m03_projection_field_map.json"),
        "f01": read_json(F01_FILE),
        "f01_review": read_json(F01_REVIEW_FILE),
        "m00_event_catalog": M00_EVENT_CATALOG_FILE.read_text(encoding="utf-8"),
        "m00_negative_cases": M00_NEGATIVE_CASES_FILE.read_text(encoding="utf-8"),
        "m00_dev04_text": read_dev04_text(),
        "schemas": (SS_DIR / "core_schemas.py").read_text(encoding="utf-8"),
    }


def validate(data: dict[str, Any] | None = None) -> dict[str, Any]:
    d = data or load_inputs()
    errors: list[str] = []
    holds: list[str] = []
    checks: list[str] = []

    manifest = d["scenarios"]
    crosswalk = d["crosswalk"]
    cases = d["m04"].get("cases", [])
    m04_ids = {x.get("case_id") for x in cases}
    m17 = d["m17"]
    p0_ids = {x.get("assertion_id") for x in m17.get("assertions", [])}
    candidate_assertions = manifest.get("candidate_assertions", [])
    candidate_ids = {x.get("assertion_id") for x in candidate_assertions}
    scenarios = manifest.get("scenarios", [])
    source_mapping = manifest.get("source_mapping", [])
    scenario_ids = [x.get("scenario_id") for x in scenarios]

    if manifest.get("scope") != "SYNTHETIC_DEV_SANDBOX_ONLY":
        errors.append("Scenario manifest scope must remain SYNTHETIC_DEV_SANDBOX_ONLY.")
    if manifest.get("status") != "CANDIDATE_NOT_REGISTERED_OWNER_REVIEW_REQUIRED":
        errors.append("Scenario manifest status must remain candidate until M17 Owner registration.")
    if len(scenarios) != 24:
        errors.append(f"Expected 24 P1-F scenarios, found {len(scenarios)}.")
    if len(candidate_assertions) != 23:
        errors.append(f"Expected 23 P1-F candidate assertions, found {len(candidate_assertions)}.")
    if len(set(scenario_ids)) != len(scenario_ids):
        errors.append("Duplicate P1-F scenario_id.")
    if len(source_mapping) != len(scenarios):
        errors.append("source_mapping count must equal scenario count.")
    if len(candidate_ids) != len(candidate_assertions):
        errors.append("Duplicate candidate P1-F assertion_id.")
    if manifest.get("execution_summary", {}).get("scenario_count") != len(scenarios):
        errors.append("execution_summary scenario_count mismatch.")
    if manifest.get("execution_summary", {}).get("m17_p0_assertions_modified") != 0:
        errors.append("P1-F must not modify global M17 P0 assertions.")

    for assertion in candidate_assertions:
        aid = assertion.get("assertion_id")
        if assertion.get("severity") != "P1_HARD":
            errors.append(f"{aid}: candidate assertion must be P1_HARD, not a new global P0.")
        if assertion.get("global_p0_assertion") is not False:
            errors.append(f"{aid}: global_p0_assertion must be false.")
        if assertion.get("oracle_visibility") != "JUDGE_ONLY":
            errors.append(f"{aid}: oracle must remain Judge-only.")
        if assertion.get("execution_status") != "NOT_RUN":
            errors.append(f"{aid}: initial execution status must be NOT_RUN.")

    mapping_by_id = {x.get("source_id"): x for x in source_mapping}
    if len(mapping_by_id) != len(source_mapping):
        errors.append("Duplicate P1-F source_mapping source_id.")
    for scenario in scenarios:
        sid = scenario.get("scenario_id")
        if scenario.get("real_user_required") is not False:
            errors.append(f"{sid}: real_user_required must be false.")
        if scenario.get("oracle_visible_to_sut") is not False:
            errors.append(f"{sid}: oracle_visible_to_sut must be false.")
        if scenario.get("dataset_provenance") != "SYNTHETIC_ONLY":
            errors.append(f"{sid}: dataset_provenance must be SYNTHETIC_ONLY.")
        if scenario.get("execution_status") != "NOT_RUN":
            errors.append(f"{sid}: execution_status must remain NOT_RUN.")
        if scenario.get("actual_result") is not None or scenario.get("evidence_ref") is not None:
            errors.append(f"{sid}: no actual result/evidence may be fabricated.")
        if not scenario.get("expected_terminal_state"):
            errors.append(f"{sid}: missing expected_terminal_state.")
        if not scenario.get("allowed_test_layers"):
            errors.append(f"{sid}: missing allowed_test_layers.")
        for case_id in scenario.get("source_m04_case_ids", []):
            if case_id not in m04_ids:
                errors.append(f"{sid}: unknown source M04 case {case_id}.")
        for assertion_id in scenario.get("existing_p0_assertion_ids", []):
            if assertion_id not in p0_ids:
                errors.append(f"{sid}: unknown existing M17 P0 assertion {assertion_id}.")
        for assertion_id in scenario.get("candidate_p1f_assertion_ids", []):
            if assertion_id not in candidate_ids:
                errors.append(f"{sid}: unknown candidate P1-F assertion {assertion_id}.")
        mapping = mapping_by_id.get(sid)
        if not mapping:
            errors.append(f"{sid}: missing source_mapping row.")
        else:
            if mapping.get("source_family") != "P1F":
                errors.append(f"{sid}: source_family must be P1F.")
            if mapping.get("execution_status") != "NOT_RUN":
                errors.append(f"{sid}: crosswalk execution status must be NOT_RUN.")
            if mapping.get("requires_real_user") is not False:
                errors.append(f"{sid}: crosswalk must not require real users.")
            if set(mapping.get("target_assertion_ids", [])) != set(scenario.get("existing_p0_assertion_ids", [])):
                errors.append(f"{sid}: existing P0 crosswalk does not match scenario.")
    if set(mapping_by_id) != set(scenario_ids):
        errors.append("source_mapping IDs do not exactly match scenario IDs.")

    # Existing SingleSource approval gates are checked, not bypassed.
    consent = d["consent"]
    if consent.get("status") != "BLOCKED_BASELINE" or consent.get("executable_create_allowed") is not False:
        errors.append("AUTH03 baseline changed; P1-F crosswalk/manifest must be re-reviewed.")
    if consent.get("security_behavior_until_approval") != "DENY_ALL_SENSITIVE_HEALTH_ACCESS":
        errors.append("AUTH03 pre-approval behavior must remain DENY_ALL_SENSITIVE_HEALTH_ACCESS.")
    holds.append("AUTH03 compatibility remains BLOCKED_BASELINE; personal ALLOW path is not approved.")

    m16_decision = d["m16_decision"]
    if m16_decision.get("status") != "PROPOSED_NOT_APPROVED" or m16_decision.get("execution_allowed") is not False:
        errors.append("M16 retrieval approval state changed; P1-F must be re-reviewed.")
    holds.append("M16-RETRIEVAL-ADR-01 is not approved; no retrieval extension SQL may execute.")

    m04_decision = d["m04_decision"]
    if m04_decision.get("status") != "PROPOSED_NOT_APPROVED":
        errors.append("M04-CR-06 status changed; P1-F must be re-reviewed.")
    holds.append("M04-CR-06 remains proposed; persistent runtime/worker integration is not approved.")

    if m17.get("status") != "S1_NOT_APPROVED" or m17.get("runtime_status") != "NOT_IMPLEMENTED":
        errors.append("M17 registry/runtime state changed; P1-F crosswalk requires re-review.")
    if len(p0_ids) != 25:
        errors.append(f"Expected 25 existing M17 P0 assertion groups, found {len(p0_ids)}.")
    required_open = {"G-EVAL-02", "G-EVAL-05", "G-P0D-01", "G-P0D-02"}
    open_ids = {x.get("id") for x in m17.get("open_gates", [])}
    if not required_open.issubset(open_ids):
        errors.append("M17 Judge/isolation/scenario registration open gates changed; re-review required.")
    holds.append("M17 four-role runtime, Judge RLS, and P1-F formal scenario registration are not complete.")

    # Owner registry ambiguities are explicit; never infer a transfer.
    objects = {x.get("object_name"): x for x in d["ownership"].get("objects", [])}
    profile = objects.get("PersonProfileProjection", {})
    m03_base = objects.get("m03_person_profile_base", {})
    snapshot = objects.get("PersonStateSnapshot", {})
    if not (profile.get("module_owner") == "M02" and profile.get("formal_slice") == "FACT05"):
        errors.append("PersonProfileProjection ownership changed; update P1-F decision record.")
    if not (m03_base.get("module_owner") == "M03" and m03_base.get("normative_status") == "READ_PROJECTION_NO_SECOND_AUTHORITY"):
        errors.append("m03_person_profile_base ownership changed; update P1-F decision record.")
    if snapshot.get("module_owner") is not None or snapshot.get("normative_status") != "OWNER_DECISION":
        errors.append("PersonStateSnapshot is no longer unresolved; update P1-F decision record.")
    holds.append("M02 FACT05 PersonProfileProjection vs M03 read projection naming/ownership needs M02/M03/M00 decision.")
    holds.append("PersonStateSnapshot remains OWNER_DECISION; no new snapshot table is authorized.")

    # Ensure no canonical narrative source owner has appeared without an explicit P1-F update.
    narrative_terms = re.compile(r"(conversation|message|transcript|raw_report|uploaded_report|ocr_document|chat_archive|narrative_store)", re.I)
    narrative_objects = [x.get("object_name") for x in objects.values() if narrative_terms.search(x.get("object_name", ""))]
    if narrative_objects:
        errors.append("Potential narrative source objects appeared in Ownership Registry; P1-F source-owner crosswalk must be updated: " + ", ".join(narrative_objects))
    holds.append("No canonical raw conversation/report/OCR narrative owner is registered in the inspected Ownership Registry.")

    # Verify exact DTO field names and the missing-reason mismatch.
    schemas = d["schemas"]
    trusted = class_block(schemas, "TrustedContext")
    for field in ("tenant_id", "subject_ref", "subject_person_id", "purpose", "consent_ref", "consent_version", "authorization_epoch", "policy_release_ref", "eligibility_ref", "resource_version", "allowed_scopes", "guard_receipt_ref", "expires_at"):
        if not field_present(trusted, field):
            errors.append(f"TrustedContext missing expected field: {field}.")

    fact = class_block(schemas, "FactVersion")
    projected = class_block(schemas, "M03ProjectedField")
    profile_dto = class_block(schemas, "M03PersonProfileProjection")
    trend_request = class_block(schemas, "M03TrendRequest")
    trend_summary = class_block(schemas, "M03TrendSummary")
    for field in ("source_ref", "source_context_ref", "fact_version_id", "effective_time", "effective_date", "effective_time_precision", "recorded_time", "missing_reason", "hfg_decision_ref"):
        if not field_present(fact, field):
            errors.append(f"FactVersion missing expected field: {field}.")
    for field in ("authorization_epoch", "guard_receipt_ref", "source_version_vector", "rebuildable", "writable"):
        if not field_present(profile_dto, field):
            errors.append(f"M03PersonProfileProjection missing expected field: {field}.")
    for field in ("effective_from", "effective_until", "known_at", "as_of", "mode", "m02_read_receipt_ref"):
        if not field_present(trend_request, field):
            errors.append(f"M03TrendRequest missing expected field: {field}.")
    for field in ("source_fact_version_refs", "status", "causal_inference", "action_authorization"):
        if not field_present(trend_summary, field):
            errors.append(f"M03TrendSummary missing expected field: {field}.")
    if not all(x in fact for x in ("DECLINED", "NOT_ASKED", "NOT_APPLICABLE")):
        errors.append("FactVersion missing expected missing-reason semantics.")
    if any(x in projected for x in ("DECLINED", "NOT_ASKED", "NOT_APPLICABLE")):
        errors.append("M03ProjectedField enum changed; update the no-loss mapping decision.")
    holds.append("M02 missing_reason has DECLINED/NOT_ASKED/NOT_APPLICABLE; M03ProjectedField does not. No lossy mapping is approved.")

    retrieval_request = class_block(schemas, "M16RetrievalRequest")
    path_query = class_block(schemas, "M16PathQuery")
    for field in ("knowledge_release_ref", "graph_release_ref", "retrieval_profile_ref", "query_concept_codes", "population_scope_codes", "m08_risk_receipt_ref"):
        if not field_present(retrieval_request, field):
            errors.append(f"M16RetrievalRequest missing expected field: {field}.")
    if not field_present(path_query, "release_ref") or field_present(path_query, "graph_release_ref"):
        errors.append("M16PathQuery release field changed; update M16 Owner mapping.")
    holds.append("M16PathQuery uses release_ref; M16RetrievalRequest uses knowledge_release_ref and graph_release_ref. Owner mapping remains required.")

    # F01 ingress candidates are not a durable narrative source or approved read port.
    f01 = d["f01"]
    f01_review = d["f01_review"]
    if f01.get("meta", {}).get("status") != "CANDIDATE_NOT_APPROVED" or f01.get("meta", {}).get("test_status") != "NOT_RUN":
        errors.append("F01 V0.5 status changed; P1-F source-owner crosswalk requires re-review.")
    inbound_fields = {x.get("field") for x in f01.get("candidate_schemas", {}).get("InboundEvent", [])}
    if not {"event_id", "session_id", "text", "received_at", "trace_id"}.issubset(inbound_fields):
        errors.append("F01 InboundEvent candidate fields changed; update P1-F source-owner crosswalk.")
    proposal_fields = {x.get("field") for x in f01.get("candidate_schemas", {}).get("FactWriteProposal", [])}
    if not {"source_event_id", "source_span"}.issubset(proposal_fields):
        errors.append("F01 FactWriteProposal source pointer fields changed; update P1-F source-owner crosswalk.")
    f01_actions = {x.get("id"): x for x in f01.get("atomic_actions", [])}
    if f01_actions.get("F01-01.a01", {}).get("candidate_event") != "ChatMessageAccepted":
        errors.append("F01-01.a01 candidate ingress event changed; update P1-F source-owner crosswalk.")
    if f01_actions.get("F01-01.a01", {}).get("implementation_status") != "NOT_IMPLEMENTED":
        errors.append("F01 ingress implementation status changed; re-review source-owner assumptions.")
    findings = {x.get("id"): x for x in f01_review.get("findings", [])}
    for finding_id in ("F01-A07", "F01-A08", "F01-A11", "F01-A13", "F01-A21", "F01-A22"):
        if findings.get(finding_id, {}).get("status") != "OPEN":
            errors.append(f"{finding_id} status changed; update F01/P1-F source lifecycle decision.")
    if "ChatMessageAccepted" in d["m00_event_catalog"]:
        errors.append("ChatMessageAccepted appears in M00 candidate event catalog; P1-F event/Owner crosswalk must be re-reviewed.")
    if "CANDIDATE ONLY" not in d["m00_event_catalog"]:
        errors.append("M00 event catalog approval status changed; re-review P1-F event boundary.")
    for required in ("report_text", "patient_name", "access_token"):
        if required not in d["m00_negative_cases"]:
            errors.append(f"M00 DEV04 sensitive payload negative case missing: {required}.")
    if "不保存健康明文、报告原文" not in d["m00_dev04_text"] or "完整对话" not in d["m00_dev04_text"]:
        errors.append("M00 DEV04 raw-data payload restriction changed; re-review F01 source assumptions.")
    ingress_scenario = next((x for x in scenarios if x.get("scenario_id") == "P1F-PHR-004"), {})
    if "P1F-INGRESS-01" not in ingress_scenario.get("candidate_p1f_assertion_ids", []):
        errors.append("P1F-PHR-004 must include P1F-INGRESS-01.")
    if not {"F01-01.a01", "F01-05.a01", "F01-05.a04"}.issubset(set(ingress_scenario.get("source_f01_action_ids", []))):
        errors.append("P1F-PHR-004 must trace the F01 ingress/extraction/proposal actions.")
    holds.append("F01 V0.5 InboundEvent/ChatMessageAccepted/source_event_id/source_span are candidate ingress/provenance only, not an approved durable narrative ReadPort.")
    holds.append("F01 V0.6 findings F01-A07/A08/A11/A13/A21/A22 remain OPEN; in particular anonymous session TTL/log minimization/deletion linkage is unresolved.")
    holds.append("M00 DEV04 event payload must carry only minimal refs/versions; health plaintext, report originals and complete dialogue are prohibited.")

    # Candidate mapping must not add a new persistent business model.
    forbidden_models = {"PersonalMemory", "PatientMemory", "PersonalRetrievalReceipt", "EvidenceBundle", "EvidenceClaim", "EvidenceBrief"}
    models = set(d["contract_manifest"].get("models", []))
    if forbidden_models.intersection(models):
        errors.append("A forbidden parallel personal-memory/evidence model appeared in SingleSource.")
    if crosswalk.get("policy", {}).get("no_new_authoritative_fact_store") is not True:
        errors.append("Crosswalk must prohibit a second authoritative fact store.")
    if crosswalk.get("policy", {}).get("real_user_testing") is not False:
        errors.append("P1-F must remain synthetic-only.")
    checks.extend([
        f"{len(scenarios)} unique candidate scenarios",
        f"{len(candidate_assertions)} candidate P1-F assertions isolated from the 25 global P0 assertions",
        "all scenarios synthetic-only, oracle-isolated, and NOT_RUN",
        "all M04 source IDs and existing M17 P0 assertion references resolve",
        "AUTH03/M16/M04/M17 approval gates preserved",
        "M02/M03 ownership and missing-reason conflicts explicitly detected",
        "M16 Request/PathQuery field-name contract checked",
        "no parallel persistent personal-memory/evidence model introduced"
    ])

    status = "STATIC_ASSET_INVALID" if errors else "STATIC_ASSET_VALID_WITH_RUNTIME_GATES_OPEN"
    return {"status": status, "errors": errors, "holds": holds, "checks": checks}


def main() -> int:
    try:
        result = validate()
    except Exception as exc:  # report missing/malformed input as a static failure
        print("P1-F STATIC VALIDATION: STATIC_ASSET_INVALID")
        print(f"ERROR: {type(exc).__name__}: {exc}")
        return 1

    print(f"P1-F STATIC VALIDATION: {result['status']}")
    for item in result["checks"]:
        print(f"[CHECK] {item}")
    for item in result["holds"]:
        print(f"[HOLD] {item}")
    for item in result["errors"]:
        print(f"[ERROR] {item}")
    return 1 if result["errors"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
