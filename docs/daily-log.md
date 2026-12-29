# Daily log

Plain-English record of what changed each day and why. Newest entries at the bottom. Written by the daily pipeline (see [AGENT.md](../AGENT.md) for the format).

## 2026-12-28 · S00 · Project scaffold

- Set up the repository: roadmap of 60 daily slices, agent rules, architecture decision records, and CI.
- Chose FastAPI + Postgres (with row-level security for tenant isolation) + Celery/Redis, recorded in docs/decisions.
- Built the daily automation: a scheduled workflow runs Claude Code on the next slice, CI gates the merge, and failures are logged instead of stalling.
- Tested the roadmap bookkeeping script that the automation depends on.

## 2026-12-29 · S01 · FastAPI app skeleton and health endpoints

- Added the web app itself: `create_app()` factory, `/healthz` (is the process alive) and `/readyz` (are its dependencies usable), plus `/docs`, with `make dev` to run it.
- Readiness checks are a small registry of named async functions, so later slices (database, Redis) plug in without touching the endpoint. Failures return 503 and only "fail", never the error text, to avoid leaking internals.
- Tested through the HTTP API with httpx `ASGITransport`: healthy, failing-check, docs and OpenAPI version cases.
- The app version is read from package metadata, so it matches what gets built.
