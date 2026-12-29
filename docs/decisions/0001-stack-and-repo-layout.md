# 0001. Stack and repository layout

- Status: accepted
- Date: 2026-12-28

## Context
Assay needs a typed, async HTTP API, a relational store with strong consistency for tenancy and RBAC, background processing, and a web UI. It is built by an autonomous agent in small daily slices, so the codebase must be conventional and easy to navigate.

## Decision
- **Python 3.13 + FastAPI + Pydantic v2** for the API. FastAPI is async-native and generates OpenAPI from types, which the TypeScript client is generated from.
- **PostgreSQL 16 + SQLAlchemy 2 (async) + Alembic.** One proven database covers relational data, JSONB attributes, full-text search, and row-level security.
- **uv** for Python dependency and lockfile management. **Make** targets form the CI contract.
- **Single Python package** (`src/assay`) for API and workers, with the SDK as a separate package in `sdk/python`, and the dashboard in `web/` (Next.js).
- Layering: `api` → `services` → `repositories`.

## Consequences
One language for the backend keeps slices small. A columnar store (e.g. ClickHouse) would scale trace analytics further. That is deliberately deferred; the repository layer keeps the swap possible.
