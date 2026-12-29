# 0005. Testing strategy

- Status: accepted
- Date: 2026-12-28

## Context
An autonomous agent merges code without human review. The tests are the reviewer.

## Decision
- **Behavior tests through the HTTP API** are the default. Unit tests cover pure logic (pagination, scorers, pricing).
- **testcontainers** provide real Postgres and Redis. The database is never mocked, because RLS and migrations must be exercised for real.
- **No real LLM calls in CI.** A deterministic fake provider and `respx` HTTP mocks are used. This also means CI needs no secrets.
- Security code needs negative tests: wrong tenant, wrong role, expired or revoked credentials.
- CI runs `make lint test build` (plus `web-ci` and `e2e` once those exist). That is the merge gate.

## Consequences
CI is slower than with mocks (container start-up), but a green build means much more. Tests must stay deterministic, since a flaky test blocks the daily pipeline.
