# 0003. Asynchronous work with Celery and Redis

- Status: accepted
- Date: 2026-12-28

## Context
Ingestion bursts, eval runs that fan out to hundreds of LLM calls, online evals, alerts, and retention jobs must not run in the request path.

## Decision
**Celery** with **Redis** as broker. Redis is also used for rate limiting. Tasks are idempotent, retry with exponential backoff, and land in a dead-letter table after the final retry. Tests run tasks in eager mode, plus a few integration tests with a real broker.

Alternatives considered: arq or Dramatiq (lighter, smaller ecosystem), and a Postgres-backed queue (fewer moving parts, weaker throughput under fan-out).

## Consequences
A well-known, interview-recognizable stack with mature retry, scheduling (beat) and monitoring. Celery's async support is limited, so tasks call async code through a small runner helper.
