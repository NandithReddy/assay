# Daily log

Plain-English record of what changed each day and why. Newest entries at the bottom. Written by the daily pipeline (see [AGENT.md](../AGENT.md) for the format).

## 2026-12-28 · S00 · Project scaffold

- Set up the repository: roadmap of 60 daily slices, agent rules, architecture decision records, and CI.
- Chose FastAPI + Postgres (with row-level security for tenant isolation) + Celery/Redis, recorded in docs/decisions.
- Built the daily automation: a scheduled workflow runs Claude Code on the next slice, CI gates the merge, and failures are logged instead of stalling.
- Tested the roadmap bookkeeping script that the automation depends on.

## 2026-12-29 · S01 · FastAPI app skeleton and health endpoints

- Added the web app itself: an `create_app()` factory, `/healthz` (is the process alive) and `/readyz` (are its dependencies ready), plus auto-generated docs at `/docs`. `make dev` starts it.
- Readiness checks are plain async functions passed into the factory, so later slices (database, Redis) just register themselves; a failing or slow check returns 503 with per-check status.
- Version comes from package metadata so it is never hand-maintained in two places.
- Tested through the HTTP API with httpx `ASGITransport`, including a failing-check case.

## 2026-12-29 · S01 · FastAPI app skeleton and health endpoints (skipped)

- Slice S01 was skipped and moves to the blocker list: CI still failing after 3 fix attempts (https://github.com/NandithReddy/assay/actions/runs/52436958228).
- The pipeline continues with the next slice tomorrow so the schedule does not stall.

## 2026-12-30 · S02 · Settings, structured logging and request IDs

- Added one typed `Settings` class (env vars prefixed `ASSAY_`, `.env.example` committed) and structured logging: JSON in prod, readable console output in dev, level taken from settings.
- Every request gets an `X-Request-ID` (reused from the caller if it looks safe, otherwise generated), echoed in the response and attached to every log line via structlog context variables.
- The middleware is plain ASGI rather than Starlette's `BaseHTTPMiddleware`, so context variables propagate reliably.
- Tested through the HTTP API: header generation/propagation/rejection of unsafe IDs, JSON vs console output, level filtering and settings validation.

## 2026-12-31 · S03 · Docker image and docker-compose stack

- Added a Dockerfile that packages the API into a small image, and a compose file that starts the API with PostgreSQL 16 and Redis 7 using one command (`docker compose -f deploy/docker-compose.yml up --build`).
- Design: a multi-stage build (uv installs locked dependencies in a builder, only the virtualenv is copied into a slim runtime), runs as a non-root user, and the HEALTHCHECK uses Python's stdlib so no curl is needed. Compose waits for database and Redis health before starting the API; data sits in named volumes.
- `make build` now builds the image as well as the Python package; the README documents the compose workflow.
- Tested with static tests on the Dockerfile/compose/Makefile, plus a manual run: the image built, reported healthy and ran as uid 10001.

## 2027-01-01 · S04 · Async database layer and Alembic

- Added the async SQLAlchemy engine and session factory (configured by `ASSAY_DATABASE_URL`), a per-request FastAPI session dependency, and Alembic set up for async with a baseline migration (enables `pgcrypto`); `make migrate` applies it.
- `/readyz` now includes a `db` check (a `SELECT 1`) whenever a database URL is configured; without one the app still starts, so existing tests and tooling stay light.
- Tested against a real Postgres 16 started by testcontainers: upgrade → downgrade → upgrade, the session dependency, readiness OK, and readiness 503 when the database is unreachable.
- Deferred: the Docker image does not yet ship `migrations/`; a container-side migrate step comes with a later deployment slice.

## 2027-01-02 · S05 · Error model, pagination and API versioning

- Every failure (not found, bad input, unexpected crash) now comes back in one standard JSON error format (RFC 9457 problem+json), and crashes never leak stack traces or internal messages.
- Added an opaque cursor pagination helper (encode/decode, limit 1..200) and a `/v1` router where all product endpoints will live; health probes stay unversioned. See ADR 0009.
- Tested through the HTTP API (500, 404, 405, 422, custom errors, request ID echo) plus unit tests for cursor round-trip, malformed cursors and limit bounds.
