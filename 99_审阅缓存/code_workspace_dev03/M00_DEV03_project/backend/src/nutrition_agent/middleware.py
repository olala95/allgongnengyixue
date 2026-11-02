"""Request/trace identity and sanitized access logging."""

from __future__ import annotations

import time
import uuid

from starlette.requests import Request
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from nutrition_agent.logging_config import _safe_identifier, safe_event


class RequestIdentityMiddleware:
    def __init__(self, app: ASGIApp, logger):
        self.app = app
        self.logger = logger

    async def __call__(self, scope: Scope, receive: Receive, send: Send):
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        incoming_headers = {key.lower(): value for key, value in scope.get("headers", [])}
        def use_or_generate(header: bytes, prefix: str) -> str:
            try:
                candidate = incoming_headers.get(header, b"").decode("ascii")
            except UnicodeDecodeError:
                candidate = ""
            return candidate if _safe_identifier(candidate) else f"{prefix}-{uuid.uuid4().hex}"

        request_id = use_or_generate(b"x-request-id", "req")
        trace_id = use_or_generate(b"x-trace-id", "trace")
        scope.setdefault("state", {}).update(request_id=request_id, trace_id=trace_id)
        started = time.perf_counter()
        response_status = 500

        async def wrapped_send(message: Message):
            nonlocal response_status
            if message["type"] == "http.response.start":
                response_status = int(message["status"])
                headers = list(message.get("headers", []))
                headers += [
                    (b"x-request-id", request_id.encode("ascii")),
                    (b"x-trace-id", trace_id.encode("ascii")),
                    (b"cache-control", b"no-store"),
                    (b"x-content-type-options", b"nosniff"),
                ]
                message["headers"] = headers
            await send(message)

        try:
            await self.app(scope, receive, wrapped_send)
        except Exception as exc:
            # ServerErrorMiddleware sits outside user middleware. Catch here so even
            # unexpected 500s have the same correlation headers and public envelope.
            from nutrition_agent.errors import response
            safe_event(self.logger, event="http.internal_error", request_id=request_id,
                       trace_id=trace_id, exception_type=type(exc).__name__)
            req = Request(scope)
            public_response = response(req, status_code=500, code="INTERNAL_ERROR",
                                       message="服务器内部错误")
            await public_response(scope, receive, wrapped_send)
        finally:
            route = scope.get("route")
            route_template = getattr(route, "path", "<unmatched>")
            safe_event(self.logger, event="http.request_completed", request_id=request_id,
                       trace_id=trace_id, method=scope["method"], route=route_template,
                       status_code=response_status,
                       duration_ms=round((time.perf_counter() - started) * 1000, 2))
