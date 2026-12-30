# 0007. Settings and structured logging

- Status: accepted
- Date: 2026-12-30

## Context
We need one config source and request-correlated logs from the start.

## Decision
- `assay.config.Settings` (pydantic-settings, `ASSAY_` prefix) is the only reader of the environment; `get_settings()` is cached, and `create_app(settings=...)` allows injection in tests.
- structlog with `contextvars` binds `request_id`; JSON renderer when `ASSAY_ENV=prod` (overridable via `ASSAY_LOG_JSON`), console renderer otherwise.
- Request-ID middleware is pure ASGI, not `BaseHTTPMiddleware`, to avoid context-variable leakage between tasks. Inbound IDs are accepted only if they match `[A-Za-z0-9._-]{1,128}` (prevents log injection); otherwise a UUID hex is generated.

## Consequences
Later slices log with `structlog.get_logger()` and get request IDs for free. Background workers will need to bind their own IDs.
