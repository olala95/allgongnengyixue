"""Actual M00-DEV-02 checks. Does not claim database or production acceptance."""

from __future__ import annotations

import json
import logging
from pathlib import Path

import pytest
from fastapi import Body
from pydantic import ValidationError
from fastapi.testclient import TestClient

from nutrition_agent.errors import AppError
from nutrition_agent.logging_config import SafeJSONFormatter, _safe_identifier
from nutrition_agent.main import create_app
from nutrition_agent.settings import Settings


@pytest.mark.parametrize("environment", ["local", "test"])
def test_only_allowed_environments_start(environment):
    app = create_app(Settings(environment=environment, _env_file=None))
    assert app.debug is False
    assert app.title.startswith("Precision Nutrition")


@pytest.mark.parametrize("environment", ["staging", "production"])
def test_staging_production_fail_closed(environment):
    with pytest.raises(RuntimeError, match="not approved"):
        create_app(Settings(environment=environment, _env_file=None))


def test_settings_reject_unexpected_value():
    with pytest.raises(ValidationError):
        Settings(environment="invalid", _env_file=None)


@pytest.mark.parametrize("field,value", [
    ("service_name", "has spaces"), ("service_name", "name\nsecret"),
    ("build_version", "bad\\version"),
])
def test_settings_reject_unsafe_metadata(field, value):
    with pytest.raises(ValidationError):
        Settings(_env_file=None, **{field: value})


def test_no_env_file_automatically_loaded(tmp_path, monkeypatch):
    (tmp_path / ".env").write_text("PN_ENVIRONMENT=production\n", encoding="utf-8")
    monkeypatch.chdir(tmp_path)
    s = Settings(_env_file=None)
    assert s.environment == "local"


def test_live_returns_200_and_headers(client):
    r = client.get("/health/live")
    assert r.status_code == 200
    assert r.json()["status"] == "alive"
    assert r.headers["cache-control"] == "no-store"
    assert r.headers["x-content-type-options"] == "nosniff"
    assert r.headers["x-request-id"].startswith("req-")
    assert r.headers["x-trace-id"].startswith("trace-")


def test_ready_is_503_not_200(client):
    r = client.get("/health/ready")
    assert r.status_code == 503
    assert r.json()["code"] == "DEPENDENCY_NOT_WIRED"
    assert r.json()["request_id"] == r.headers["x-request-id"]
    assert r.json()["trace_id"] == r.headers["x-trace-id"]
    assert r.json()["retryable"] is False


def test_build_metadata_no_secrets(client):
    r = client.get("/meta/build")
    assert r.status_code == 200
    assert r.json()["implementation"] == "M00-DEV-03"
    assert "database" not in str(r.json()).lower()


def test_request_ids_are_propagated(client):
    req, trace = "req-fixture-001", "trace-fixture-001"
    r = client.get("/health/live", headers={"X-Request-ID": req, "X-Trace-ID": trace})
    assert r.headers["x-request-id"] == req
    assert r.headers["x-trace-id"] == trace


@pytest.mark.parametrize("bad", ["abc", "bad whitespace", "x" * 100])
def test_bad_request_ids_replaced(client, bad):
    r = client.get("/health/live", headers={"X-Request-ID": bad, "X-Trace-ID": bad})
    assert r.headers["x-request-id"] != bad
    assert r.headers["x-trace-id"] != bad
    assert r.headers["x-request-id"].startswith("req-")
    assert r.headers["x-trace-id"].startswith("trace-")


def test_missing_route_returns_consistent_envelope(client):
    r = client.get("/never/exists?token=SECRET_MARKER")
    assert r.status_code == 404
    assert r.json()["code"] == "NOT_FOUND"
    assert "SECRET_MARKER" not in r.text


def test_method_not_allowed_consistent(client):
    r = client.post("/health/live", json={"token": "SECRET_MARKER"})
    assert r.status_code == 405
    assert r.json()["code"] == "METHOD_NOT_ALLOWED"
    assert "SECRET_MARKER" not in r.text


def test_validation_error_does_not_echo_input(app):
    @app.post("/_test_only/not_part_of_product")
    def needs_integer(age: int = Body(embed=True)):
        return {"age": age}

    c = TestClient(app, raise_server_exceptions=False)
    r = c.post("/_test_only/not_part_of_product", json={"age": "PRIVATE_987", "extra": "SECRET_MARKER"})
    assert r.status_code == 422
    assert r.json()["code"] == "VALIDATION_ERROR"
    assert "PRIVATE_987" not in r.text
    assert "SECRET_MARKER" not in r.text
    assert r.json()["details"]["fields"]


def test_unexpected_500_never_leaks_exception(app):
    @app.get("/_test_only/raise")
    def boom():
        raise RuntimeError("SECRET_MARKER superprivatepassword")

    c = TestClient(app, raise_server_exceptions=False)
    r = c.get("/_test_only/raise")
    assert r.status_code == 500
    assert r.json()["code"] == "INTERNAL_ERROR"
    assert "SECRET_MARKER" not in r.text
    assert "Traceback" not in r.text
    assert r.headers["x-request-id"].startswith("req-")


def test_app_error_public_message(app):
    @app.get("/_test_only/app-error")
    def intentional():
        raise AppError(code="TEST_BLOCK", status_code=423, public_message="已阻断")

    c = TestClient(app)
    r = c.get("/_test_only/app-error")
    assert r.status_code == 423
    assert r.json()["code"] == "TEST_BLOCK"


def test_no_business_endpoints_in_runtime(client):
    schema = client.get("/openapi.json").json()
    paths = set(schema["paths"])
    assert paths == {"/health/live", "/health/ready", "/meta/build"}
    for bad in ("/v1/intakes", "/v1/health-fact-proposals", "/v1/plan-versions",
                "/v1/payments", "/v1/kitchen-batches"):
        assert client.post(bad).status_code == 404


def test_no_cors_wildcard_and_no_default_bearer_auth(client):
    r = client.options("/health/live", headers={"Origin": "https://malicious.invalid", "Access-Control-Request-Method": "GET"})
    assert r.headers.get("access-control-allow-origin") is None
    assert "mock-dev-token" not in str(client.get("/openapi.json").text)


def test_log_formatter_ignores_message_exception_trace_headers():
    record = logging.LogRecord(name="m00.http", level=logging.INFO, pathname="/tmp/", lineno=10,
                               msg="TOKEN_SHOULD_NOT_LEAK", args=(), exc_info=None)
    record.event = "http.request_completed"
    record.request_id = "req-fixture-001"
    record.trace_id = "trace-fixture-001"
    record.route = "/v1/users/secret-token?apikey=SECRET"
    record.method = "GET"
    record.status_code = 200
    record.authorization = "Bearer REAL_SECRET"
    out = SafeJSONFormatter().format(record)
    body = json.loads(out)
    assert body["route"] == "<unmatched>"
    for secret in ("TOKEN_SHOULD_NOT_LEAK", "SECRET", "REAL_SECRET", "apikey"):
        assert secret not in out


def test_logging_dynamic_unmatched_routes_not_logged(app, capsys):
    c = TestClient(app, raise_server_exceptions=False)
    _ = c.get("/users/SECRET_MARKER?token=ANOTHER_SECRET")
    captured = capsys.readouterr().out
    assert "SECRET_MARKER" not in captured
    assert "ANOTHER_SECRET" not in captured


def test_auth_header_not_in_access_log(app, capsys):
    c = TestClient(app)
    _ = c.get("/health/live", headers={"Authorization": "Bearer PRIVATE_1234"})
    assert "PRIVATE_1234" not in capsys.readouterr().out


def test_contract_reference_exists_and_is_not_runtime_imported():
    root = Path(__file__).resolve().parents[2]
    contract = root / "contracts" / "p0_candidate_openapi.yaml"
    assert contract.exists()
    main_source = (root / "backend/src/nutrition_agent/main.py").read_text(encoding="utf-8")
    assert "sandbox_mock" not in main_source
    assert "p0_candidate_openapi.yaml" not in main_source


def test_header_identifier_validator_rejects_unicode_and_crlf():
    assert _safe_identifier("符号-token-123") is False
    assert _safe_identifier("abc\r\nX-Token: secret") is False
