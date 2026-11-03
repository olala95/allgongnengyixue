#!/usr/bin/env python3
"""Read-only static validator for the candidate SingleSource contract set.

This tool never edits source files, applies migrations, connects to a database,
calls external services, or turns an unapproved decision into PASS.
Python standard library only.
"""
from __future__ import annotations

import argparse
import ast
import json
import re
import sys
import zipfile
from pathlib import Path
from typing import Any
import xml.etree.ElementTree as ET


VALID_STATUSES = {"PASS", "FAIL", "BLOCKED_OWNER", "BLOCKED_CR", "NOT_RUN"}
VALIDATION_VERSION = "0.3.0"

CR033_XLSX = Path(
    "02_架构与跨模块契约/03_CR033_身份字段/"
    "CR-M01-033_跨层字段Crosswalk与合成验收矩阵_V1.0候选版.xlsx"
)
CR032_DOCX = Path(
    "02_架构与跨模块契约/02_CR032_对象归属/"
    "CR-FACT01-032_核心对象唯一归属与投影引用边界裁决提案_V1.1候选修订版.docx"
)
AUTH03_DOCX = Path(
    "03_模块方案/M01_身份与授权/AUTH03_同意策略与授权/"
    "M01-AUTH03_Consent策略与逐请求授权_工程任务书_V1.0.docx"
)
DEV05_DOCX = Path(
    "03_模块方案/M00_工程底座/DEV05_异步任务/"
    "M00-DEV05_工程任务书与验收规格_V1.0.docx"
)
CR033_RECONCILIATION = Path("cr033_reconciliation.json")
M04_RUNTIME_SQL = Path("m04_runtime_extensions.sql")
DEV05_WORKER_SQL = Path("m00_dev05_worker_extensions.sql")

REQUIRED_REGISTRY_FIELDS = {
    "object_name",
    "module_owner",
    "formal_slice",
    "authoritative_write_owner",
    "projection_writer",
    "read_contract_owner",
    "migration_owner",
    "normative_status",
    "approval_status",
}
REQUIRED_CROSSWALK_FIELDS = {
    "field", "owner", "python_type", "sql_or_boundary", "constraint"
}
REQUIRED_RESOLUTION_FIELDS = {
    "disposition", "source_port", "trust_rule", "test_id", "cr_status"
}
EXPECTED_EXACT_OVERLAP = {
    "account_ref",
    "subject_ref",
    "actor_ref",
    "principal_ref",
    "session_ref",
    "asserted_by_actor_ref",
    "recorded_by_actor_ref",
    "submitted_by_actor_ref",
}
M04_RUNTIME_OBJECTS = {
    "TaskPlanVersion": (r"\bTaskPlanVersion\b", r"\bm04_task_plan_versions?\b"),
    "PlanNode/DAG": (r"\bPlanGraphSnapshot\b", r"\bPlanNode\b", r"\bDependencyEdge\b", r"plan_graph_snapshot\s+jsonb"),
    "ActionDecision": (r"\bActionDecision\b", r"\bm04_action_decisions?\b"),
    "ExecutionAttempt": (r"\bExecutionAttempt\b", r"\bm04_execution_attempts?\b"),
    "TaskCheckpoint": (r"\bTaskCheckpoint\b", r"\bm04_task_checkpoints?\b"),
}
WORKER_OBJECTS = {
    "Worker Lease": (r"\bWorkerLease\b", r"\bm00_worker_leases?\b", r"\bworker_lease\b"),
    "Worker DLQ": (
        r"\bWorkerDLQ\b",
        r"\bm00_worker_dead_letters?\b",
        r"\bworker_dlq\b",
    ),
}


def make_finding(
    code: str,
    status: str,
    title: str,
    summary: str,
    evidence: list[str] | None = None,
    action: str | None = None,
) -> dict[str, Any]:
    if status not in VALID_STATUSES:
        raise ValueError("Unsupported finding status: " + status)
    return {
        "code": code,
        "status": status,
        "title": title,
        "summary": summary,
        "evidence": evidence or [],
        "required_action": action,
    }


def aggregate_status(findings: list[dict[str, Any]]) -> str:
    statuses = {item["status"] for item in findings}
    if "FAIL" in statuses:
        return "FAIL"
    if "BLOCKED_CR" in statuses:
        return "BLOCKED_CR"
    if "BLOCKED_OWNER" in statuses:
        return "BLOCKED_OWNER"
    if "NOT_RUN" in statuses:
        return "NOT_RUN"
    return "PASS"


def load_json(path: Path) -> dict[str, Any] | list[Any] | None:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError):
        return None


def read_text(path: Path) -> str | None:
    try:
        return path.read_text(encoding="utf-8")
    except (OSError, UnicodeError):
        return None


def pydantic_class_fields(source: str, class_name: str) -> tuple[set[str], dict[str, str]]:
    """Return annotated field names and annotation text without importing the module."""
    try:
        tree = ast.parse(source)
    except SyntaxError:
        return set(), {}
    for node in tree.body:
        if not isinstance(node, ast.ClassDef) or node.name != class_name:
            continue
        fields: set[str] = set()
        annotations: dict[str, str] = {}
        for statement in node.body:
            if isinstance(statement, ast.AnnAssign) and isinstance(statement.target, ast.Name):
                name = statement.target.id
                fields.add(name)
                try:
                    annotations[name] = ast.unparse(statement.annotation)
                except Exception:
                    annotations[name] = ""
        return fields, annotations
    return set(), {}


def sql_table_body(sql_text: str, table_name: str) -> str | None:
    pattern = re.compile(
        r"CREATE\s+TABLE\s+(?:[A-Za-z_][A-Za-z0-9_]*\.)?"
        + re.escape(table_name)
        + r"\s*\((.*?)\)\s*;",
        re.IGNORECASE | re.DOTALL,
    )
    match = pattern.search(sql_text)
    return match.group(1) if match else None


def _column_index(cell_ref: str) -> int:
    letters = re.match(r"[A-Z]+", cell_ref.upper())
    if not letters:
        return -1
    value = 0
    for char in letters.group(0):
        value = value * 26 + (ord(char) - ord("A") + 1)
    return value - 1


def xlsx_sheet_rows(path: Path) -> list[tuple[str, list[dict[int, str]]]]:
    """Read worksheet cell values using zipfile/XML; no openpyxl dependency."""
    main_ns = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
    rel_ns = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
    package_rel_ns = "http://schemas.openxmlformats.org/package/2006/relationships"

    with zipfile.ZipFile(path, "r") as archive:
        names = set(archive.namelist())
        shared_strings: list[str] = []
        if "xl/sharedStrings.xml" in names:
            shared_root = ET.fromstring(archive.read("xl/sharedStrings.xml"))
            for item in shared_root.findall(f"{{{main_ns}}}si"):
                shared_strings.append(
                    "".join(node.text or "" for node in item.iter(f"{{{main_ns}}}t"))
                )

        workbook_root = ET.fromstring(archive.read("xl/workbook.xml"))
        rel_map: dict[str, str] = {}
        rel_path = "xl/_rels/workbook.xml.rels"
        if rel_path in names:
            rel_root = ET.fromstring(archive.read(rel_path))
            for rel in rel_root.findall(f"{{{package_rel_ns}}}Relationship"):
                rel_map[rel.attrib.get("Id", "")] = rel.attrib.get("Target", "")

        results: list[tuple[str, list[dict[int, str]]]] = []
        for sheet in workbook_root.findall(f".//{{{main_ns}}}sheet"):
            sheet_name = sheet.attrib.get("name", "")
            rel_id = sheet.attrib.get(f"{{{rel_ns}}}id", "")
            target = rel_map.get(rel_id, "")
            if not target:
                continue
            if target.startswith("/"):
                archive_path = target.lstrip("/")
            elif target.startswith("xl/"):
                archive_path = target
            else:
                archive_path = "xl/" + target
            if archive_path not in names:
                continue

            sheet_root = ET.fromstring(archive.read(archive_path))
            rows: list[dict[int, str]] = []
            for row in sheet_root.findall(f".//{{{main_ns}}}row"):
                values: dict[int, str] = {}
                for cell in row.findall(f"{{{main_ns}}}c"):
                    index = _column_index(cell.attrib.get("r", ""))
                    if index < 0:
                        continue
                    cell_type = cell.attrib.get("t", "")
                    value_node = cell.find(f"{{{main_ns}}}v")
                    if cell_type == "inlineStr":
                        value = "".join(
                            node.text or ""
                            for node in cell.iter(f"{{{main_ns}}}t")
                        )
                    elif value_node is None or value_node.text is None:
                        value = ""
                    elif cell_type == "s":
                        try:
                            value = shared_strings[int(value_node.text)]
                        except (ValueError, IndexError):
                            value = ""
                    else:
                        value = value_node.text
                    values[index] = value.strip()
                rows.append(values)
            results.append((sheet_name, rows))
        return results


def xlsx_field_values(path: Path) -> list[str]:
    """Extract the field column from the CR-033 core-field Crosswalk worksheet."""
    for sheet_name, rows in xlsx_sheet_rows(path):
        if "核心字段Crosswalk" not in sheet_name:
            continue
        for row_index, row in enumerate(rows):
            header_column = next(
                (
                    index
                    for index, value in row.items()
                    if value in {"字段", "字段/字段组", "字段名称"}
                ),
                None,
            )
            if header_column is None:
                continue
            values = []
            for data_row in rows[row_index + 1 :]:
                value = data_row.get(header_column, "").strip()
                if value:
                    values.append(value)
            return values
    return []


def docx_text(path: Path) -> str | None:
    """Extract text from a DOCX document using the standard library only."""
    try:
        with zipfile.ZipFile(path, "r") as archive:
            xml = archive.read("word/document.xml")
        root = ET.fromstring(xml)
        namespace = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
        return "".join(node.text or "" for node in root.iter(namespace + "t"))
    except (OSError, KeyError, zipfile.BadZipFile, ET.ParseError):
        return None


def _status_from_manifest(manifest: dict[str, Any], cr_id: str) -> str:
    sources = manifest.get("sources", {})
    if not isinstance(sources, dict):
        return "UNKNOWN"
    value = sources.get(cr_id, "UNKNOWN")
    return str(value).upper()


def check_projection_writer(
    registry: dict[str, Any],
    decision: dict[str, Any] | None = None,
) -> list[dict[str, Any]]:
    findings: list[dict[str, Any]] = []
    objects = registry.get("objects", [])
    if not isinstance(objects, list) or not objects:
        return [make_finding(
            "P0-A01-REGISTRY-SOURCE", "NOT_RUN", "Registry对象清单不可读取",
            "ownership_registry.objects不存在或不是非空数组。",
            action="先恢复有效的Registry JSON，再运行校验。",
        )]
    malformed: list[str] = []
    missing: list[str] = []
    for item in objects:
        if not isinstance(item, dict):
            malformed.append("<non-object-record>")
            continue
        name = str(item.get("object_name", "<unnamed>"))
        absent = REQUIRED_REGISTRY_FIELDS - set(item)
        if absent:
            malformed.append(name + ": missing " + ",".join(sorted(absent)))
        if "projection_writer" not in item:
            missing.append(name)
        elif item["projection_writer"] is not None and (
            not isinstance(item["projection_writer"], str)
            or not item["projection_writer"].strip()
        ):
            malformed.append(name + ": projection_writer must be non-empty string or null")
    if malformed:
        findings.append(make_finding(
            "P0-A01-REGISTRY-SHAPE", "FAIL", "Registry统一字段结构不完整",
            f"{len(malformed)}条记录不符合Registry字段结构。",
            evidence=malformed[:40],
            action="按Registry结构规范修复字段缺失或非法类型；不得推断Owner值。",
        ))
    else:
        findings.append(make_finding(
            "P0-A01-REGISTRY-SHAPE", "PASS", "Registry统一字段结构检查通过",
            f"{len(objects)}条对象记录均包含要求字段，projection_writer类型有效。",
            evidence=["结构PASS只表示键和值类型有效；显式null不构成Owner批准。"],
        ))
    decision_status = str(decision.get("status", "MISSING")).upper() if isinstance(decision, dict) else "MISSING"
    decision_objects = decision.get("objects", []) if isinstance(decision, dict) else []
    unresolved = [
        str(item.get("object_name", "<unnamed>"))
        for item in decision_objects
        if isinstance(item, dict) and str(item.get("approval_status", "")).upper() != "APPROVED"
    ]
    approval_gate = decision.get("approval_gate", []) if isinstance(decision, dict) else []
    signatures = decision.get("owner_signatures", []) if isinstance(decision, dict) else []
    signed_owners: set[str] = set()
    for item in signatures:
        if isinstance(item, str):
            signed_owners.add(item)
        elif isinstance(item, dict):
            owner = item.get("owner") or item.get("owner_role")
            if isinstance(owner, str):
                signed_owners.add(owner)
    missing_signers = [str(owner) for owner in approval_gate if str(owner) not in signed_owners]
    decision_approved = (
        decision_status in {"APPROVED", "APPROVED_WITH_CONDITIONS"}
        and not unresolved and not missing_signers and not missing and not malformed
    )
    if not decision_approved:
        findings.append(make_finding(
            "P0-A01-OWNER-DECISION", "BLOCKED_OWNER", "Projection Writer候选处置尚未获得逐对象Owner批准",
            "显式null只解决Registry结构缺键；不得推断为“无投影写入者”的正式Owner决议。",
            evidence=[
                "决议状态=" + decision_status,
                "待逐对象批准数=" + str(len(unresolved)),
                "待Owner签核=" + (", ".join(missing_signers) if missing_signers else "无"),
                "Registry仍缺键数=" + str(len(missing)),
                "未批准对象=" + ", ".join(unresolved[:40]),
            ],
            action="由M07、M09、M11、M17对象Owner逐条确认，并由M00数据架构Owner签核Registry规则；全部签核后才可把本项改为PASS。",
        ))
    else:
        findings.append(make_finding(
            "P0-A01-OWNER-DECISION", "PASS", "Projection Writer逐对象Owner决议已批准",
            "决议状态、逐对象审批和全部要求的Owner签核均已满足。",
        ))
    return findings


def check_identity_crosswalk(
    crosswalk: dict[str, Any],
    manifest: dict[str, Any],
    cr_fields: list[str] | None,
    reconciliation: dict[str, Any] | None,
) -> list[dict[str, Any]]:
    findings: list[dict[str, Any]] = []
    mappings = crosswalk.get("mappings", [])
    if not isinstance(mappings, list) or not mappings:
        return [make_finding(
            "P0-A02-CROSSWALK-SOURCE", "NOT_RUN", "身份Crosswalk不可读取",
            "identity_field_crosswalk.mappings不存在或为空。",
        )]

    field_names = [
        str(item.get("field", "")).strip()
        for item in mappings
        if isinstance(item, dict)
    ]
    field_set = set(field_names)
    duplicates = sorted({name for name in field_names if field_names.count(name) > 1})
    blank = [index for index, name in enumerate(field_names) if not name]
    malformed = []
    for item in mappings:
        if not isinstance(item, dict):
            malformed.append("<non-object-mapping>")
            continue
        missing = REQUIRED_CROSSWALK_FIELDS - set(item)
        if missing:
            malformed.append(
                str(item.get("field", "<unnamed>")) + ": missing " + ",".join(sorted(missing))
            )
    if duplicates or blank or malformed:
        findings.append(make_finding(
            "P0-A02-CROSSWALK-STRUCTURE", "FAIL", "身份Crosswalk结构存在确定性问题",
            "发现重复字段名、空字段名或基础映射字段缺失。",
            evidence=[
                "duplicates=" + repr(duplicates),
                "blank_indexes=" + repr(blank),
                "malformed=" + repr(malformed[:30]),
            ],
            action="修复Crosswalk结构；不得自动新增数据库列或猜测字段语义。",
        ))
    else:
        findings.append(make_finding(
            "P0-A02-CROSSWALK-STRUCTURE", "PASS", "身份Crosswalk基础结构检查通过",
            f"{len(mappings)}条规范字段映射具有唯一字段名和基础映射信息。",
        ))

    resolution_gaps = []
    for item in mappings:
        if not isinstance(item, dict):
            continue
        missing = REQUIRED_RESOLUTION_FIELDS - set(item)
        if missing:
            resolution_gaps.append(
                str(item.get("field", "<unnamed>")) + ": " + ",".join(sorted(missing))
            )
        if item.get("cr_status") not in {"OPEN_NOT_APPROVED", "APPROVED", "APPROVED_WITH_CONDITIONS"}:
            resolution_gaps.append(
                str(item.get("field", "<unnamed>")) + ": invalid cr_status"
            )
    if resolution_gaps:
        findings.append(make_finding(
            "P0-A02-RESOLUTION-METADATA", "FAIL", "身份字段缺少处置追溯元数据",
            f"{len(resolution_gaps)}条映射未包含完整处置、来源Port、信任规则、测试ID或有效CR状态。",
            evidence=resolution_gaps[:40],
            action="逐字段补齐处置元数据；不得将候选映射自动提升为正式API/DDL。",
        ))
    else:
        findings.append(make_finding(
            "P0-A02-RESOLUTION-METADATA", "PASS", "身份字段处置追溯元数据完整",
            "所有规范字段均具有处置、来源Port、信任规则、测试ID和CR状态。",
        ))

    if cr_fields is None or not isinstance(reconciliation, dict):
        findings.append(make_finding(
            "P0-A02-SOURCE-MATRIX", "NOT_RUN", "CR-033原始矩阵或逐项处置表不可读取",
            "必须同时读取CR-033原始XLSX字段列和cr033_reconciliation.json；不得以字段名重合率代替语义映射。",
            action="恢复原始XLSX和机器可读逐项处置表后重跑。",
        ))
        return findings

    source_rows = reconciliation.get("source_fields", [])
    if not isinstance(source_rows, list):
        source_rows = []
    source_names = [
        str(item.get("source_field", "")).strip()
        for item in source_rows
        if isinstance(item, dict)
    ]
    source_duplicates = sorted({name for name in source_names if source_names.count(name) > 1})
    matrix_set = set(cr_fields)
    reconciliation_set = set(source_names)
    omitted = sorted(matrix_set - reconciliation_set)
    invented = sorted(reconciliation_set - matrix_set)
    bad_targets = []
    bad_empty_dispositions = []
    malformed_rows = []
    for item in source_rows:
        if not isinstance(item, dict):
            malformed_rows.append("<non-object-source-row>")
            continue
        missing = {"source_field", "target_fields", "disposition", "owner", "source_port", "trust_rule", "test_ids", "approval_status"} - set(item)
        if missing:
            malformed_rows.append(
                str(item.get("source_field", "<unnamed>")) + ": missing " + ",".join(sorted(missing))
            )
            continue
        targets = item.get("target_fields")
        if not isinstance(targets, list):
            malformed_rows.append(str(item["source_field"]) + ": target_fields must be an array")
            continue
        for target in targets:
            if target not in field_set:
                bad_targets.append(str(item["source_field"]) + " -> " + str(target))
        if not targets and item.get("disposition") not in {
            "OUT_OF_SCOPE_REFERENCE_ONLY", "LEGACY_PER_TABLE_REVIEW"
        }:
            bad_empty_dispositions.append(str(item["source_field"]) + ": " + str(item.get("disposition")))
    evidence = [
        f"CR-033原始矩阵字段/字段组：{len(cr_fields)}",
        f"逐项处置行：{len(source_names)}",
        f"SingleSource规范字段：{len(field_names)}",
        "未处置源字段：" + ", ".join(omitted),
        "不在原始矩阵中的处置行：" + ", ".join(invented),
        "重复源字段：" + ", ".join(source_duplicates),
        "不存在的目标字段：" + ", ".join(bad_targets),
        "不允许空目标的处置：" + ", ".join(bad_empty_dispositions),
        "结构错误：" + "; ".join(malformed_rows[:20]),
    ]
    structural_failure = bool(
        source_duplicates or omitted or invented or bad_targets
        or bad_empty_dispositions or malformed_rows
        or len(cr_fields) != len(source_names)
    )
    if structural_failure:
        findings.append(make_finding(
            "P0-A02-SOURCE-RECONCILIATION", "FAIL", "CR-033源字段未形成完整且可追溯的逐项处置",
            "原始22项字段/字段组必须逐项落到规范字段、内部映射、范围外或逐表遗留处置；不要求也不允许机械一对一。",
            evidence=evidence,
            action="修复逐项处置表；每个源字段必须且只能出现一次，目标必须存在于规范Crosswalk。",
        ))
    else:
        findings.append(make_finding(
            "P0-A02-SOURCE-RECONCILIATION", "PASS", "CR-033源字段逐项处置完整",
            "原始矩阵字段/字段组均已逐项映射或明确标记为范围外/遗留；未按名称重合率强制一对一。",
            evidence=evidence,
        ))

    cr_status = str(
        reconciliation.get("status", crosswalk.get("cr_status", _status_from_manifest(manifest, "CR-M01-033")))
    ).upper()
    if cr_status not in {"APPROVED", "APPROVED_WITH_CONDITIONS"}:
        findings.append(make_finding(
            "P0-A02-CR-APPROVAL", "BLOCKED_CR", "CR-033逐项技术映射已补齐，正式批准仍未完成",
            "当前Crosswalk包含32个规范字段，CR-033原始矩阵22个字段/字段组已逐项处置；Actor映射、资源Owner命名、遗留数据映射及身份信任规则仍须Owner签核。",
            evidence=evidence + ["CR状态：" + cr_status],
            action="由M01 AUTH01—AUTH04、M02/HFG、M15A及M00相关Owner审核并批准CR-M01-033；批准前不生成生产DDL或身份凭据。",
        ))
    else:
        findings.append(make_finding(
            "P0-A02-CR-APPROVAL", "PASS", "CR-033字段映射已正式批准",
            "逐项处置表与批准状态一致。",
            evidence=evidence,
        ))
    return findings


def check_fact_snapshot(
    registry: dict[str, Any],
    manifest: dict[str, Any],
    decision: dict[str, Any] | None,
) -> list[dict[str, Any]]:
    objects = registry.get("objects", [])
    by_name = {
        str(item.get("object_name", "")).casefold(): item
        for item in objects if isinstance(item, dict)
    }
    required = ["factsnapshot", "factsnapshotitem", "personstatesnapshot", "tasksnapshot"]
    missing = [name for name in required if name not in by_name]
    if missing:
        return [make_finding(
            "P0-A03-OBJECT-BOUNDARY", "FAIL", "Snapshot对象边界登记不完整",
            "FactSnapshot、FactSnapshotItem、PersonStateSnapshot、TaskSnapshot必须分别登记。",
            evidence=["缺失对象：" + ", ".join(missing)],
        )]
    fact = by_name["factsnapshot"]
    item = by_name["factsnapshotitem"]
    person_state = by_name["personstatesnapshot"]
    task = by_name["tasksnapshot"]
    fact_consistent = (
        fact.get("module_owner") == "M02"
        and str(fact.get("formal_slice", "")).startswith("M02-FACT05")
        and fact.get("authoritative_write_owner")
        and fact.get("projection_writer") is None
        and fact.get("normative_status") == "OWNED_CANDIDATE"
    )
    item_consistent = (
        item.get("module_owner") == "M02"
        and str(item.get("formal_slice", "")).startswith("M02-FACT05")
        and item.get("authoritative_write_owner")
        and item.get("projection_writer") is None
        and item.get("normative_status") == "OWNED_CANDIDATE"
    )
    person_state_held = (
        person_state.get("normative_status") == "OWNER_DECISION"
        and person_state.get("formal_slice") is None
        and person_state.get("authoritative_write_owner") is None
        and person_state.get("migration_owner") == "NONE_PENDING_SEPARATE_CR"
    )
    task_consistent = (
        task.get("module_owner") == "M04"
        and str(task.get("formal_slice", "")).startswith("M04_RUNTIME")
        and task.get("normative_status") == "OWNED_CANDIDATE"
    )
    if not (fact_consistent and item_consistent and person_state_held and task_consistent):
        return [make_finding(
            "P0-A03-OBJECT-BOUNDARY", "FAIL", "Snapshot权属或存储边界与候选裁决不一致",
            "FactSnapshot归M02/FACT05候选；PersonStateSnapshot保持未批准且不建表；TaskSnapshot归M04运行时。",
            evidence=[
                "FactSnapshot一致=" + str(fact_consistent),
                "FactSnapshotItem一致=" + str(item_consistent),
                "PersonStateSnapshot保持HOLD=" + str(person_state_held),
                "TaskSnapshot归M04=" + str(task_consistent),
            ],
            action="按CR-032候选裁决修复Registry；不得将PersonStateSnapshot升级为第二病历或新增表。",
        )]
    findings = [make_finding(
        "P0-A03-OBJECT-BOUNDARY", "PASS", "Snapshot对象边界候选映射一致",
        "FactSnapshot/Item归M02-FACT05候选；PersonStateSnapshot没有独立表/API；TaskSnapshot归M04且只保存最小任务上下文。",
        evidence=[
            "FactSnapshot与FactSnapshotItem为用途、范围、版本绑定的不可变读取清单。",
            "PersonStateSnapshot在独立业务用途和字段字典获批前不建表、不建API、不做迁移。",
            "TaskSnapshot不得复制HealthFact正文；恢复时必须重验当前授权和依赖版本。",
        ],
    )]
    cr_status = _status_from_manifest(manifest, "CR-FACT01-032")
    decision_status = str((decision or {}).get("status", "MISSING")).upper()
    if cr_status not in {"APPROVED", "APPROVED_WITH_CONDITIONS"} or decision_status not in {"APPROVED", "APPROVED_WITH_CONDITIONS"}:
        findings.append(make_finding(
            "P0-A03-CR-032", "BLOCKED_CR", "Snapshot技术边界已形成候选裁决，CR-032签核仍待完成",
            "当前技术边界不再存在FactSnapshot与PersonStateSnapshot的相互覆盖；但FACT05 Owner及相关模块尚未正式批准。",
            evidence=[
                "Manifest CR-FACT01-032=" + cr_status,
                "决议文件状态=" + decision_status,
                "FactSnapshot migration/API remains blocked until FACT05 approval.",
            ],
            action="由M02/FACT05、M04及平台架构Owner签核CR-FACT01-032；签核前不生成正式DDL/API/migration。",
        ))
    else:
        findings.append(make_finding(
            "P0-A03-CR-032", "PASS", "CR-032 Snapshot对象权属已批准",
            "批准记录与SingleSource Registry一致。",
        ))
    return findings


def check_m11_required_roles(
    python_source: str,
    schema: dict[str, Any],
    sql_text: str,
    m11_spec: str | None,
    manifest: dict[str, Any],
) -> list[dict[str, Any]]:
    m11_fields, _ = pydantic_class_fields(python_source, "M11DomainSection")
    m17_fields, _ = pydantic_class_fields(python_source, "ReviewWorkItem")
    m08_special_fields, _ = pydantic_class_fields(python_source, "M08SpecialPopulationGate")
    m08_dssi_fields, _ = pydantic_class_fields(python_source, "M08DSSIRule")
    defs = schema.get("$defs", {})
    m11_props = defs.get("M11DomainSection", {}).get("properties", {})
    m17_props = defs.get("ReviewWorkItem", {}).get("properties", {})
    m08_special_props = defs.get("M08SpecialPopulationGate", {}).get("properties", {})
    m08_dssi_props = defs.get("M08DSSIRule", {}).get("properties", {})
    m11_table = sql_table_body(sql_text, "m11_plan_domain_sections") or ""
    m17_table = sql_table_body(sql_text, "m17_review_work_items") or ""
    m11_has = (
        "required_roles" in m11_fields
        or "required_roles" in m11_props
        or bool(re.search(r"\brequired_roles\s+text\s*\[\s*\]", m11_table, re.IGNORECASE))
    )
    m17_has = (
        "required_roles" in m17_fields
        and "required_roles" in m17_props
        and bool(re.search(r"\brequired_roles\s+text\s*\[\s*\]", m17_table, re.IGNORECASE))
    )
    m08_has = (
        "required_roles" in m08_special_fields
        and "required_roles" in m08_dssi_fields
        and "required_roles" in m08_special_props
        and "required_roles" in m08_dssi_props
    )
    spec_has = bool(
        m11_spec
        and "M08" in m11_spec
        and "M17 ReviewWorkItem" in m11_spec
        and "required_roles" in m11_spec
    )
    evidence = [
        "M11DomainSection中required_roles不存在=" + str(not m11_has),
        "M17 ReviewWorkItem三层required_roles完整=" + str(m17_has),
        "M08规则模型提供required_roles=" + str(m08_has),
        "M11/M17规格明确M08来源与M17快照=" + str(spec_has),
    ]
    if m11_has or not m17_has or not m08_has or not spec_has:
        return [make_finding(
            "P0-A04-ROLE-OWNERSHIP", "FAIL", "required_roles唯一语义归属仍不一致",
            "required_roles应由M08适用规则计算，作为版本化结果快照写入M17 ReviewWorkItem；不属于M11DomainSection。",
            evidence=evidence,
            action="检查M08规则输出、M17 ReviewWorkItem和M11章节Schema/SQL；不得在M11增加重复字段。",
        )]
    findings = [make_finding(
        "P0-A04-ROLE-OWNERSHIP", "PASS", "required_roles已统一归属M08规则输出与M17工作项快照",
        "M11不持有required_roles；M08产生所需角色；M17在创建ReviewWorkItem时保存不可变快照并通过tech_verification_receipt_ref追溯M08规则回执。",
        evidence=evidence + [
            "M17工作项关闭不等于专业批准；最终决定仍归M17 ProfessionalReviewDecision。",
            "M08规则版本或回执变化时创建新工作项，不原地改写旧required_roles。",
        ],
    )]
    approval_status = _status_from_manifest(manifest, "P0-A-04-DEC-01")
    if approval_status not in {"APPROVED", "APPROVED_WITH_CONDITIONS"}:
        findings.append(make_finding(
            "P0-A04-OWNER-APPROVAL", "BLOCKED_CR", "A04技术裁决已落实到候选结构，模块Owner签核待完成",
            "M08、M17、M11的技术字段归属已统一，但跨模块责任和回执快照规则仍需Owner签核。",
            evidence=["P0-A-04-DEC-01=" + approval_status],
            action="由M08、M17、M11 Owner共同签核required_roles生成、快照、失效和重建规则。",
        ))
    else:
        findings.append(make_finding(
            "P0-A04-OWNER-APPROVAL", "PASS", "A04 required_roles责任边界已获批准",
            "Owner签核记录存在。",
        ))
    return findings


def check_m11_capability(
    python_source: str,
    schema: dict[str, Any],
    sql_text: str,
    m04_spec: str | None,
    capability_schema: dict[str, Any] | None,
    decision: dict[str, Any] | None,
    manifest: dict[str, Any],
) -> list[dict[str, Any]]:
    _, annotations = pydantic_class_fields(python_source, "M11DomainSection")
    props = schema.get("$defs", {}).get("M11DomainSection", {}).get("properties", {})
    schema_prop = props.get("capability_contract_ref", {})
    table = sql_table_body(sql_text, "m11_plan_domain_sections") or ""
    sql_match = re.search(
        r"\bcapability_contract_ref\s+([A-Za-z0-9_\[\]]+)",
        table,
        re.IGNORECASE,
    )
    py_type = annotations.get("capability_contract_ref", "")
    schema_type = schema_prop.get("type")
    sql_type = sql_match.group(1).lower() if sql_match else None
    scalar_consistent = py_type == "OpaqueValue" and schema_type == "string" and sql_type == "text"
    if not scalar_consistent:
        return [make_finding(
            "P0-A05-CAPABILITY-SHAPE", "FAIL", "M11 Capability引用跨层基数不一致",
            "M11DomainSection应继续只保存一个指向组合根合同的opaque reference。",
            evidence=[
                "Python annotation=" + py_type,
                "JSON Schema type=" + str(schema_type),
                "SQL type=" + str(sql_type),
            ],
        )]
    findings = [make_finding(
        "P0-A05-CAPABILITY-SHAPE", "PASS", "M11单数Capability引用在三层一致",
        "M11DomainSection.capability_contract_ref保持单数opaque reference，不增加多引用字段。",
        evidence=[
            "Python annotation=" + py_type,
            "JSON Schema type=" + str(schema_type),
            "SQL type=" + str(sql_type),
        ],
    )]
    required_schema_keys = {
        "contract_ref", "contract_version", "release_ref", "domain_id",
        "composition_mode", "component_contract_refs", "action_bindings",
        "scope_grants", "manifest_sha256", "approval_status",
    }
    schema_props = (
        capability_schema.get("properties", {})
        if isinstance(capability_schema, dict) else {}
    )
    missing_schema_keys = sorted(required_schema_keys - set(schema_props))
    decision_valid = bool(
        isinstance(decision, dict)
        and decision.get("composition_root_ref")
        and decision.get("component_contract_refs") == ["DOM-MEDINFO", "DOM-CARE"]
        and decision.get("action_binding_policy") == "EXPLICIT_SINGLE_COMPONENT_PER_ACTION"
        and decision.get("scope_combination") == "INTERSECTION_ONLY"
        and decision.get("duplicate_action_policy") == "REJECT_UNLESS_EXPLICIT_CANONICAL_ALIAS"
        and decision.get("no_implicit_action_union") is True
    )
    spec_has = bool(
        m04_spec
        and ("组合CapabilityContract" in m04_spec or "COMPOSITE" in m04_spec)
        and "DOM-MEDINFO" in m04_spec
        and "DOM-CARE" in m04_spec
    )
    if missing_schema_keys or not decision_valid or not spec_has:
        findings.append(make_finding(
            "P0-A05-COMPOSITION-CONTRACT", "FAIL", "组合CapabilityContract候选规格不完整",
            "必须为MEDINFO/CARE双来源定义显式组合根、动作归属、ScopeGrant、版本/hash及冲突拒绝规则。",
            evidence=[
                "缺少Schema属性：" + ", ".join(missing_schema_keys),
                "机器决议结构有效=" + str(decision_valid),
                "M04规格引用组合规则=" + str(spec_has),
            ],
        ))
    else:
        findings.append(make_finding(
            "P0-A05-COMPOSITION-CONTRACT", "PASS", "MEDINFO/CARE组合根CapabilityContract候选规格完整",
            "M11仍引用单一组合根；组件来源、动作归属、ScopeGrant和冲突策略均显式定义。",
            evidence=[
                "DOM-MEDINFO与DOM-CARE只通过显式组合根引用，不在M11拼接两个独立ref。",
                "每个action_ref必须唯一绑定一个component_contract_ref和一个有效ScopeGrant。",
                "有效Scope按交集计算；缺失/冲突/未知Scope均DENY或WAIT_RULE，不取并集。",
                "首期为版本化配置清单，不新增PG持久化表。",
            ],
        ))
    approval_status = _status_from_manifest(manifest, "P0-A-05-DEC-01")
    if approval_status not in {"APPROVED", "APPROVED_WITH_CONDITIONS"}:
        findings.append(make_finding(
            "P0-A05-OWNER-APPROVAL", "BLOCKED_OWNER", "A05组合合同技术形状已定义，Owner批准待完成",
            "组合根是候选技术决策，不代表M11、M04、A02、M08或MEDINFO/CARE Owner已批准能力范围。",
            evidence=["P0-A-05-DEC-01=" + approval_status],
            action="由M04、M11、A02、M08及DOM-MEDINFO/DOM-CARE能力Owner签核组件清单、动作、ScopeGrant、版本和冲突规则。",
        ))
    else:
        findings.append(make_finding(
            "P0-A05-OWNER-APPROVAL", "PASS", "A05组合CapabilityContract已获Owner批准",
            "Owner签核记录存在。",
        ))
    return findings


def check_a02_composition_alignment(
    a02_spec: str | None,
    decision: dict[str, Any] | None,
) -> list[dict[str, Any]]:
    valid_decision = bool(
        isinstance(decision, dict)
        and decision.get("composition_mode") == "COMPOSITE"
        and decision.get("composition_root_ref") == "CAP-MEDICAL-COLLABORATION-COMPOSITE"
        and decision.get("component_contract_refs") == ["DOM-MEDINFO", "DOM-CARE"]
        and decision.get("scope_combination") == "INTERSECTION_ONLY"
        and decision.get("no_implicit_action_union") is True
    )
    spec_aligned = bool(
        a02_spec
        and "COMPOSITE" in a02_spec
        and "domain_capability_composition_decision.json" in a02_spec
        and "domain_capability_contract.schema.json" in a02_spec
        and "M11 Owner必须选择并批准以下一种方式" not in a02_spec
        and "或提交CR，将M11章节契约扩展" not in a02_spec
    )
    if not valid_decision or not spec_aligned:
        return [make_finding(
            "P0-A05-A02-ALIGNMENT", "FAIL", "A02与M11组合Capability裁决仍存在跨文件冲突",
            "A02必须与单数capability_contract_ref指向COMPOSITE组合根的候选决议保持一致，不得重新打开多引用方案。",
            evidence=["机器组合决议有效=" + str(valid_decision), "A02规格已对齐=" + str(spec_aligned)],
            action="同步A02规格、M04/M11规格、独立Schema和组合根决议；未获Owner批准前仍保持WAIT_RULE。",
        )]
    if str(decision.get("status", "")).upper() not in {"APPROVED", "APPROVED_WITH_CONDITIONS"} or not decision.get("owner_signatures"):
        return [make_finding(
            "P0-A05-A02-ALIGNMENT", "BLOCKED_OWNER", "A02与M11已统一为组合根候选，Owner签核仍待完成",
            "跨文件技术选择已一致，但MEDINFO/CARE动作范围、Owner、ScopeGrant和版本仍未获得全部责任Owner批准。",
            evidence=["组合根=" + str(decision.get("composition_root_ref")), "决议状态=" + str(decision.get("status"))],
            action="由M04、M11、A02、M08、DOM-MEDINFO和DOM-CARE Owner完成同一版本的签核。",
        )]
    return [make_finding("P0-A05-A02-ALIGNMENT", "PASS", "A02/M04/M11组合Capability契约已对齐并批准", "单数M11引用、COMPOSITE组合根和A02能力映射使用同一批准版本。")]


def _contains_any(patterns: tuple[str, ...], text: str) -> bool:
    return any(re.search(pattern, text, re.IGNORECASE) for pattern in patterns)


def check_m04_runtime_objects(
    registry: dict[str, Any], python_source: str, schema: dict[str, Any],
    sql_text: str, runtime_sql: str | None, m04_spec: str | None,
    manifest: dict[str, Any],
) -> list[dict[str, Any]]:
    runtime_sql = runtime_sql or ""
    evidence_text = "\n".join([json.dumps(registry,ensure_ascii=False),python_source,json.dumps(schema,ensure_ascii=False),sql_text,runtime_sql])
    missing=[name for name,patterns in M04_RUNTIME_OBJECTS.items() if not _contains_any(patterns,evidence_text)]
    sources=manifest.get("sources",{})
    cr_status=str(sources.get("M04-CR-06","UNKNOWN")).upper() if isinstance(sources,dict) else "UNKNOWN"
    spec_mentions=[name for name,patterns in M04_RUNTIME_OBJECTS.items() if m04_spec and _contains_any(patterns+((r"Checkpoint",) if name=="TaskCheckpoint" else ()),m04_spec)]
    findings=[]
    if missing:
        findings.append(make_finding("P0-A06-PERSISTENCE-MAPPING","FAIL","M04运行对象仍缺少持久化映射",
            "M04五类运行对象必须在Registry、持久化扩展SQL和M04规格之间形成可追溯映射。",
            evidence=["未定位对象："+", ".join(missing),"M04规格明确对象："+", ".join(spec_mentions)],
            action="修复M04-CR-06候选对象矩阵和扩展SQL；不得把M00 Worker表当作M04业务对象。"))
    else:
        findings.append(make_finding("P0-A06-PERSISTENCE-MAPPING","PASS","M04运行时对象已形成候选存储与Port映射",
            "TaskPlanVersion、PlanGraphSnapshot、ActionDecision、ExecutionAttempt、TaskCheckpoint均已进入Registry及M04候选扩展SQL。",
            evidence=["AgentTask继续使用既有m04_tasks；GoalContract作为TaskPlanVersion内版本化快照。",
                "PlanNode与DependencyEdge包含在不可变PlanGraphSnapshot JSONB中，不另建表。",
                "ExecutionAttempt以attempt_ref/event_seq/event_kind形成不可变事件流；工具调用幂等仍由m04_tool_invocations管理。",
                "TaskCheckpoint正文归M04；M00 Worker Lease仅保存checkpoint_ref/version指针。"]))
    attempt=sql_table_body(runtime_sql,"m04_execution_attempts") or ""
    attempt_ok=bool(re.search(r"\bevent_seq\s+bigint\s+NOT NULL",attempt,re.I)
        and re.search(r"\bevent_kind\s+text\s+NOT NULL",attempt,re.I)
        and "attempt_state" not in attempt and "completed_at" not in attempt
        and "RECONCILED_NOT_EXECUTED" in attempt
        and "CREATE FUNCTION fm_v14.m04_attempt_event_guard()" in runtime_sql
        and "CREATE TRIGGER m04_execution_attempts_state_guard" in runtime_sql
        and "CREATE TRIGGER m04_execution_attempts_immutable" in runtime_sql
        and "IF FOUND THEN" in runtime_sql)
    findings.append(make_finding("P0-A06-ATTEMPT-EVENT-MODEL","PASS" if attempt_ok else "FAIL",
        "ExecutionAttempt状态事件流与追加式约束一致" if attempt_ok else "ExecutionAttempt追加式存储与状态生命周期不一致",
        "STARTED/WAITING/UNKNOWN/终态以新事件记录，旧事件不可更新；UNKNOWN必须对账。" if attempt_ok else "禁止在append_only表中UPDATE STARTED为终态；必须以attempt_ref/event_seq/event_kind追加事件并强制UNKNOWN回执对账。",
        action=None if attempt_ok else "采用不可变ExecutionAttempt事件流，首事件STARTED，状态变化追加新事件，UNKNOWN只允许经M05回执对账解决。"))
    cp=sql_table_body(runtime_sql,"m04_task_checkpoints") or ""
    cp_ok=bool("worker_work_id uuid" in cp and "worker_lease_ref" not in cp
        and "CHECK((worker_work_id IS NULL AND lease_fencing_token IS NULL) OR (worker_work_id IS NOT NULL AND lease_fencing_token>0))" in runtime_sql)
    findings.append(make_finding("P0-A06-CHECKPOINT-LEASE-PAIR","PASS" if cp_ok else "FAIL",
        "TaskCheckpoint与M00 WorkerLease引用基数一致" if cp_ok else "TaskCheckpoint与WorkerLease引用字段不一致",
        "M04以M00 work_id作为Worker引用，Fast Path两字段均空，Worker路径两字段均有值。" if cp_ok else "M00 WorkerLease主键是work_id；Fast Path不能被强制要求持有Worker fencing token。",
        action=None if cp_ok else "统一为worker_work_id；Fast Path两字段均空，DEV05 Worker路径两字段均有值并由LeaseGuard核验。"))
    if cr_status not in {"APPROVED","APPROVED_WITH_CONDITIONS"}:
        findings.append(make_finding("P0-A06-CR","BLOCKED_CR","M04-CR-06候选存储边界尚未获Owner批准",
            "技术映射已补齐，但M04/M00 Owner签核及DEV03/DEV04/DEC-03/04前置门禁仍未完成。",
            evidence=["Manifest M04-CR-06="+cr_status],
            action="由M04与M00 Owner签核对象矩阵、Port、CAS、fencing、恢复、migration_owner和40项验收前置。"))
    else:
        findings.append(make_finding("P0-A06-CR","PASS","M04-CR-06已获批准","M04运行时持久化边界有正式Owner/CR签核。"))
    return findings


def check_worker_objects(
    registry: dict[str, Any], python_source: str, schema: dict[str, Any],
    sql_text: str, worker_sql: str | None, dev05_text: str | None,
    manifest: dict[str, Any],
) -> list[dict[str, Any]]:
    worker_sql=worker_sql or ""
    evidence_text="\n".join([json.dumps(registry,ensure_ascii=False),python_source,json.dumps(schema,ensure_ascii=False),sql_text,worker_sql])
    missing=[name for name,patterns in WORKER_OBJECTS.items() if not _contains_any(patterns,evidence_text)]
    sources=manifest.get("sources",{})
    cr_status=str(sources.get("M00-DEV05-ADR-01","UNKNOWN")).upper() if isinstance(sources,dict) else "UNKNOWN"
    source_mentions=[name for name,patterns in WORKER_OBJECTS.items() if dev05_text and _contains_any(patterns,dev05_text)]
    findings=[]
    if missing:
        findings.append(make_finding("P0-A07-WORKER-REGISTRY","FAIL","DEV05 Worker对象仍缺少Owner/DDL映射",
            "WorkerLease和WorkerDLQ必须进入M00 Registry及独立候选扩展SQL。",
            evidence=["未定位对象："+", ".join(missing),"DEV05原始规格中提及："+", ".join(source_mentions)],
            action="补齐M00 Worker Lease/Worker DLQ的Owner、Port、Schema和租约状态边界。"))
    else:
        findings.append(make_finding("P0-A07-WORKER-REGISTRY","PASS","DEV05 Worker对象已进入M00候选Owner注册",
            "m00_worker_leases与m00_worker_dead_letters已注册；未创建m00_task_checkpoints或m00_execution_attempts。",
            evidence=["Worker Lease的work_id与M04 task_id分离。","Worker DLQ与DEV04 Event Delivery DLQ分离。","M00只持有TaskCheckpoint引用，不拥有Checkpoint正文。"]))
    lease=sql_table_body(worker_sql,"m00_worker_leases") or ""
    guard_ok=bool("heartbeat_at IS NULL" in lease and "retry_at IS NULL" in lease
        and "NEW.heartbeat_at:=NULL" in worker_sql and "NEW.retry_at:=NULL" in worker_sql
        and "NEW.state_version<>OLD.state_version+1" in worker_sql
        and "NEW.fencing_token<>OLD.fencing_token+1" in worker_sql
        and "clock_timestamp()" in worker_sql and "FORCE ROW LEVEL SECURITY" in worker_sql
        and "ctx_tenant()" in worker_sql)
    findings.append(make_finding("P0-A07-WORKER-STATE-GUARD","PASS" if guard_ok else "FAIL",
        "WorkerLease状态、CAS、fencing与租户隔离候选守卫齐备" if guard_ok else "WorkerLease租约状态/时间戳守卫不完整",
        "租约释放会清空heartbeat/retry元数据；Claim递增fencing与attempt；RLS按tenant隔离。" if guard_ok else "非LEASED状态必须清空heartbeat/lease字段，retry_at仅允许RETRY_WAIT；Claim必须递增fencing_token与claim_attempt并使用CAS。",
        action=None if guard_ok else "补齐Lease状态约束、数据库时钟、CAS、fencing和租户RLS后再验收Worker恢复。"))
    if cr_status not in {"APPROVED","APPROVED_WITH_CONDITIONS"}:
        findings.append(make_finding("P0-A07-CR","BLOCKED_CR","DEV05 Worker对象技术映射已补齐，M00审批门禁仍未通过",
            "M00-DEV05-ADR-01为候选决议；DEC-03/04、DEV03/04 PG16和M04-CR-06仍是前置阻断。",
            evidence=["Manifest M00-DEV05-ADR-01="+cr_status],
            action="由M00 Owner签核租约参数、WorkAvailable事件、Worker权限、DLQ重放与40项验收；前置门禁未过不得执行扩展DDL。"))
    else:
        findings.append(make_finding("P0-A07-CR","PASS","DEV05 Worker对象注册已获批准","M00 Owner审批记录存在。"))
    return findings


def check_consent_compatibility(
    manifest: dict[str, Any],
    sql_text: str,
    approval: dict[str, Any],
    auth03_text: str | None,
    decision: dict[str, Any] | None,
) -> list[dict[str, Any]]:
    consent_exists = bool(sql_table_body(sql_text, "m01_consents"))
    grants_exists = bool(sql_table_body(sql_text, "m01_subject_grants"))
    create_present = bool(re.search(r"CREATE\s+TABLE\s+(?:fm_v14\.)?m01_consents\b", sql_text, re.IGNORECASE))
    fail_closed_guard = bool(re.search(
        r"CREATE\s+FUNCTION\s+fm_v14\.has_scope[\s\S]{0,500}?SELECT\s+false[\s\S]{0,200}?\$\$;",
        sql_text,
        re.IGNORECASE,
    ))
    sources = manifest.get("sources", {})
    compat_status = str(sources.get("M01-AUTH03-COMPAT-01", "UNKNOWN")).upper() if isinstance(sources, dict) else "UNKNOWN"
    decision_status = str((decision or {}).get("status", "MISSING")).upper()
    create_allowed = bool((decision or {}).get("executable_create_allowed", True))
    legacy_tables = (decision or {}).get("legacy_tables", [])
    legacy_required = bool(
        auth03_text
        and "Slice0" in auth03_text
        and "m01_consents" in auth03_text
        and "m01_subject_grants" in auth03_text
    )
    findings = []
    if create_present or consent_exists:
        findings.append(make_finding(
            "P0-A08-CONSENT-DDL", "FAIL", "Consent候选SQL仍定义物理主表",
            "AUTH03明确要求旧库兼容CR批准前不得定义可执行Consent CREATE；当前SQL仍创建m01_consents。",
            evidence=[
                "CREATE TABLE m01_consents=" + str(create_present),
                "解析到m01_consents表=" + str(consent_exists),
                "m01_subject_grants表=" + str(grants_exists),
            ],
            action="从通用候选DDL移除Consent物理表和依赖；保留逻辑Owner登记，等待真实Slice0只读基线和兼容CR。",
        ))
    elif not fail_closed_guard or create_allowed:
        findings.append(make_finding(
            "P0-A08-CONSENT-DENY-GATE", "FAIL", "Consent物理表已移除，但敏感访问DENY门禁不完整",
            "兼容CR未批准时，has_scope必须fail-closed，且决议必须明确禁止执行CREATE。",
            evidence=["has_scope fail-closed=" + str(fail_closed_guard), "executable_create_allowed=" + str(create_allowed)],
        ))
    else:
        findings.append(make_finding(
            "P0-A08-CONSENT-DENY-GATE", "PASS", "Consent兼容CR前的物理DDL和访问门禁已安全隔离",
            "core_contracts.sql不再创建m01_consents；has_scope恒DENY；Consent逻辑对象保留在Registry，物理存储等待基线裁决。",
            evidence=[
                "AUTH03原始规格要求Slice0盘点=" + str(legacy_required),
                "候选旧表名称=" + ", ".join(legacy_tables),
                "m01_subject_grants未被重新创建=" + str(not grants_exists),
            ],
        ))
    if decision_status != "APPROVED" or compat_status not in {"APPROVED", "APPROVED_WITH_CONDITIONS"}:
        findings.append(make_finding(
            "P0-A08-CONSENT-CR", "BLOCKED_CR", "Consent兼容路线正确保持HOLD，真实旧库基线仍未取得",
            "未获得真实Slice0表结构、数据行数、约束、索引、触发器、RLS、Alembic heads和历史Grant语义；现在不能选择增量扩展、v2兼容层或新建路线。",
            evidence=[
                "Manifest M01-AUTH03-COMPAT-01=" + compat_status,
                "决议状态=" + decision_status,
                "旧表基线证据=" + str((decision or {}).get("legacy_baseline_evidence", "MISSING")),
            ],
            action="在获授权环境只读盘点m01_consents/m01_subject_grants与migration heads；完成兼容CR和回滚设计后再定义唯一物理DDL。",
        ))
    else:
        findings.append(make_finding("P0-A08-CONSENT-CR", "PASS", "Consent兼容CR已批准", "批准的兼容路线与物理DDL已对齐。"))
    if approval.get("production_usable") is not False:
        findings.append(make_finding(
            "P0-A08-SYNTHETIC-GATE", "FAIL", "合成开发门禁存在生产可用性风险",
            "synthetic_dev_gate_approvals.production_usable必须明确为false。",
            evidence=["production_usable=" + repr(approval.get("production_usable"))],
        ))
    else:
        findings.append(make_finding(
            "P0-A08-SYNTHETIC-GATE", "PASS", "合成开发门禁未声明生产可用",
            "production_usable=false。",
        ))
    return findings


def check_m16_retrieval_entry(
    manifest: dict[str, Any],
    readme: str | None,
    old_sql: str | None,
    new_sql: str | None,
    m16_decision_path: Path,
) -> list[dict[str, Any]]:
    files = manifest.get("files", [])
    manifest_paths = {
        str(item.get("path", ""))
        for item in files
        if isinstance(item, dict)
    }
    old_listed = "retrieval_extensions.sql" in manifest_paths
    new_listed = "m16_retrieval_extensions.sql" in manifest_paths
    legacy_disabled = bool(
        old_sql
        and "LEGACY_DISABLED" in old_sql
        and "RAISE EXCEPTION" in old_sql
        and not re.search(r"(?:ALTER|CREATE)\s+TABLE[\s\S]{0,120}m16_knowledge_chunks", old_sql, re.IGNORECASE)
    )
    canonical_candidate = bool(
        new_sql
        and "m16_kb_canonical_chunks" in new_sql
        and "m16_chunk_embeddings" in new_sql
        and "m16_embedding_profiles" in new_sql
        and "paradedb" in new_sql.lower()
    )
    decision = load_json(m16_decision_path)
    readme_consistent = bool(
        readme
        and "m16_retrieval_extensions.sql是唯一Canonical候选" in readme
        and "retrieval_extensions.sql已硬停止并保留审计" in readme
        and "execution_allowed=false" in readme
    )
    decision_shape = bool(
        isinstance(decision, dict)
        and decision.get("canonical_entry") == "m16_retrieval_extensions.sql"
        and decision.get("legacy_disposition") == "RETAIN_DISABLED_NO_EXECUTION"
        and decision.get("execution_allowed") is False
        and decision.get("owner_signatures") == []
        and readme_consistent
    )
    approved_decision = bool(
        isinstance(decision, dict)
        and str(decision.get("status", "")).upper() in {"APPROVED", "APPROVED_WITH_CONDITIONS"}
        and decision.get("canonical_entry")
        and decision.get("legacy_disposition")
        and decision.get("owner_signatures")
    )
    evidence = [
        "Manifest同时登记新旧脚本=" + str(old_listed and new_listed),
        "旧脚本已改为硬停止Legacy=" + str(legacy_disabled),
        "新脚本对齐M16 canonical chunk/embedding profile=" + str(canonical_candidate),
        "机器决议结构及README一致=" + str(decision_shape),
        "README候选入口描述一致=" + str(readme_consistent),
        "Owner决议已批准=" + str(approved_decision),
    ]
    if not old_listed or not new_listed or not old_sql or not new_sql:
        return [make_finding(
            "P0-A09-M16-SOURCE", "NOT_RUN", "M16检索扩展脚本证据不完整",
            "Manifest或扩展脚本缺失，无法确定唯一入口。",
            evidence=evidence,
        )]
    if not legacy_disabled:
        return [make_finding(
            "P0-A09-M16-LEGACY-GATE", "FAIL", "Legacy检索扩展脚本尚未被硬禁用",
            "旧脚本不得继续指向m16_knowledge_chunks或允许误执行。",
            evidence=evidence,
            action="将旧脚本改为仅抛出LEGACY_DISABLED异常；不删除历史文件以保留审计。",
        )]
    if not canonical_candidate or not decision_shape:
        return [make_finding(
            "P0-A09-M16-DECISION-SHAPE", "FAIL", "M16 Canonical候选入口或机器决议不完整",
            "新脚本必须绑定m16_kb_canonical_chunks，并明确扩展、模型、维度、tokenizer及验收门禁。",
            evidence=evidence,
        )]
    if approved_decision:
        return [make_finding(
            "P0-A09-M16-ENTRY", "PASS", "M16检索扩展唯一入口已获批准",
            "Canonical入口及Legacy处置均有Owner签核记录。",
            evidence=evidence,
        )]
    return [make_finding(
        "P0-A09-M16-ENTRY", "BLOCKED_OWNER", "M16技术入口已明确，Owner签核和扩展验收仍待完成",
        "m16_retrieval_extensions.sql是唯一Canonical候选；retrieval_extensions.sql保留为硬停止Legacy。新入口不得执行，直到M16/M00 Owner批准固定版本、tokenizer、模型profile和PG16验收。",
        evidence=evidence,
        action="由M16与M00数据库Owner签核唯一入口、扩展版本/namespace、中文分词、HNSW/BM25、RLS、召回/性能测试及回滚方案。",
    )]


class ContractCrosswalkValidator:
    def __init__(self, contract_dir: Path):
        self.contract_dir = contract_dir.resolve()
        self.module_dir = self.contract_dir.parent
        self.repo_root = self.contract_dir.parents[2]
        self.workspace_dir = self.repo_root / "04_方案编写工作区"
        self.p0_dir = (
            self.workspace_dir
            / "20261103_研究成果转化与全架构升级"
            / "P0详细设计与验收"
        )
        self.findings: list[dict[str, Any]] = []

    def run(self) -> dict[str, Any]:
        manifest = load_json(self.contract_dir / "contract_manifest.json")
        registry = load_json(self.contract_dir / "ownership_registry.json")
        crosswalk = load_json(self.contract_dir / "identity_field_crosswalk.json")
        reconciliation = load_json(self.contract_dir / CR033_RECONCILIATION)
        schema = load_json(self.contract_dir / "core_contracts.schema.json")
        capability_schema = load_json(self.contract_dir / "domain_capability_contract.schema.json")
        approval = load_json(self.contract_dir / "synthetic_dev_gate_approvals.json")

        projection_decision = load_json(self.contract_dir / "projection_writer_decision.json")
        cr032_decision = load_json(self.contract_dir / "cr032_object_ownership_decision.json")
        capability_decision = load_json(self.contract_dir / "domain_capability_composition_decision.json")
        consent_decision = load_json(self.contract_dir / "consent_compatibility_decision.json")

        python_source = read_text(self.contract_dir / "core_schemas.py")
        sql_text = read_text(self.contract_dir / "core_contracts.sql")
        runtime_sql = read_text(self.contract_dir / M04_RUNTIME_SQL)
        worker_sql = read_text(self.contract_dir / DEV05_WORKER_SQL)
        readme = read_text(self.contract_dir / "README_契约使用与隔离运行.md")
        old_retrieval = read_text(self.contract_dir / "retrieval_extensions.sql")
        new_retrieval = read_text(self.contract_dir / "m16_retrieval_extensions.sql")

        m11_spec = read_text(
            self.module_dir / "08_M11正式健康计划版本与M17专业审核双侧闭环工程规格_V1.0候选版.md"
        )
        m04_spec = read_text(
            self.module_dir / "03_M04复杂度三级路由与核心自主运行PEV架构设计_V1.2候选版.md"
        )
        a02_spec = read_text(
            self.repo_root / "03_模块方案/M04_动态决策与领域能力/04_A02动态领域能力与共享循证能力架构补充规格_V0.2.md"
        )
        audit_report = read_text(self.p0_dir / "05_P0-A_main分支深度审查与差距裁决报告_V1.0.md")

        if not isinstance(manifest, dict):
            self.findings.append(make_finding(
                "SOURCE-MANIFEST", "NOT_RUN", "Contract Manifest不可读取",
                "contract_manifest.json缺失或不是有效JSON。",
            ))
        if not isinstance(registry, dict):
            self.findings.append(make_finding(
                "SOURCE-REGISTRY", "NOT_RUN", "Ownership Registry不可读取",
                "ownership_registry.json缺失或不是有效JSON。",
            ))
        if not isinstance(crosswalk, dict):
            self.findings.append(make_finding(
                "SOURCE-CROSSWALK", "NOT_RUN", "Identity Crosswalk不可读取",
                "identity_field_crosswalk.json缺失或不是有效JSON。",
            ))
        if not isinstance(schema, dict):
            self.findings.append(make_finding(
                "SOURCE-JSON-SCHEMA", "NOT_RUN", "JSON Schema不可读取",
                "core_contracts.schema.json缺失或不是有效JSON。",
            ))
        if python_source is None or sql_text is None:
            self.findings.append(make_finding(
                "SOURCE-CODE-SQL", "NOT_RUN", "Python/SQL契约源不可读取",
                "core_schemas.py或core_contracts.sql缺失。",
            ))

        if isinstance(registry, dict):
            self.findings.extend(check_projection_writer(registry, projection_decision))
        if isinstance(crosswalk, dict) and isinstance(manifest, dict):
            matrix_path = self.repo_root / CR033_XLSX
            cr_fields = None
            try:
                if matrix_path.is_file():
                    cr_fields = xlsx_field_values(matrix_path)
            except (OSError, zipfile.BadZipFile, ET.ParseError, KeyError):
                cr_fields = None
            if cr_fields == []:
                cr_fields = None
            self.findings.extend(
                check_identity_crosswalk(crosswalk, manifest, cr_fields, reconciliation)
            )
        if isinstance(registry, dict) and isinstance(manifest, dict):
            self.findings.extend(
                check_fact_snapshot(registry, manifest, cr032_decision)
            )
        if (
            python_source is not None
            and isinstance(schema, dict)
            and sql_text is not None
            and isinstance(manifest, dict)
        ):
            self.findings.extend(
                check_m11_required_roles(python_source, schema, sql_text, m11_spec, manifest)
            )
            self.findings.extend(
                check_m11_capability(
                    python_source, schema, sql_text, m04_spec,
                    capability_schema, capability_decision, manifest
                )
            )
            self.findings.extend(check_a02_composition_alignment(a02_spec, capability_decision))
        if (
            isinstance(registry, dict)
            and python_source is not None
            and isinstance(schema, dict)
            and sql_text is not None
            and isinstance(manifest, dict)
        ):
            self.findings.extend(
                check_m04_runtime_objects(
                    registry, python_source, schema, sql_text, runtime_sql, m04_spec, manifest
                )
            )
            dev05_text = docx_text(self.repo_root / DEV05_DOCX)
            self.findings.extend(
                check_worker_objects(
                    registry, python_source, schema, sql_text, worker_sql, dev05_text, manifest
                )
            )
        if isinstance(manifest, dict) and sql_text is not None and isinstance(approval, dict):
            auth03_text = docx_text(self.repo_root / AUTH03_DOCX)
            self.findings.extend(
                check_consent_compatibility(
                    manifest, sql_text, approval, auth03_text, consent_decision
                )
            )
        if isinstance(manifest, dict):
            self.findings.extend(
                check_m16_retrieval_entry(
                    manifest,
                    readme,
                    old_retrieval,
                    new_retrieval,
                    self.contract_dir / "m16_retrieval_owner_decision.json",
                )
            )

        self.findings.append(make_finding(
            "RUNTIME-PG16", "NOT_RUN", "PG16隔离运行验收未由静态校验器执行",
            "本工具只读解析文件，不连接数据库、不执行DDL、不验证RLS/权限/并发/迁移或回滚。",
            action="在独立、可丢弃的合成PG16环境按批准的门禁执行，并单独记录命令、退出码和证据。",
        ))
        self.findings.append(make_finding(
            "RUNTIME-LEGACY-DB", "NOT_RUN", "既有数据库兼容性盘点未执行",
            "本工具不连接既有数据库；旧m01_consents/m01_subject_grants/Alembic heads仍需独立只读盘点。",
            action="由M00/M01 Owner在授权环境只读盘点真实Schema和migration heads，不执行迁移。",
        ))
        self.findings.append(make_finding(
            "P0A-STATIC-REMAINDER", "NOT_RUN", "P0-A其余全局Crosswalk验收尚未纳入V0.2",
            "本版本覆盖A01-A09候选技术决议、A01逐对象Owner状态、A02组合根跨文档一致性、M04 Attempt事件流/Checkpoint租约引用和DEV05租约状态守卫；仍未完整检查所有Port/Event字段、分区Owner继承、迁移白名单、全量Schema/DDL双向映射及变更影响分析。",
            evidence=[
                "P0A-13至P0A-28仍需逐项实现或明确由其他验收任务覆盖。",
                "本校验器PASS不能替代完整P0-A关闭条件；BLOCKED_OWNER/BLOCKED_CR/NOT_RUN不得被合并解释为PASS。",
            ],
            action="后续版本补齐Canonical Object/Port/Event Crosswalk、分区策略、迁移白名单和变更影响分析。",
        ))

        summary = {
            status: sum(1 for item in self.findings if item["status"] == status)
            for status in sorted(VALID_STATUSES)
        }
        return {
            "validator": "validate_contract_crosswalk",
            "version": VALIDATION_VERSION,
            "mode": "READ_ONLY_STATIC",
            "contract_version": manifest.get("contract_version") if isinstance(manifest, dict) else None,
            "manifest_status": manifest.get("status") if isinstance(manifest, dict) else None,
            "overall_status": aggregate_status(self.findings),
            "summary": summary,
            "finding_count": len(self.findings),
            "coverage": {
                "implemented_static_items": [
                    "A01", "A02", "A03", "A04", "A05",
                    "M04-CR-06 candidate mapping", "DEV05 worker candidate mapping",
                    "AUTH03 Consent fail-closed compatibility gate", "M16 canonical/legacy entry gate",
                ],
                "not_implemented_or_not_run": [
                    "P0A-13至P0A-28的完整全局验收",
                    "全量Port/Event字段双向Crosswalk",
                    "默认分区Owner/RLS继承",
                    "正式迁移白名单与真实旧库Schema/Alembic heads兼容",
                    "PG16权限、并发、恢复、迁移和回滚运行验收",
                    "跨文件变更影响分析",
                ],
            },
            "findings": self.findings,
            "safety": {
                "writes_files": False,
                "executes_sql": False,
                "connects_database": False,
                "calls_external_services": False,
                "auto_repairs_contracts": False,
            },
        }




def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Read-only SingleSource contract crosswalk validator."
    )
    parser.add_argument(
        "--contract-dir",
        type=Path,
        default=Path(__file__).resolve().parent,
        help="SingleSource directory (defaults to the directory containing this script).",
    )
    parser.add_argument(
        "--format",
        choices=("text", "json"),
        default="text",
        help="Output format.",
    )
    args = parser.parse_args(argv)
    report = ContractCrosswalkValidator(args.contract_dir).run()

    if args.format == "json":
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print("SingleSource Contract Crosswalk Validator " + report["version"])
        print("Mode: " + report["mode"])
        print("Overall: " + report["overall_status"])
        print("Findings: " + str(report["finding_count"]))
        print("Summary: " + json.dumps(report["summary"], ensure_ascii=False, sort_keys=True))
        for item in report["findings"]:
            print()
            print("[" + item["status"] + "] " + item["code"] + " — " + item["title"])
            print(item["summary"])
            for evidence in item["evidence"]:
                print("  - " + evidence)
            if item["required_action"]:
                print("  Action: " + item["required_action"])

    if report["overall_status"] == "PASS":
        return 0
    if report["overall_status"] == "FAIL":
        return 1
    if report["overall_status"] in {"BLOCKED_OWNER", "BLOCKED_CR"}:
        return 2
    return 3


if __name__ == "__main__":
    raise SystemExit(main())
