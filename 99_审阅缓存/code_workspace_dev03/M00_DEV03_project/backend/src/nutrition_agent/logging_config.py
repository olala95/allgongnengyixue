"""JSON access logs built only from allowlisted fields; no request body or secrets."""

from __future__ import annotations

import json
import logging
import sys
from datetime import UTC, datetime
from typing import Any

_ALLOWED_FIELDS = ("event", "request_id", "trace_id", "method", "route", "status_code", "duration_ms", "exception_type")


class SafeJSONFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        payload: dict[str, Any] = {
            "timestamp": datetime.now(UTC).isoformat(timespec="milliseconds"),
            "level": record.levelname,
            "logger": "m00.http",
        }
        for name in _ALLOWED_FIELDS:
            value = getattr(record, name, None)
            if value is None:
                continue
            if name in {"request_id", "trace_id"} and not _safe_identifier(value):
                continue
            if name == "route" and not _safe_route(value):
                value = "<unmatched>"
            if name == "exception_type":
                value = str(value)[:80]
            payload[name] = value
        # Deliberately skip record.getMessage(), exc_info, headers, query and body.
        return json.dumps(payload, ensure_ascii=False, separators=(",", ":"))


def _safe_identifier(value: object) -> bool:
    return isinstance(value, str) and 8 <= len(value) <= 64 and all(
        ch.isascii() and (ch.isalnum() or ch in "-._") for ch in value
    )


def _safe_route(value: object) -> bool:
    if not isinstance(value, str) or not value.startswith("/") or len(value) > 140:
        return False
    return all(ch.isascii() and (ch.isalnum() or ch in "/_{}-.:") for ch in value)


def configure_http_logging(level: str) -> logging.Logger:
    logger = logging.getLogger("m00.http")
    logger.setLevel(level)
    logger.propagate = False
    # Avoid accumulating handlers when multiple app factories are constructed in tests.
    if not any(getattr(handler, "_m00_safe_handler", False) for handler in logger.handlers):
        handler = logging.StreamHandler(sys.stdout)
        handler.setFormatter(SafeJSONFormatter())
        handler._m00_safe_handler = True  # type: ignore[attr-defined]
        logger.addHandler(handler)
    return logger


def safe_event(logger: logging.Logger, *, event: str, **fields: Any) -> None:
    """Caller-supplied text is never formatted into log messages."""
    if not event.startswith("http."):
        raise ValueError("event must belong to http.* allowlist")
    safe_fields = {key: value for key, value in fields.items() if key in _ALLOWED_FIELDS}
    logger.info("m00_event", extra={"event": event, **safe_fields})
