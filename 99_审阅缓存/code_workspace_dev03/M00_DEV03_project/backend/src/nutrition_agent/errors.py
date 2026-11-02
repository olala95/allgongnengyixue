"""Stable public error schema, with secret-safe 500 and 422 behavior."""

from __future__ import annotations

from typing import Any

from fastapi import Request
from starlette.exceptions import HTTPException
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict


class ErrorEnvelope(BaseModel):
    model_config = ConfigDict(extra="forbid")
    code: str
    message: str
    request_id: str
    trace_id: str
    retryable: bool = False
    details: dict[str, Any] | None = None


class AppError(Exception):
    def __init__(self, *, code: str, status_code: int, public_message: str, retryable: bool = False):
        super().__init__(code)
        self.code = code
        self.status_code = status_code
        self.public_message = public_message
        self.retryable = retryable


def response(request: Request, *, status_code: int, code: str, message: str, retryable: bool = False,
             details: dict[str, Any] | None = None) -> JSONResponse:
    request_id = getattr(request.state, "request_id", "req-unavailable")
    trace_id = getattr(request.state, "trace_id", "trace-unavailable")
    body = ErrorEnvelope(code=code, message=message, request_id=request_id,
                         trace_id=trace_id, retryable=retryable, details=details)
    return JSONResponse(body.model_dump(exclude_none=True), status_code=status_code,
                        headers={"Cache-Control": "no-store"})


def register_error_handlers(app) -> None:
    @app.exception_handler(AppError)
    async def app_error_handler(request: Request, exc: AppError) -> JSONResponse:
        return response(request, status_code=exc.status_code, code=exc.code,
                        message=exc.public_message, retryable=exc.retryable)

    @app.exception_handler(RequestValidationError)
    async def validation_handler(request: Request, exc: RequestValidationError) -> JSONResponse:
        # Pydantic's exc.errors() contains user-controlled `input` and `ctx`: NEVER return those.
        public_errors = [{"loc": [str(part) for part in err.get("loc", [])][:5],
                          "type": str(err.get("type", "invalid"))[:48]}
                         for err in exc.errors()[:5]]
        return response(request, status_code=422, code="VALIDATION_ERROR", message="请求格式不符合约定",
                        details={"fields": public_errors})

    @app.exception_handler(HTTPException)
    async def http_error_handler(request: Request, exc: HTTPException) -> JSONResponse:
        code = "NOT_FOUND" if exc.status_code == 404 else "METHOD_NOT_ALLOWED" if exc.status_code == 405 else "HTTP_ERROR"
        return response(request, status_code=exc.status_code, code=code,
                        message="请求未找到" if exc.status_code == 404 else "请求不被允许")

    @app.exception_handler(Exception)
    async def internal_error_handler(request: Request, exc: Exception) -> JSONResponse:
        # No exc str() or stack trace in public body or structured HTTP log.
        from nutrition_agent.logging_config import safe_event
        safe_event(request.app.state.http_logger, event="http.internal_error",
                   request_id=request.state.request_id, trace_id=request.state.trace_id,
                   exception_type=type(exc).__name__)
        return response(request, status_code=500, code="INTERNAL_ERROR", message="服务器内部错误")
