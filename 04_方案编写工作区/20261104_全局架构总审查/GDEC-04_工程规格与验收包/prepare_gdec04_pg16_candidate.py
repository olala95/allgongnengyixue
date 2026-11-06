from __future__ import annotations
import argparse, hashlib, os, re
from pathlib import Path
def find_repo_root(start: Path) -> Path:
    for candidate in (start, *start.parents):
        if (candidate / "00_权威合同_SingleSource").is_dir():
            return candidate
    raise SystemExit("repository root with 00_权威合同_SingleSource not found")
def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    script_dir = Path(__file__).resolve().parent
    repo_root = find_repo_root(script_dir)
    db = os.environ.get("PGDATABASE", "")
    if db and not db.startswith("fm_v14_synthetic_gdec04_"):
        raise SystemExit("refusing non-GDEC04 synthetic database name")
    source_path = repo_root / "00_权威合同_SingleSource" / "core_contracts.sql"
    patch_path = script_dir / "tests" / "r01_m00_outbox_table_candidate.sql"
    source = source_path.read_text(encoding="utf-8")
    replacement = patch_path.read_text(encoding="utf-8").strip()
    pattern = re.compile(r"CREATE TABLE m00_outbox\s*\([\s\S]*?\)\s*PARTITION BY RANGE\(occurred_at\);")
    matches = list(pattern.finditer(source))
    if len(matches) != 1:
        raise SystemExit(f"expected exactly one m00_outbox table block, found {len(matches)}")
    original = matches[0].group(0)
    required_defect_tokens = ("metric_code", "ingestion_method", "fact_type", "source_tier",
                              "lab_ref_low", "structured_payload_json", "tier2b_confirmation")
    if not all(token in original for token in required_defect_tokens):
        raise SystemExit("baseline block changed; patch precondition requires a fresh review")
    if not replacement.startswith("CREATE TABLE m00_outbox ("):
        raise SystemExit("candidate patch must start with CREATE TABLE m00_outbox")
    if any(token in replacement for token in required_defect_tokens):
        raise SystemExit("candidate M00 outbox patch still contains M02-only fields")
    if "payload jsonb NOT NULL" not in replacement or "jsonb_typeof(payload)" not in replacement:
        raise SystemExit("candidate patch omitted the event payload contract")
    patched = source[:matches[0].start()] + replacement + source[matches[0].end():]
    output = Path(args.output).resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text("SET fm_v14.synthetic_ddl = 'on';\n" + patched, encoding="utf-8")
    print(f"source_sha256={hashlib.sha256(source.encode()).hexdigest()}")
    print(f"candidate_patch_sha256={hashlib.sha256(replacement.encode()).hexdigest()}")
    print(f"output_sha256={hashlib.sha256(output.read_bytes()).hexdigest()}")
    print(f"output={output}")
if __name__ == "__main__":
    main()

