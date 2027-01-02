# 0009. Error model, cursor pagination and API versioning

- Status: accepted
- Date: 2027-01-02

## Context

Clients need one predictable error shape, stable list paging and a versioned URL space.

## Decision

- Every error (`ProblemError`, Starlette HTTP errors, request validation, unhandled exceptions) is rendered as RFC 9457 `application/problem+json` with `type`, `title`, `status`, `instance`, optional `detail`, and the `request_id`. Unhandled errors log the traceback server-side and return a generic body.
- Cursors are URL-safe base64 of compact JSON (opaque to clients, not signed; they carry only sort keys, never authorization). Limits are 1..200, default 50; bad cursors give 400.
- Product routers mount under `/v1` (`assay.api.v1`). `/healthz` and `/readyz` stay unversioned as infrastructure probes.

## Consequences

Breaking changes go to `/v2`. Cursors must be re-validated by the repository against the tenant session, since they are client-controlled.
