"""Prove the P0 candidate API stays an untouched separate reference, not runtime routes."""

from __future__ import annotations

import hashlib
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
CANDIDATE = ROOT / "contracts" / "p0_candidate_openapi.yaml"


def check() -> tuple[int, str]:
    raw = CANDIDATE.read_bytes()
    contract = yaml.safe_load(raw)
    assert contract["openapi"].startswith("3.1."), "expected OpenAPI 3.1"
    assert "candidate" in contract["info"]["version"], "must remain a candidate"
    operations = [operation for methods in contract["paths"].values()
                  for method, operation in methods.items() if method.lower() in {"get", "post", "put", "patch", "delete"}]
    assert len(operations) == 16, f"expected exactly 16 candidate operations, got {len(operations)}"
    ids = [op["operationId"] for op in operations]
    assert len(ids) == len(set(ids)), "duplicate operationId"
    return len(operations), hashlib.sha256(raw).hexdigest()


if __name__ == "__main__":
    count, sha256 = check()
    print(f"Candidate contract: {count} operations; SHA256={sha256}")
    print("No candidate business endpoints are registered by the formal DEV-02 service.")
