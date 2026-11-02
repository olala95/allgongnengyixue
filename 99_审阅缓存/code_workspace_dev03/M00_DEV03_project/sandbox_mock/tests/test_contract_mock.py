from pathlib import Path

import pytest
import yaml
from fastapi.testclient import TestClient
from jsonschema import Draft202012Validator

from app.main import CANDIDATE, app, _task_by_id, _idempotency

client = TestClient(app)
AUTH = {"Authorization": "Bearer mock-dev-token", "Idempotency-Key": "fixture-key-0001"}
SYNTH = {"goal": "合成数据：了解一般膳食知识", "mode": "T0_GENERAL",
         "context": {"request_id": "fixture-r001", "expected_version": 0, "trace_id": "fixture-trace-01"}}


@pytest.fixture(autouse=True)
def reset_sandbox():
    _task_by_id.clear()
    _idempotency.clear()


def test_source_contract_is_unmodified_and_exactly_16_routes():
    path = Path(__file__).resolve().parents[1] / "contracts" / "p0_candidate_openapi.yaml"
    source = yaml.safe_load(path.read_text(encoding="utf-8"))
    assert source == CANDIDATE
    ops = [(method.upper(), p) for p, v in CANDIDATE["paths"].items() for method in v]
    assert len(ops) == 16
    registered = {(next(iter(route.methods)), route.path) for route in app.routes if getattr(route, "name", "").startswith("p0API")}
    assert registered == set(ops)
    assert len({v["operationId"] for ops in CANDIDATE["paths"].values() for v in ops.values()}) == 16


def test_mock_only_exposes_explicit_nonproduction_signal():
    r = client.get("/sandbox/health")
    assert r.json()["production_ready"] == "false"
    assert r.json()["approved"] == "false"


def test_no_token_fails_closed():
    r = client.post("/v1/intakes", json=SYNTH, headers={"Idempotency-Key": "fixture-key-0001"})
    assert r.status_code == 401
    assert r.json()["code"] == "FORBIDDEN"


def test_no_idempotency_key_fails_closed():
    r = client.post("/v1/intakes", json=SYNTH, headers={"Authorization": "Bearer mock-dev-token"})
    assert r.status_code == 400


def test_t0_synthetic_response_matches_candidate_schema():
    r = client.post("/v1/intakes", json=SYNTH, headers=AUTH)
    assert r.status_code == 202
    assert r.headers["X-Mock-Sandbox"] == "true"
    schema = CANDIDATE["components"]["schemas"]["IntakeResponse"]
    Draft202012Validator(schema).validate(r.json())
    assert r.json()["status"] == "READY"
    assert r.json()["task_id"].startswith("fake-task-")
    status = client.get("/v1/tasks/" + r.json()["task_id"], headers={"Authorization": "Bearer mock-dev-token"})
    assert status.status_code == 200
    assert status.json()["status"] == "READY"


def test_t0_payload_reuse_deduplicated():
    a = client.post("/v1/intakes", json=SYNTH, headers=AUTH)
    b = client.post("/v1/intakes", json=SYNTH, headers=AUTH)
    assert a.status_code == b.status_code == 202
    assert a.json() == b.json()
    assert len(_task_by_id) == 1


def test_idempotency_key_reuse_with_different_payload_conflicts():
    client.post("/v1/intakes", json=SYNTH, headers=AUTH)
    changed = {**SYNTH, "goal": "合成数据：改变目标"}
    r = client.post("/v1/intakes", json=changed, headers=AUTH)
    assert r.status_code == 409
    assert r.json()["code"] == "VERSION_CONFLICT"


def test_t1_always_blocked():
    r = client.post("/v1/intakes", json={**SYNTH, "mode": "T1_PERSONALIZED"}, headers=AUTH)
    assert r.status_code == 423
    assert not _task_by_id


def test_health_data_fields_block_even_t0():
    r = client.post("/v1/intakes", json={**SYNTH, "allergy": "某食物过敏"}, headers=AUTH)
    assert r.status_code == 423
    # T0 fields must not become a loophole for carrying personal health data.
    r2 = client.post("/v1/intakes", json={**SYNTH, "goal": "真实用户报告：不可收集"}, headers=AUTH)
    assert r2.status_code == 423


def test_nonfixture_requests_blocked():
    mod = {**SYNTH, "context": {**SYNTH["context"], "request_id": "prod-001"}}
    r = client.post("/v1/intakes", json=mod, headers=AUTH)
    assert r.status_code == 423


def test_invalid_t0_schema_error():
    r = client.post("/v1/intakes", json={"mode": "T0_GENERAL", "context": SYNTH["context"]}, headers=AUTH)
    assert r.status_code == 400
    assert r.json()["code"] == "VALIDATION_ERROR"


@pytest.mark.parametrize("path,body", [
    ("/v1/health-fact-proposals", {"subject_id": "subject-x"}),
    ("/v1/risk-assessments", {}),
    ("/v1/safety-signals", {}),
    ("/v1/plans/pv1/verification-requests", {}),
    ("/v1/professional-reviews/rv1/decisions", {}),
    ("/v1/plans/pv1/confirmations", {}),
    ("/v1/plans/pv1/activate", {}),
    ("/v1/kitchen/feasibility-previews", {}),
    ("/v1/kitchen/capacity-reservations", {}),
    ("/v1/kitchen/capacity-reservations/cr1/commit", {}),
    ("/v1/entitlements/ent1/reservations", {}),
    ("/v1/fulfillment-orders", {}),
    ("/v1/tasks/fake-task-any/cancel", {}),
    ("/v1/intakes/i1/answers", {}),
])
def test_all_unapproved_mutations_blocked(path: str, body: dict):
    r = client.post(path, json=body, headers=AUTH)
    assert r.status_code == 423, (path, r.status_code, r.text)
    assert r.json()["code"] == "SAFETY_BLOCKED"
    assert not _task_by_id


def test_unrecognized_task_does_not_create_state():
    r = client.get("/v1/tasks/some-foreign-task", headers={"Authorization": "Bearer mock-dev-token"})
    assert r.status_code == 404


def test_unknown_url_has_no_dynamic_tools():
    assert client.post("/v1/run-arbitrary-tool", json={}, headers=AUTH).status_code == 404


def test_errors_do_not_echo_sensitive_input():
    marker = "DEMO-SECRET-DO-NOT-LOG"
    r = client.post("/v1/health-fact-proposals", json={"patient_note": marker}, headers=AUTH)
    assert marker not in r.text
    assert r.status_code == 423
