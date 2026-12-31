# Assay

**A multi-tenant platform for evaluating and observing LLM applications.** Teams send traces from their LLM apps, version prompts and datasets, run evaluations (deterministic checks and LLM-as-judge), compare experiments, and track cost, latency and quality over time.

> **Built with AI assistance.** This project is developed by an autonomous daily pipeline: a scheduled GitHub Actions workflow runs [Claude Code](https://code.claude.com/docs/en/github-actions) against the next slice in [ROADMAP.md](ROADMAP.md), and the result merges only after CI passes. The owner (Nandith Reddy) designed the plan and architecture and reviews the finished project. [docs/daily-log.md](docs/daily-log.md) records every change in plain English, and [docs/decisions/](docs/decisions/) records why each design choice was made.

## Status

Under active development. Progress: see the checkboxes in [ROADMAP.md](ROADMAP.md). Skipped work: [docs/blockers.md](docs/blockers.md).

## Architecture

```
            ┌──────────────┐   OTLP / batch JSON    ┌──────────────────────────┐
 LLM apps ──┤  Python SDK  ├───────────────────────►│  API (FastAPI, /v1)      │
            └──────────────┘    API-key auth        │  JWT + API keys, RBAC    │
                                                    │  rate limits, audit log  │
 Browser ──► Next.js dashboard ────────────────────►│                          │
                                                    └───────┬──────────┬───────┘
                                                            │          │ enqueue
                                                            ▼          ▼
                                            ┌─────────────────┐   ┌──────────┐
                                            │ PostgreSQL 16   │◄──┤ Celery   │  ingest, eval runs,
                                            │ row-level       │   │ workers  │  online evals, alerts,
                                            │ security/tenant │   └────┬─────┘  retention
                                            └─────────────────┘        │
                                                            Redis ◄────┘ (broker, rate limits)

 Telemetry: OpenTelemetry traces → OTLP · Prometheus /metrics → Grafana · structured JSON logs
```

| Concern | Choice | Why (ADR) |
|---|---|---|
| API | Python 3.13, FastAPI, Pydantic v2 | [0001](docs/decisions/0001-stack-and-repo-layout.md) |
| Data | PostgreSQL 16, SQLAlchemy 2 (async), Alembic | [0001](docs/decisions/0001-stack-and-repo-layout.md) |
| Tenancy | Shared schema + `org_id` + Postgres row-level security | [0002](docs/decisions/0002-multi-tenancy-with-row-level-security.md) |
| Async work | Celery + Redis | [0003](docs/decisions/0003-async-work-with-celery-and-redis.md) |
| Auth | argon2id, short-lived JWT + rotating refresh tokens, hashed API keys | [0004](docs/decisions/0004-authentication-and-api-keys.md) |
| Tests | pytest + testcontainers (real Postgres/Redis), fake LLM provider | [0005](docs/decisions/0005-testing-strategy.md) |
| Automation | Claude Code GitHub Action on a Claude subscription | [0006](docs/decisions/0006-autonomous-daily-pipeline.md) |
| UI | Next.js + TypeScript | added in Phase 4 |

### Repository layout (target)

```
src/assay/          API, domain, workers (single Python package)
migrations/         Alembic migrations
sdk/python/         client SDK (separate package)
web/                Next.js dashboard
deploy/             Dockerfiles, docker-compose, Helm chart, Grafana
docs/               ADRs, daily log, blockers, runbooks
scripts/automation/ daily pipeline helpers (not product code)
```

## Local setup

Requirements: [uv](https://docs.astral.sh/uv/), Docker, GNU make. Node 22 + pnpm once `web/` exists.

```bash
make install   # uv sync
make lint      # ruff + mypy
make test      # pytest (spins up Postgres/Redis containers when needed)
make build     # package build + the API Docker image (assay-api:dev)
```

### Run the stack with Docker Compose

```bash
docker compose -f deploy/docker-compose.yml up --build
curl localhost:8000/healthz   # {"status": "ok"}
```

This starts the API (port 8000), PostgreSQL 16 and Redis 7, each with a healthcheck; the API waits for both to be healthy. Data lives in the named volumes `postgres_data` and `redis_data` (`docker compose -f deploy/docker-compose.yml down -v` removes them). The credentials in the compose file are development-only placeholders. Environment variables use the `ASSAY_` prefix; see [.env.example](.env.example).

## How the daily pipeline works

1. **Every day at 00:30 UTC** (7:30 PM EST / 8:30 PM EDT), [.github/workflows/daily-slice.yml](.github/workflows/daily-slice.yml) picks the first unchecked slice in `ROADMAP.md` and opens an issue for it.
2. Claude Code implements it on `feature/<slice-id>-<slug>`, following [AGENT.md](AGENT.md), and runs `make lint test build` itself.
3. The workflow opens a PR and runs CI. If CI is green, it ticks the roadmap box and squash-merges.
4. If CI fails, Claude gets the failure log and up to 3 fix attempts. After that the slice is logged in `docs/blockers.md`, marked `[!]`, and the next run moves on.
5. After the last slice the workflow tags `v1.0.0`, opens a "Project complete, ready for review" issue and disables itself.

## License

MIT
