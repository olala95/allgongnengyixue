"""Read-only AST audit of Pydantic model fields against JSON Schema and candidate Crosswalk."""
from __future__ import annotations

import ast
import json
import sys
from pathlib import Path
from typing import Any

CONTRACTS = Path(__file__).resolve().parent
REPO_ROOT = Path(__file__).resolve().parents[3]


def _base_name(node: ast.expr) -> str:
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute):
        return node.attr
    if isinstance(node, ast.Subscript):
        return _base_name(node.value)
    return ""


def _collect_classes(paths: list[Path]) -> dict[str, ast.ClassDef]:
    classes: dict[str, ast.ClassDef] = {}
    duplicates: set[str] = set()
    for path in paths:
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        for node in tree.body:
            if not isinstance(node, ast.ClassDef):
                continue
            if node.name in classes:
                duplicates.add(node.name)
            classes[node.name] = node
    if duplicates:
        raise ValueError("Duplicate Python class definitions: " + ", ".join(sorted(duplicates)))
    return classes


def _own_model_fields(node: ast.ClassDef) -> set[str]:
    fields: set[str] = set()
    for statement in node.body:
        if isinstance(statement, ast.AnnAssign) and isinstance(statement.target, ast.Name):
            name = statement.target.id
            annotation = ast.unparse(statement.annotation)
            if name != "model_config" and "ClassVar" not in annotation:
                fields.add(name)
    return fields


def _resolved_model_fields(
    class_name: str,
    classes: dict[str, ast.ClassDef],
    memo: dict[str, set[str]],
    visiting: set[str] | None = None,
) -> set[str]:
    if class_name in memo:
        return memo[class_name]
    visiting = set() if visiting is None else visiting
    if class_name in visiting:
        raise ValueError("Python model inheritance cycle at " + class_name)
    node = classes.get(class_name)
    if node is None:
        return set()
    visiting.add(class_name)
    result = _own_model_fields(node)
    for base in node.bases:
        base_name = _base_name(base)
        if base_name in classes:
            result |= _resolved_model_fields(base_name, classes, memo, visiting)
    visiting.remove(class_name)
    memo[class_name] = result
    return result


def audit_contracts(root: Path = REPO_ROOT) -> dict[str, Any]:
    contracts = root / "04_方案编写工作区/20261102_架构优化升级与模块补齐/00_统一代码契约_SingleSource"
    manifest = json.loads((contracts / "contract_manifest.json").read_text(encoding="utf-8"))
    schema = json.loads((contracts / "core_contracts.schema.json").read_text(encoding="utf-8"))
    crosswalk = json.loads((contracts / "p0a_global_contract_crosswalk.json").read_text(encoding="utf-8"))
    event_schema_path = (
        root / "03_模块方案/M00_工程底座/DEV04_可靠事件/"
        "M00-DEV04_可靠事件系统_Codex正式开发包_V1.0/03_CONTRACTS/event-envelope.schema.json"
    )
    event_schema = json.loads(event_schema_path.read_text(encoding="utf-8"))
    classes = _collect_classes([contracts / "core_schemas.py", contracts / "deep_patch_models.py"])
    memo: dict[str, set[str]] = {}
    errors: list[str] = []
    aligned_models = 0
    aligned_fields = 0
    model_names = set(manifest["models"])
    definitions = schema.get("$defs", {})

    if model_names != set(definitions):
        errors.append("Manifest model names and JSON Schema $defs differ.")

    for model_name in sorted(model_names):
        if model_name not in classes:
            errors.append(f"{model_name}: Python class is missing.")
            continue
        python_fields = _resolved_model_fields(model_name, classes, memo)
        schema_fields = set(definitions.get(model_name, {}).get("properties", {}))
        missing_schema = sorted(python_fields - schema_fields)
        missing_python = sorted(schema_fields - python_fields)
        if missing_schema or missing_python:
            errors.append(
                f"{model_name}: python_only={missing_schema}; schema_only={missing_python}"
            )
        else:
            aligned_models += 1
            aligned_fields += len(schema_fields)

    schema_rows = {
        row.get("source_ref"): row
        for row in crosswalk.get("fields", [])
        if str(row.get("source_ref", "")).startswith("schema:")
    }
    for model_name, definition in definitions.items():
        for field_name in definition.get("properties", {}):
            source_ref = f"schema:{model_name}.{field_name}"
            row = schema_rows.get(source_ref)
            expected_field = f"{model_name}.{field_name}"
            if row is None:
                errors.append(source_ref + ": Crosswalk row missing.")
                continue
            if row.get("source_field") != expected_field or row.get("target_field") != expected_field:
                errors.append(source_ref + ": source_field/target_field does not preserve Model.field.")
            target = str(row.get("target_ref", ""))
            required_tokens = (
                f"python:{expected_field}",
                f"schema:#/$defs/{model_name}/properties/{field_name}",
                "sql:OWNER_REVIEW",
            )
            if any(token not in target for token in required_tokens):
                errors.append(source_ref + ": target_ref must identify Python/Schema and leave SQL OWNER_REVIEW.")
            if row.get("disposition") != "OWNER_DECISION" or row.get("approval_status") != "PENDING_OWNER":
                errors.append(source_ref + ": SQL semantic mapping must remain OWNER_DECISION/PENDING_OWNER.")

    event_rows = {
        row.get("source_ref"): row
        for row in crosswalk.get("fields", [])
        if str(row.get("source_ref", "")).startswith("event-envelope:")
    }
    for field_name in event_schema.get("properties", {}):
        source_ref = f"event-envelope:{field_name}"
        row = event_rows.get(source_ref)
        expected_field = f"EventEnvelope.{field_name}"
        if row is None:
            errors.append(source_ref + ": Crosswalk row missing.")
            continue
        target = str(row.get("target_ref", ""))
        if row.get("source_field") != expected_field or row.get("target_field") != expected_field:
            errors.append(source_ref + ": EventEnvelope field identity changed.")
        if f"event-envelope.schema.json:{field_name}" not in target or "sql:CR_REQUIRED" not in target:
            errors.append(source_ref + ": EventEnvelope target must point to source schema and leave SQL CR_REQUIRED.")
        if row.get("disposition") != "CR_REQUIRED" or row.get("approval_status") != "PENDING_CR":
            errors.append(source_ref + ": EventEnvelope field must remain CR_REQUIRED/PENDING_CR.")

    model_object_rows = {
        row.get("source_ref"): row
        for row in crosswalk.get("objects", [])
        if str(row.get("source_ref", "")).startswith("manifest:model:")
    }
    for model_name in model_names:
        row = model_object_rows.get(f"manifest:model:{model_name}")
        if row is None:
            errors.append(f"manifest:model:{model_name}: Object Crosswalk row missing.")
            continue
        target = str(row.get("target_ref", ""))
        if f"python:{model_name}" not in target or f"schema:#/$defs/{model_name}" not in target:
            errors.append(f"manifest:model:{model_name}: target_ref does not identify both Python class and JSON Schema definition.")

    return {
        "status": "PASS" if not errors else "FAIL",
        "manifest_models": len(model_names),
        "python_classes": len(classes),
        "aligned_models": aligned_models,
        "aligned_model_fields": aligned_fields,
        "event_envelope_fields": len(event_schema.get("properties", {})),
        "schema_field_crosswalk_rows": len(schema_rows),
        "event_field_crosswalk_rows": len(event_rows),
        "sql_semantic_mapping": "INTENTIONALLY_UNRESOLVED_OWNER_DECISION",
        "errors": errors,
    }


def main() -> int:
    try:
        report = audit_contracts()
    except (OSError, UnicodeError, json.JSONDecodeError, SyntaxError, ValueError) as exc:
        print("P0A Python/JSON Schema field alignment: FAIL")
        print("-", str(exc))
        return 1
    print("P0A Python/JSON Schema field alignment:", report["status"])
    print(
        "manifest_models=", report["manifest_models"],
        "python_classes=", report["python_classes"],
        "aligned_models=", report["aligned_models"],
        "aligned_model_fields=", report["aligned_model_fields"],
        "event_envelope_fields=", report["event_envelope_fields"],
        "sql_semantic_mapping=", report["sql_semantic_mapping"],
    )
    for error in report["errors"][:100]:
        print("-", error)
    return 0 if report["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
