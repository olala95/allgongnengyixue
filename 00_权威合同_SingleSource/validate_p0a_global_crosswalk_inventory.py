"""Read-only source-coverage guard for the P0A-24 global crosswalk candidate."""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CONTRACTS = Path(__file__).resolve().parent


def read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def sql_table_names(path: Path) -> list[str]:
    source = path.read_text(encoding="utf-8")
    pattern = re.compile(
        r"CREATE\s+TABLE\s+(?:IF\s+NOT\s+EXISTS\s+)?([A-Za-z0-9_\".]+)",
        re.IGNORECASE,
    )
    return [match.group(1).replace('"', "") for match in pattern.finditer(source)]


def require(condition: bool, message: str, errors: list[str]) -> None:
    if not condition:
        errors.append(message)


def main() -> int:
    errors: list[str] = []
    manifest = read_json(CONTRACTS / "contract_manifest.json")
    schema = read_json(CONTRACTS / "core_contracts.schema.json")
    registry = read_json(CONTRACTS / "ownership_registry.json")
    event_schema_path = (
        ROOT
        / "03_模块方案/M00_工程底座/DEV04_可靠事件/"
        "M00-DEV04_可靠事件系统_Codex正式开发包_V1.0/"
        "03_CONTRACTS/event-envelope.schema.json"
    )
    event_schema = read_json(event_schema_path)
    crosswalk_path = CONTRACTS / "p0a_global_contract_crosswalk.json"
    crosswalk = read_json(crosswalk_path)

    sql_paths = [
        CONTRACTS / "core_contracts.sql",
        CONTRACTS / "m04_runtime_extensions.sql",
        CONTRACTS / "m00_dev05_worker_extensions.sql",
    ]
    sql_tables = []
    for path in sql_paths:
        sql_tables.extend(sql_table_names(path))
    sql_tables = list(dict.fromkeys(sql_tables))

    model_names = list(manifest["models"])
    schema_defs = schema.get("$defs", {})
    core_field_count = sum(
        len(definition.get("properties", {}))
        for definition in schema_defs.values()
    )
    event_field_count = len(event_schema.get("properties", {}))
    expected_objects = (
        len(model_names) + len(registry["objects"]) + len(sql_tables) + 1
    )
    expected_fields = core_field_count + event_field_count

    require(
        set(model_names) == set(schema_defs),
        "Manifest models and JSON Schema $defs are not a one-to-one inventory.",
        errors,
    )
    require(
        all(name in schema_defs for name in model_names),
        "One or more manifest models are absent from JSON Schema.",
        errors,
    )
    require(
        len(crosswalk.get("objects", [])) == expected_objects,
        f"Object rows mismatch: expected {expected_objects}, got {len(crosswalk.get('objects', []))}.",
        errors,
    )
    require(
        len(crosswalk.get("fields", [])) == expected_fields,
        f"Field rows mismatch: expected {expected_fields}, got {len(crosswalk.get('fields', []))}.",
        errors,
    )

    expected_model_refs = {f"manifest:model:{name}" for name in model_names}
    actual_model_refs = {
        row.get("source_ref")
        for row in crosswalk.get("objects", [])
        if str(row.get("source_ref", "")).startswith("manifest:model:")
    }
    require(
        actual_model_refs == expected_model_refs,
        "Manifest model source references are incomplete or duplicated.",
        errors,
    )

    expected_registry_refs = {
        f"registry:{row['object_name']}" for row in registry["objects"]
    }
    actual_registry_refs = {
        row.get("source_ref")
        for row in crosswalk.get("objects", [])
        if str(row.get("source_ref", "")).startswith("registry:")
    }
    require(
        actual_registry_refs == expected_registry_refs,
        "Owner Registry source references are incomplete or duplicated.",
        errors,
    )

    expected_sql_refs = {f"sql-table:{name}" for name in sql_tables}
    actual_sql_refs = {
        row.get("source_ref")
        for row in crosswalk.get("objects", [])
        if str(row.get("source_ref", "")).startswith("sql-table:")
    }
    require(
        actual_sql_refs == expected_sql_refs,
        "SQL CREATE TABLE source references are incomplete or duplicated.",
        errors,
    )

    expected_field_refs = {
        f"schema:{model}.{field}"
        for model, definition in schema_defs.items()
        for field in definition.get("properties", {})
    }
    expected_field_refs.update(
        f"event-envelope:{field}" for field in event_schema.get("properties", {})
    )
    actual_field_refs = {
        row.get("source_ref") for row in crosswalk.get("fields", [])
    }
    require(
        actual_field_refs == expected_field_refs,
        "Model/EventEnvelope field source references are incomplete or duplicated.",
        errors,
    )

    for section in ("objects", "fields", "ports", "events"):
        rows = crosswalk.get(section)
        coverage = crosswalk.get("coverage", {}).get(section, {})
        require(isinstance(rows, list), f"{section} must be an array.", errors)
        require(
            coverage.get("source_item_count") == len(rows),
            f"{section} source_item_count does not match row count.",
            errors,
        )
        require(
            coverage.get("mapped_source_item_count") == len(rows),
            f"{section} mapped_source_item_count does not match row count.",
            errors,
        )
        require(
            coverage.get("unmapped_source_item_count") == 0,
            f"{section} inventory reports unmapped source rows.",
            errors,
        )
        for index, row in enumerate(rows):
            for key in (
                "source_ref",
                "target_ref",
                "disposition",
                "owner",
                "approval_status",
                "evidence_ref",
            ):
                require(
                    isinstance(row.get(key), str) and bool(row[key].strip()),
                    f"{section}[{index}] missing required string: {key}.",
                    errors,
                )
            if section == "fields":
                require(
                    isinstance(row.get("source_field"), str)
                    and isinstance(row.get("target_field"), str),
                    f"fields[{index}] missing source_field/target_field.",
                    errors,
                )
            if section == "ports":
                require(
                    isinstance(row.get("port_id"), str) and bool(row["port_id"]),
                    f"ports[{index}] missing port_id.",
                    errors,
                )
            if section == "events":
                require(
                    isinstance(row.get("event_type"), str) and bool(row["event_type"]),
                    f"events[{index}] missing event_type.",
                    errors,
                )

    require(
        crosswalk.get("status") == "PROPOSED_NOT_APPROVED",
        "Candidate Crosswalk must remain PROPOSED_NOT_APPROVED.",
        errors,
    )
    require(
        crosswalk.get("owner_signatures") == [],
        "Synthetic or empty Owner signatures must not be fabricated.",
        errors,
    )
    all_rows = [
        row
        for section in ("objects", "fields", "ports", "events")
        for row in crosswalk.get(section, [])
    ]
    require(
        not any(row.get("approval_status") == "APPROVED" for row in all_rows),
        "Candidate Crosswalk contains an approval not supported by Owner evidence.",
        errors,
    )
    require(
        crosswalk.get("coverage", {}).get("ports", {}).get("inventory_complete") is False,
        "Partial Port source scan must remain explicitly incomplete.",
        errors,
    )
    require(
        crosswalk.get("coverage", {}).get("events", {}).get("inventory_complete") is False,
        "Business Event inventory must remain explicitly incomplete.",
        errors,
    )

    if errors:
        print("P0A-24 source inventory validation: FAIL")
        for error in errors:
            print("-", error)
        return 1

    print("P0A-24 source inventory validation: PASS")
    print(
        "models=", len(model_names),
        "core_fields=", core_field_count,
        "event_fields=", event_field_count,
        "registry_objects=", len(registry["objects"]),
        "sql_tables=", len(sql_tables),
        "objects_rows=", len(crosswalk["objects"]),
        "field_rows=", len(crosswalk["fields"]),
        "ports=", len(crosswalk["ports"]),
        "events=", len(crosswalk["events"]),
    )
    print(
        "Approval state remains:",
        crosswalk["status"],
        "| Owner signatures:",
        len(crosswalk.get("owner_signatures", [])),
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
