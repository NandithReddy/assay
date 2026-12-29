# Daily log

Plain-English record of what changed each day and why. Newest entries at the bottom. Written by the daily pipeline (see [AGENT.md](../AGENT.md) for the format).

## 2026-12-28 · S00 · Project scaffold

- Set up the repository: roadmap of 60 daily slices, agent rules, architecture decision records, and CI.
- Chose FastAPI + Postgres (with row-level security for tenant isolation) + Celery/Redis, recorded in docs/decisions.
- Built the daily automation: a scheduled workflow runs Claude Code on the next slice, CI gates the merge, and failures are logged instead of stalling.
- Tested the roadmap bookkeeping script that the automation depends on.
