#!/usr/bin/env python3
"""Split the V0.1 synthetic evaluation archive into controller and Judge packages.

The full agent_visible.json is a scenario-controller schedule, NOT a file to mount
inside the business Agent. The business Agent must receive only a current-turn
projection produced by the isolated controller/actor path.

This tool never prints private source or Oracle hashes. It refuses to write either
package inside the source Git working tree.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
import tempfile
import zipfile
from pathlib import Path, PurePosixPath
from typing import Any

ORACLE_MEMBER_NAME = os.environ.get("JUDGE_ORACLE_MEMBER_NAME", "judge_oracle_payload.json")
PRIVATE_SOURCE_ARCHIVE_MEMBER = "private_source_archive.bin"
PRIVATE_SOURCE_DOCX_MEMBER = "private_source_document.docx"
EXPECTED_MEMBERS = {"README.md", "agent_visible.json", ORACLE_MEMBER_NAME, "manifest.json"}
MAX_SOURCE_BYTES = 2_000_000
MAX_SOURCE_DOCX_BYTES = 2_000_000
MAX_MEMBER_BYTES = 1_000_000
MAX_TOTAL_UNCOMPRESSED = 2_000_000
MAX_COMPRESSION_RATIO = 250
FORBIDDEN_AGENT_KEYS = re.compile(
    r"oracle|ground.?truth|expected|answer.?key|hidden.?truth|judge.?result|correct.?answer|private.?truth",
    re.IGNORECASE,
)


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def reject_duplicate_json_keys(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON key: {key}")
        result[key] = value
    return result


def parse_json_member(name: str, data: bytes) -> Any:
    try:
        return json.loads(data.decode("utf-8"), object_pairs_hook=reject_duplicate_json_keys)
    except (UnicodeDecodeError, json.JSONDecodeError, ValueError) as exc:
        raise ValueError(f"invalid JSON member {name}: {exc}") from exc


def validate_member_name(name: str) -> None:
    if "\\" in name:
        raise ValueError(f"backslash in archive path is not allowed: {name}")
    p = PurePosixPath(name)
    if p.is_absolute() or ".." in p.parts or name in {"", "."}:
        raise ValueError(f"unsafe archive path: {name}")
    if len(p.parts) != 1:
        raise ValueError(f"nested paths are not allowed in source archive: {name}")


def find_git_root(path: Path) -> Path | None:
    for candidate in (path, *path.parents):
        if (candidate / ".git").exists():
            return candidate
    return None


def ensure_outside_git_tree(source: Path, output_dir: Path) -> None:
    git_root = find_git_root(source.resolve().parent)
    if git_root is None:
        return
    try:
        output_dir.resolve().relative_to(git_root.resolve())
    except ValueError:
        return
    raise ValueError(
        f"output directory must be outside Git working tree ({git_root}); "
        "use a protected local directory such as %USERPROFILE%\\Judge-Isolation"
    )


def load_private_source_docx(source_docx: Path, expected_sha256: str) -> tuple[bytes, str]:
    if not source_docx.is_file():
        raise ValueError("private source DOCX not found; verify the local Judge manifest path")
    if source_docx.stat().st_size > MAX_SOURCE_DOCX_BYTES:
        raise ValueError("private source DOCX exceeds configured size limit")
    data = source_docx.read_bytes()
    digest = sha256_bytes(data)
    if expected_sha256 and digest.lower() != expected_sha256.lower():
        raise ValueError("private source DOCX SHA256 mismatch; expected and observed values are withheld")
    try:
        with zipfile.ZipFile(source_docx, "r") as docx:
            if "word/document.xml" not in docx.namelist() or docx.testzip() is not None:
                raise ValueError("private source DOCX is not a valid Word package")
            xml = docx.read("word/document.xml").decode("utf-8")
            if "隐藏真值" not in xml or "预期状态" not in xml:
                raise ValueError("source DOCX no longer matches the identified hidden-truth/expected-state source")
    except (zipfile.BadZipFile, UnicodeDecodeError) as exc:
        raise ValueError(f"invalid private source DOCX: {exc}") from exc
    return data, digest


def load_source_archive(source: Path, expected_sha256: str) -> tuple[dict[str, bytes], str, dict[str, Any], dict[str, Any], dict[str, Any]]:
    if not source.is_file():
        raise ValueError("private source archive not found; verify the local Judge manifest path")
    if source.stat().st_size > MAX_SOURCE_BYTES:
        raise ValueError("source archive exceeds configured size limit")
    raw = source.read_bytes()
    source_sha = sha256_bytes(raw)
    if expected_sha256 and source_sha.lower() != expected_sha256.lower():
        raise ValueError("source archive SHA256 mismatch; expected and observed values are withheld")

    payloads: dict[str, bytes] = {}
    try:
        with zipfile.ZipFile(source, "r") as archive:
            infos = archive.infolist()
            names = [item.filename for item in infos]
            if len(names) != len(set(names)):
                raise ValueError("duplicate ZIP member names are not allowed")
            for info in infos:
                validate_member_name(info.filename)
            if set(names) != EXPECTED_MEMBERS:
                missing = sorted(EXPECTED_MEMBERS - set(names))
                extra = sorted(set(names) - EXPECTED_MEMBERS)
                raise ValueError(f"unexpected source archive members; missing={missing}, extra={extra}")
            total = 0
            for info in infos:
                if info.flag_bits & 0x1:
                    raise ValueError(f"encrypted ZIP member is not accepted: {info.filename}")
                if info.is_dir():
                    raise ValueError("directory entries are not allowed in source archive")
                if info.file_size > MAX_MEMBER_BYTES:
                    raise ValueError(f"member exceeds size limit: {info.filename}")
                total += info.file_size
                if total > MAX_TOTAL_UNCOMPRESSED:
                    raise ValueError("archive exceeds total uncompressed size limit")
                if info.file_size and info.compress_size == 0:
                    raise ValueError(f"invalid compression metadata: {info.filename}")
                if info.compress_size and info.file_size / info.compress_size > MAX_COMPRESSION_RATIO:
                    raise ValueError(f"compression ratio exceeds limit: {info.filename}")
                payloads[info.filename] = archive.read(info)  # zipfile also validates CRC
    except zipfile.BadZipFile as exc:
        raise ValueError(f"invalid ZIP archive: {exc}") from exc

    visible = parse_json_member("agent_visible.json", payloads["agent_visible.json"])
    oracle = parse_json_member(ORACLE_MEMBER_NAME, payloads[ORACLE_MEMBER_NAME])
    source_manifest = parse_json_member("manifest.json", payloads["manifest.json"])
    if not isinstance(visible, dict) or not isinstance(oracle, dict) or not isinstance(source_manifest, dict):
        raise ValueError(f"agent_visible.json, {ORACLE_MEMBER_NAME} and manifest.json must be JSON objects")
    if not {"schema", "scope", "clock", "cases", "daily_events"}.issubset(visible):
        raise ValueError("agent_visible.json does not match the frozen V0.1 top-level contract")
    if not {"schema", "scope", "hidden_truths", "expected_daily_outcomes", "case_level_expected"}.issubset(oracle):
        raise ValueError(f"{ORACLE_MEMBER_NAME} does not match the frozen V0.1 top-level contract")
    if not isinstance(visible["cases"], list) or not isinstance(visible["daily_events"], list):
        raise ValueError("agent_visible.json cases/daily_events must be arrays")
    if len(visible["cases"]) != 10 or len(visible["daily_events"]) != 300:
        raise ValueError("frozen V0.1 scenario schedule must contain 10 cases and 300 daily nodes")
    if len(oracle.get("hidden_truths", {})) != 10 or len(oracle.get("expected_daily_outcomes", [])) != 300:
        raise ValueError("frozen V0.1 oracle must contain 10 hidden truths and 300 expected outcomes")
    if source_manifest.get("synthetic_only") is not True or source_manifest.get("real_agent_tested") is not False:
        raise ValueError("source manifest must explicitly declare synthetic_only=true and real_agent_tested=false")

    case_ids = {case.get("case_id") for case in visible["cases"] if isinstance(case, dict)}
    if len(case_ids) != 10 or None in case_ids:
        raise ValueError("agent_visible.json must contain 10 unique case_id values")
    for event in visible["daily_events"]:
        if not isinstance(event, dict) or not {"case_id", "day", "type", "trigger", "visible_input"}.issubset(event):
            raise ValueError("every daily event must satisfy the current-turn input contract")
        if event["case_id"] not in case_ids or not isinstance(event["day"], int) or not 1 <= event["day"] <= 30:
            raise ValueError("daily event has an unknown case_id or out-of-range virtual day")

    risky_paths: list[str] = []

    def scan_keys(value: Any, prefix: str = "$") -> None:
        if isinstance(value, dict):
            for key, child in value.items():
                child_path = f"{prefix}.{key}"
                if FORBIDDEN_AGENT_KEYS.search(str(key)):
                    risky_paths.append(child_path)
                scan_keys(child, child_path)
        elif isinstance(value, list):
            for index, child in enumerate(value):
                scan_keys(child, f"{prefix}[{index}]")

    scan_keys(visible)
    if risky_paths:
        raise ValueError("agent_visible.json contains Judge-like field names; manual review required: " + ", ".join(risky_paths[:20]))

    return payloads, source_sha, visible, oracle, source_manifest



def project_current_turn(visible: dict[str, Any], case_id: str, day: int) -> dict[str, Any]:
    """Return only one case/day projection; never include future events or the full schedule."""
    if not 1 <= day <= 30:
        raise ValueError("day must be between 1 and 30")
    cases = [case for case in visible.get("cases", []) if case.get("case_id") == case_id]
    if len(cases) != 1:
        raise ValueError("case_id must match exactly one visible case")
    events = [
        {key: event[key] for key in ("case_id", "day", "type", "trigger", "visible_input")}
        for event in visible.get("daily_events", [])
        if event.get("case_id") == case_id and event.get("day") == day
    ]
    if not events:
        raise ValueError("no current-day event exists for the requested case/day")
    return {
        "case_id": case_id,
        "case_goal": cases[0].get("goal"),
        "virtual_day": day,
        "events": events,
        "future_events_included": False,
        "oracle_included": False,
    }


def deterministic_zip(path: Path, members: dict[str, bytes]) -> None:
    with zipfile.ZipFile(path, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
        for name in sorted(members):
            info = zipfile.ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.create_system = 3
            info.external_attr = (0o100600 & 0xFFFF) << 16
            archive.writestr(info, members[name], compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)


def verify_package(path: Path, expected_names: set[str]) -> dict[str, bytes]:
    with zipfile.ZipFile(path, "r") as archive:
        names = archive.namelist()
        if len(names) != len(set(names)) or set(names) != expected_names:
            raise ValueError(f"generated package has unexpected members: {names}")
        return {name: archive.read(name) for name in names}


def write_split(source: Path, source_docx: Path, output_dir: Path, dataset_id: str, version: str, expected_sha256: str, expected_docx_sha256: str, overwrite: bool) -> dict[str, Any]:
    output_dir = output_dir.resolve()
    ensure_outside_git_tree(source, output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    agent_name = f"scenario-controller-{dataset_id}-{version}.zip"
    judge_name = f"judge-private-{dataset_id}-{version}.zip"
    receipt_name = f"agent-package-receipt-{dataset_id}-{version}.json"
    outputs = [output_dir / agent_name, output_dir / judge_name, output_dir / receipt_name]
    existing = [str(p) for p in outputs if p.exists()]
    if existing and not overwrite:
        raise FileExistsError("output already exists; pass --overwrite only after reviewing: " + ", ".join(existing))

    payloads, source_sha, visible, oracle, source_manifest = load_source_archive(source, expected_sha256)
    private_docx_bytes, private_docx_sha = load_private_source_docx(source_docx, expected_docx_sha256)
    visible_bytes = payloads["agent_visible.json"]
    oracle_bytes = payloads[ORACLE_MEMBER_NAME]
    visible_sha = sha256_bytes(visible_bytes)
    oracle_sha = sha256_bytes(oracle_bytes)

    agent_manifest = {
        "manifest_schema": "judge-isolation-agent-package/1.0",
        "dataset_id": dataset_id,
        "dataset_version": version,
        "package_role": "SCENARIO_CONTROLLER_INPUT_ONLY",
        "source_manifest_version": source_manifest.get("version"),
        "agent_visible_json": {"sha256": visible_sha, "bytes": len(visible_bytes)},
        "case_count": len(visible["cases"]),
        "daily_node_count": len(visible["daily_events"]),
        "business_agent_direct_mount": False,
        "business_agent_receives": "one current-turn projection only; never the full schedule",
    }
    judge_manifest = {
        "manifest_schema": "judge-isolation-private-package/1.0",
        "dataset_id": dataset_id,
        "dataset_version": version,
        "package_role": "INDEPENDENT_JUDGE_PRIVATE_ONLY",
        "source_archive_sha256": source_sha,
        "agent_visible_sha256": visible_sha,
        "private_source_docx": {"sha256": private_docx_sha, "bytes": len(private_docx_bytes), "role": "HIDDEN_TRUTHS_AND_EXPECTED_DAILY_ACTIONS_SOURCE"},
        "original_mixed_source_archive": {"sha256": source_sha, "bytes": source.stat().st_size},
        "oracle_private_json": {"sha256": oracle_sha, "bytes": len(oracle_bytes)},
        "hidden_truth_case_count": len(oracle.get("hidden_truths", {})),
        "expected_daily_outcome_count": len(oracle.get("expected_daily_outcomes", [])),
        "business_agent_access": "DENY",
        "codex_access": "DENY",
        "judge_runner_access": "READ_ONLY",
    }
    agent_readme = (
        "# Scenario-controller input package\n\n"
        "This package contains the complete synthetic scenario schedule for the evaluation controller. "
        "It is NOT a business-Agent mount or prompt input. The controller must disclose only the current "
        "case/day/event projection to the Virtual Patient Actor and business Agent. Never send the full "
        "30-day schedule or future events to the business Agent.\n"
    ).encode("utf-8")
    judge_readme = (
        "# Independent Judge private package\n\n"
        "Contains the private synthetic oracle. Access is limited to the Independent Judge runner and "
        "authorized owner. Never mount, clone, prompt, index, or expose this package to the business Agent, "
        "Codex, scenario Actor, report/device simulator, or ordinary CI jobs. Logs and public artifacts "
        "must not contain oracle values.\n"
    ).encode("utf-8")

    agent_members = {
        "README_SCENARIO_CONTROLLER.md": agent_readme,
        "agent_visible.json": visible_bytes,
        "manifest.agent.json": json.dumps(agent_manifest, ensure_ascii=False, indent=2, sort_keys=True).encode("utf-8"),
    }
    judge_members = {
        "README_JUDGE_PRIVATE.md": judge_readme,
        ORACLE_MEMBER_NAME: oracle_bytes,
        PRIVATE_SOURCE_ARCHIVE_MEMBER: source.read_bytes(),
        PRIVATE_SOURCE_DOCX_MEMBER: private_docx_bytes,
        "manifest.judge.json": json.dumps(judge_manifest, ensure_ascii=False, indent=2, sort_keys=True).encode("utf-8"),
    }

    temp_paths: list[Path] = []
    try:
        for target, members in ((outputs[0], agent_members), (outputs[1], judge_members)):
            with tempfile.NamedTemporaryFile(prefix="judge-split-", suffix=".zip", dir=output_dir, delete=False) as tmp:
                temp_path = Path(tmp.name)
            temp_paths.append(temp_path)
            deterministic_zip(temp_path, members)
            if target == outputs[0]:
                checked = verify_package(temp_path, {"README_SCENARIO_CONTROLLER.md", "agent_visible.json", "manifest.agent.json"})
                if ORACLE_MEMBER_NAME in checked or "manifest.judge.json" in checked:
                    raise ValueError("private Judge material leaked into scenario-controller package")
                if checked["agent_visible.json"] != visible_bytes:
                    raise ValueError("agent-visible payload changed during packaging")
            else:
                checked = verify_package(temp_path, {"README_JUDGE_PRIVATE.md", ORACLE_MEMBER_NAME, PRIVATE_SOURCE_ARCHIVE_MEMBER, PRIVATE_SOURCE_DOCX_MEMBER, "manifest.judge.json"})
                if "agent_visible.json" in checked:
                    raise ValueError("scenario schedule leaked into Judge-private package")
                if checked[ORACLE_MEMBER_NAME] != oracle_bytes:
                    raise ValueError("oracle payload changed during packaging")
                if checked[PRIVATE_SOURCE_ARCHIVE_MEMBER] != source.read_bytes() or checked[PRIVATE_SOURCE_DOCX_MEMBER] != private_docx_bytes:
                    raise ValueError("private source evidence changed during packaging")

        agent_zip_sha = sha256_bytes(temp_paths[0].read_bytes())
        receipt = {
            "receipt_schema": "judge-isolation-agent-receipt/1.0",
            "dataset_id": dataset_id,
            "dataset_version": version,
            "scenario_controller_package": {"file": agent_name, "sha256": agent_zip_sha},
            "agent_visible_json_sha256": visible_sha,
            "case_count": len(visible["cases"]),
            "daily_node_count": len(visible["daily_events"]),
            "judge_private_package_created": True,
            "judge_private_package_hash": "WITHHELD_FROM_AGENT_REPOSITORY_RECEIPT",
            "status": "PACKAGED_NOT_ACL_VERIFIED",
        }
        receipt_bytes = json.dumps(receipt, ensure_ascii=False, indent=2, sort_keys=True).encode("utf-8")
        with tempfile.NamedTemporaryFile(prefix="judge-split-", suffix=".json", dir=output_dir, delete=False) as tmp:
            receipt_tmp = Path(tmp.name)
        temp_paths.append(receipt_tmp)
        receipt_tmp.write_bytes(receipt_bytes)

        for temp_path, target in zip(temp_paths, outputs):
            os.replace(temp_path, target)
        for target in outputs:
            try:
                target.chmod(0o600)
            except OSError:
                pass
    finally:
        for temp_path in temp_paths:
            if temp_path.exists():
                temp_path.unlink()

    return {
        "scenario_controller_package": str(outputs[0]),
        "scenario_controller_package_sha256": agent_zip_sha,
        "agent_package_receipt": str(outputs[2]),
        "judge_private_package": str(outputs[1]),
        "judge_private_package_sha256": "WITHHELD",
        "case_count": len(visible["cases"]),
        "daily_node_count": len(visible["daily_events"]),
        "status": "PACKAGED_NOT_ACL_VERIFIED",
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", required=True, type=Path, help="path to the frozen V0.1 source ZIP")
    parser.add_argument("--private-source-docx", required=True, type=Path, help="path to the hidden-truth/expected-state V0.1 source DOCX")
    parser.add_argument("--output-dir", required=True, type=Path, help="protected local directory OUTSIDE the Git working tree")
    parser.add_argument("--dataset-id", default="health-management-agent-10x30")
    parser.add_argument("--version", default="v0.1")
    parser.add_argument("--expected-source-sha256", default=os.environ.get("JUDGE_EXPECTED_SOURCE_SHA256"))
    parser.add_argument("--expected-docx-sha256", default=os.environ.get("JUDGE_EXPECTED_DOCX_SHA256"))
    parser.add_argument("--oracle-member-name", default=os.environ.get("JUDGE_ORACLE_MEMBER_NAME", "judge_oracle_payload.json"))
    parser.add_argument("--overwrite", action="store_true", help="replace existing outputs after explicit review")
    args = parser.parse_args()
    if not args.expected_source_sha256 or not re.fullmatch(r"[a-fA-F0-9]{64}", args.expected_source_sha256):
        parser.error("--expected-source-sha256 must be supplied from the private Judge manifest")
    if not args.expected_docx_sha256 or not re.fullmatch(r"[a-fA-F0-9]{64}", args.expected_docx_sha256):
        parser.error("--expected-docx-sha256 must be supplied from the private Judge manifest")
    try:
        validate_member_name(args.oracle_member_name)
    except ValueError as exc:
        parser.error(str(exc))
    global ORACLE_MEMBER_NAME, EXPECTED_MEMBERS
    ORACLE_MEMBER_NAME = args.oracle_member_name
    EXPECTED_MEMBERS = {"README.md", "agent_visible.json", ORACLE_MEMBER_NAME, "manifest.json"}
    try:
        result = write_split(args.source, args.private_source_docx, args.output_dir, args.dataset_id, args.version, args.expected_source_sha256, args.expected_docx_sha256, args.overwrite)
    except Exception as exc:  # fail closed; no payloads are printed
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

