"""X-Correlation-ID middleware and propagation helpers matching Java OOP-4."""

from __future__ import annotations

import json
import logging
import re
import time
import uuid
from collections.abc import Mapping
from contextvars import ContextVar
from datetime import UTC, datetime
from typing import Any

import httpx
from starlette.types import ASGIApp, Message, Receive, Scope, Send

CORRELATION_ID_HEADER = "X-Correlation-ID"
CORRELATION_ID_HEADER_LOWER = b"x-correlation-id"
MAX_CORRELATION_ID_LENGTH = 128
SAFE_HEADER_PATTERN = re.compile(r"^[\x21-\x7E]{1,128}$")
RESERVED_ENVELOPE_KEYS = frozenset({"eventId", "eventType", "occurredAt", "correlationId"})

_correlation_id_ctx: ContextVar[str | None] = ContextVar("correlation_id", default=None)
_logger = logging.getLogger(__name__)


def get_correlation_id() -> str | None:
    """Return the active request's correlation ID from async context."""
    return _correlation_id_ctx.get()


def _is_valid_correlation_id(value: str | None) -> bool:
    if value is None:
        return False
    trimmed = value.strip()
    return bool(
        trimmed and len(trimmed) <= MAX_CORRELATION_ID_LENGTH and SAFE_HEADER_PATTERN.match(trimmed)
    )


def resolve_correlation_id(incoming: str | None) -> str:
    """Reuse a valid printable ASCII X-Correlation-ID or generate a fresh UUID v4."""
    if incoming is not None and _is_valid_correlation_id(incoming):
        return incoming.strip()
    return str(uuid.uuid4())


def inject_correlation_headers(headers: Mapping[str, str] | None = None) -> dict[str, str]:
    """Build outgoing HTTP headers with a valid X-Correlation-ID propagated from context."""
    result: dict[str, str] = {}
    existing_valid: str | None = None
    if headers:
        for key, value in headers.items():
            if key.lower() == CORRELATION_ID_HEADER.lower():
                if _is_valid_correlation_id(value):
                    existing_valid = value.strip()
            else:
                result[key] = value
    result[CORRELATION_ID_HEADER] = existing_valid or get_correlation_id() or str(uuid.uuid4())
    return result


def create_traced_http_client(**kwargs: Any) -> httpx.AsyncClient:
    """Create an httpx.AsyncClient that propagates a valid X-Correlation-ID on every request."""

    async def _attach_correlation_id(request: httpx.Request) -> None:
        existing = request.headers.get(CORRELATION_ID_HEADER)
        if not _is_valid_correlation_id(existing):
            request.headers[CORRELATION_ID_HEADER] = get_correlation_id() or str(uuid.uuid4())
        else:
            request.headers[CORRELATION_ID_HEADER] = existing.strip()

    hooks = dict(kwargs.pop("event_hooks", None) or {})
    request_hooks = list(hooks.get("request", []))
    request_hooks.append(_attach_correlation_id)
    hooks["request"] = request_hooks
    return httpx.AsyncClient(event_hooks=hooks, **kwargs)


def build_event_envelope(event_type: str, payload: Mapping[str, Any]) -> dict[str, Any]:
    """Build an AsyncAPI EventEnvelope without allowing payload to overwrite envelope metadata."""
    conflicts = sorted(RESERVED_ENVELOPE_KEYS.intersection(payload.keys()))
    if conflicts:
        raise ValueError(
            f"Event payload must not contain reserved EventEnvelope keys: {', '.join(conflicts)}"
        )
    envelope: dict[str, Any] = dict(payload)
    envelope["eventId"] = str(uuid.uuid4())
    envelope["eventType"] = event_type
    envelope["occurredAt"] = datetime.now(UTC).isoformat().replace("+00:00", "Z")
    envelope["correlationId"] = get_correlation_id() or str(uuid.uuid4())
    return envelope


class CorrelationIdMiddleware:
    """Outermost ASGI middleware enforcing X-Correlation-ID across normal and 500 error paths."""

    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        incoming: str | None = None
        for key, value in scope.get("headers", []):
            if key.lower() == CORRELATION_ID_HEADER_LOWER:
                incoming = value.decode("latin-1")
                break

        correlation_id = resolve_correlation_id(incoming)
        token = _correlation_id_ctx.set(correlation_id)
        start = time.perf_counter()
        status_code = 500
        response_started = False

        async def send_with_correlation_id(message: Message) -> None:
            nonlocal status_code, response_started
            if message["type"] == "http.response.start":
                response_started = True
                status_code = message["status"]
                headers = [
                    (k, v)
                    for k, v in message.get("headers", [])
                    if k.lower() != CORRELATION_ID_HEADER_LOWER
                ]
                headers.append((CORRELATION_ID_HEADER_LOWER, correlation_id.encode("latin-1")))
                message["headers"] = headers
            await send(message)

        try:
            await self.app(scope, receive, send_with_correlation_id)
        except Exception:
            if not response_started:
                _logger.exception(
                    "Unhandled exception during HTTP %s %s",
                    scope.get("method", "UNKNOWN"),
                    scope.get("path", "/"),
                )
                body = json.dumps(
                    {
                        "code": "INTERNAL_ERROR",
                        "message": "Internal server error",
                        "correlationId": correlation_id,
                    }
                ).encode("utf-8")
                await send_with_correlation_id(
                    {
                        "type": "http.response.start",
                        "status": 500,
                        "headers": [
                            (b"content-type", b"application/json"),
                            (b"content-length", str(len(body)).encode("latin-1")),
                        ],
                    }
                )
                await send({"type": "http.response.body", "body": body})
        finally:
            duration_ms = int((time.perf_counter() - start) * 1000)
            _logger.info(
                "HTTP %s %s -> %d (%d ms)",
                scope.get("method", "UNKNOWN"),
                scope.get("path", "/"),
                status_code,
                duration_ms,
            )
            _correlation_id_ctx.reset(token)
