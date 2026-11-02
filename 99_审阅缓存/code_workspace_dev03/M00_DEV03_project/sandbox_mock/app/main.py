"""M00 P0 contract-only mock.

Hard safety default: only synthetic T0 intake and reading its synthetic task
status is allowed. Every other endpoint is explicitly blocked (HTTP 423).
No patient data, databases, real credentials, models, payment or kitchens.
"""
from __future__ import annotations

import hashlib
import json
import os
import uuid
from pathlib import Path
from typing import Any

import yaml
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from jsonschema import Draft202012Validator

HERE = Path(__file__).resolve().parents[1]
SOURCE = HERE / "contracts" / "p0_candidate_openapi.yaml"
CANDIDATE = yaml.safe_load(SOURCE.read_text(encoding="utf-8"))
assert CANDIDATE["info"]["version"].endswith("candidate"), "Only candidate contracts accepted"
assert CANDIDATE["openapi"].startswith("3.1."), "Expected OpenAPI 3.1"

# Ephemeral maps solely for isolated contract tests, NEVER for real health records.
_task_by_id: dict[str, dict[str, Any]] = {}
_idempotency: dict[tuple[str, str], tuple[str, dict[str, Any], int]] = {}

app = FastAPI(
    title="P0 Contract Mock — NON-PRODUCTION",
    version="0.1.0-sandbox",
    description="仅限合成数据。未通过P0签核；无真实鉴权、数据库、支付或健康服务。",
)


def _trace(request: Request, payload: dict[str, Any] | None = None) -> str:
    value = (payload or {}).get("context", {}).get("trace_id")
    return value if isinstance(value, str) and value else request.headers.get("X-Trace-Id", f"sandbox-{uuid.uuid4().hex[:10]}")


def _err(code: str, message: str, trace_id: str, status: int, *, detail: str = "") -> JSONResponse:
    return JSONResponse(
        status_code=status,
        content={"code": code, "message": message, "trace_id": trace_id, "retryable": False,
                 "details": {"sandbox_reason": detail, "non_production": True}},
        headers={"X-Mock-Sandbox": "true", "Cache-Control": "no-store"},
    )


def _validator(schema: dict) -> Draft202012Validator:
    # For OpenAPI's local '#/components/schemas/...' references.
    full = {**schema, "components": CANDIDATE["components"]}
    return Draft202012Validator(full)


def _sensitive_or_personal(payload: Any) -> bool:
    """Fail closed on keys intended to carry health subjects or files, even for T0."""
    if not isinstance(payload, dict):
        return True
    if set(payload) - {"goal", "mode", "context"}:
        return True
    if "goal" in payload and (not isinstance(payload["goal"], str) or not payload["goal"].startswith("合成数据：")):
        return True
    if not isinstance(payload.get("context"), dict):
        return True
    if set(payload["context"]) - {"request_id", "expected_version", "trace_id", "correlation_id"}:
        return True
    forbidden = {"subject_ref", "subject_id", "patient", "patient_id", "medical_record", "report", "file", "attachment", "allergy", "medication", "diagnosis", "address", "phone", "email"}
    return bool(forbidden.intersection(payload))


async def _dispatch(request: Request, op: dict[str, Any]) -> JSONResponse:
    trace_id = _trace(request)
    if request.headers.get("Authorization") != "Bearer mock-dev-token":
        return _err("FORBIDDEN", "仅供测试：请提供沙箱令牌", trace_id, 401, detail="MOCK_AUTH_ONLY")
    if request.method != "GET":
        key = request.headers.get("Idempotency-Key", "")
        if len(key) < 8:
            return _err("VALIDATION_ERROR", "Idempotency-Key至少8字符", trace_id, 400, detail="KEY_REQUIRED")
    else:
        key = ""
    if request.method == "GET":
        task_id = request.path_params.get("task_id", "")
        if op["operationId"] == "p0API15" and task_id in _task_by_id:
            return JSONResponse(_task_by_id[task_id], headers={"X-Mock-Sandbox": "true", "Cache-Control": "no-store"})
        return _err("NOT_FOUND", "未发现合成测试任务", trace_id, 404, detail="NO_SANDBOX_DATA")
    try:
        payload = await request.json()
    except Exception:
        return _err("VALIDATION_ERROR", "请求体必须是JSON对象", trace_id, 400, detail="INVALID_JSON")
    if not isinstance(payload, dict):
        return _err("VALIDATION_ERROR", "请求体必须是JSON对象", trace_id, 400, detail="INVALID_JSON")

    if op["operationId"] != "p0API01":
        return _err("SAFETY_BLOCKED", "候选契约未批准，Mock不执行该操作", trace_id, 423, detail="P0_CANDIDATE_NOT_APPROVED")

    # Only synthetic T0 intake; this is NOT medical data collection.
    if payload.get("mode") != "T0_GENERAL" or _sensitive_or_personal(payload):
        return _err("SAFETY_BLOCKED", "仅允许不含个人健康资料的合成T0演示", trace_id, 423, detail="T0_SYNTHETIC_ONLY")
    try:
        schema = op["requestBody"]["content"]["application/json"]["schema"]
        errs = sorted(_validator(schema).iter_errors(payload), key=lambda err: str(err.path))
    except Exception:
        return _err("VALIDATION_ERROR", "候选Schema无效", trace_id, 400, detail="SCHEMA_ERROR")
    if errs:
        return _err("VALIDATION_ERROR", "请求未通过候选Schema校验", trace_id, 400, detail="SCHEMA_VALIDATION_FAILED")

    # Synthetic only: require a literal marker to avoid accidental use for a real user.
    if payload.get("context", {}).get("request_id", "").startswith("fixture-") is False:
        return _err("SAFETY_BLOCKED", "request_id必须以fixture-开头", trace_id, 423, detail="SYNTHETIC_FIXTURE_REQUIRED")
    fingerprint = hashlib.sha256(json.dumps(payload, sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()
    k = (op["operationId"], key)
    old = _idempotency.get(k)
    if old:
        prev_hash, prev_body, prev_status = old
        if fingerprint != prev_hash:
            return _err("VERSION_CONFLICT", "同一幂等键被不同请求体复用", trace_id, 409, detail="IDEMPOTENCY_PAYLOAD_CHANGED")
        return JSONResponse(prev_body, status_code=prev_status, headers={"X-Mock-Sandbox": "true", "Cache-Control": "no-store"})
    intake = "fake-intake-" + uuid.uuid4().hex[:12]
    task = "fake-task-" + uuid.uuid4().hex[:12]
    response = {"intake_id": intake, "task_id": task, "status": "READY", "trace_id": trace_id}
    _idempotency[k] = (fingerprint, response, 202)
    _task_by_id[task] = {"task_id": task, "status": "READY", "task_version": 1, "trace_id": trace_id}
    return JSONResponse(response, status_code=202, headers={"X-Mock-Sandbox": "true", "Cache-Control": "no-store"})


def _handler(operation: dict[str, Any]):
    async def handler(request: Request):
        return await _dispatch(request, operation)
    handler.__name__ = "candidate_" + operation["operationId"]
    return handler


for _path, _operations in CANDIDATE["paths"].items():
    for _method, _operation in _operations.items():
        if _method.lower() not in {"post", "put", "patch", "delete", "get"}:
            continue
        app.add_api_route(
            _path, _handler(_operation), methods=[_method.upper()],
            name=_operation["operationId"], include_in_schema=True,
            summary="CANDIDATE — " + _operation.get("summary", ""),
        )


@app.get("/sandbox/health", include_in_schema=False)
def sandbox_health() -> dict[str, str]:
    return {"mode": "contract-only", "approved": "false", "production_ready": "false"}
