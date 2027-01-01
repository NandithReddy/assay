# 0008. Async database layer and migrations

- Status: accepted
- Date: 2027-01-01

## Context
Later slices need Postgres access from async code and reversible schema changes.

## Decision
- SQLAlchemy 2 async with asyncpg; engine and session factory live on `app.state`, created only when `ASSAY_DATABASE_URL` is set. `get_session` yields one session per request.
- `/readyz` gets a `db` check automatically when a database is configured.
- Alembic uses an async `env.py` reading the URL from `Settings` (or `sqlalchemy.url` when set programmatically, as tests do). Revisions use sequential ids (`0001`, ...).
- Tests use a session-scoped testcontainers Postgres 16; no database mocking.

## Consequences
Tenant-scoped sessions and RLS (S14) will wrap `get_session`. Migrations are not yet in the Docker image.
