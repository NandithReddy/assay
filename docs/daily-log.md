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
