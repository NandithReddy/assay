# Roadmap

One slice per daily run. Each slice is sized to finish (code + tests + green `make lint test build`) in a single session on a Claude Pro plan.

Marks: `[ ]` todo · `[x]` merged · `[!]` skipped (see [docs/blockers.md](docs/blockers.md)). The automation reads this file, so keep the `- [ ] Sxx · Title` format exactly.

Every slice also requires: tests proving the criteria, a daily-log entry, and Conventional Commits.

## Phase 0 · Foundation

- [!] S01 · FastAPI app skeleton and health endpoints
  - `assay.main:create_app()` factory; `uvicorn` entry point via `make dev`
  - `GET /healthz` (liveness) and `GET /readyz` (readiness, pluggable checks) return JSON
  - OpenAPI available at `/docs`; app version from package metadata
  - Tests use httpx `ASGITransport`
- [ ] S02 · Settings, structured logging and request IDs
  - `assay.config.Settings` (pydantic-settings, `ASSAY_` prefix, `.env.example` committed)
  - structlog JSON logs in prod, console logs in dev; log level from settings
  - Middleware sets/propagates `X-Request-ID` and binds it to every log line
- [ ] S03 · Docker image and docker-compose stack
  - Multi-stage `deploy/docker/api.Dockerfile` (uv, slim, non-root user, HEALTHCHECK)
  - `deploy/docker-compose.yml`: api, postgres:16, redis:7 with healthchecks and named volumes
  - `make build` also builds the image; README documents `docker compose up`
- [ ] S04 · Async database layer and Alembic
  - Async SQLAlchemy engine/session factory from settings; session dependency for FastAPI
  - Alembic configured for async, `migrations/` with a baseline revision; `make migrate`
  - pytest fixture starts Postgres via testcontainers and applies migrations; `/readyz` checks the DB
  - Test: upgrade → downgrade → upgrade succeeds
- [ ] S05 · Error model, pagination and API versioning
  - RFC 9457 problem+json for HTTP, validation and unhandled errors (no stack traces leaked)
  - Opaque cursor pagination helper (encode/decode, limit bounds) with unit tests
  - All product routes mounted under `/v1`
- [ ] S06 · Tracing and metrics for the platform itself
  - OpenTelemetry instrumentation for FastAPI and SQLAlchemy; OTLP exporter toggled by settings (off in tests)
  - Prometheus `GET /metrics`: request count, latency histogram, in-flight gauge (RED metrics)
  - ADR on self-observability choices

## Phase 1 · Identity and tenancy

- [ ] S07 · User model and password hashing
  - `users` table (UUID PK, unique normalized email, timestamps) + migration
  - argon2id hashing service with rehash-on-login support; repository layer
- [ ] S08 · Sign-up endpoint
  - `POST /v1/auth/signup` with email validation and password policy (length, breached-pattern basics)
  - Duplicate email → 409 problem+json without leaking timing differences
- [ ] S09 · Login with JWT access and rotating refresh tokens
  - `POST /v1/auth/login`, `/refresh`, `/logout`; access TTL 15 min, refresh 30 days
  - Refresh tokens stored hashed; rotation on every use; reuse of a rotated token revokes the family
  - Signing key from settings; tests cover expiry, tampering and reuse detection
- [ ] S10 · Current user and auth dependency
  - Reusable `current_user` dependency; `GET /v1/me`
  - 401 for missing/invalid/expired tokens with `WWW-Authenticate` header
- [ ] S11 · Organizations and memberships
  - `organizations`, `memberships(role: owner|admin|member|viewer)` + migration
  - `POST /v1/orgs` (creator becomes owner), `GET /v1/orgs`, `GET /v1/orgs/{id}`
- [ ] S12 · RBAC policy layer
  - Central permission matrix (role → actions) and `require(permission)` dependency resolving org from path
  - Table-driven tests for every role × action; last owner cannot be demoted or removed
- [ ] S13 · Invitations and email outbox
  - Invite by email with role, expiring single-use token; accept/revoke/list endpoints
  - `email_outbox` table + console sender (pluggable interface), no real email provider
- [ ] S14 · Tenant isolation with Postgres row-level security
  - Non-superuser app role; `SET LOCAL app.org_id` per request/transaction
  - RLS policies on all tenant tables; ADR 0002 updated with implementation notes
  - Cross-tenant tests: org A can never read or write org B rows, even with crafted IDs
- [ ] S15 · API keys
  - Org-scoped keys `ask_<prefix>_<secret>`; only a hash stored; shown once on creation
  - Scopes (`ingest`, `read`, `admin`), last-used timestamp, revoke; API-key auth dependency
- [ ] S16 · Rate limiting and audit log
  - Redis sliding-window limiter per API key and per user; 429 with `Retry-After`
  - `audit_events` table; record logins, role changes, key creation/revocation, invites
  - `GET /v1/orgs/{id}/audit-events` (admin+), paginated

## Phase 2 · Trace ingestion

- [ ] S17 · Projects
  - Org-scoped `projects` CRUD with RBAC; unique slug per org; soft delete
- [ ] S18 · Trace and span data model
  - `traces`, `spans` (parent id, kind, name, status, start/end, input/output, attributes JSONB, model, tokens, cost)
  - Indexes for time-range and project queries; repository layer; migration test
- [ ] S19 · Batch ingestion endpoint
  - `POST /v1/ingest` (API key, `ingest` scope): batch of traces/spans, Pydantic validation, payload size limit
  - `Idempotency-Key` support; partial-success response listing rejected items
- [ ] S20 · Celery worker and async ingestion
  - Celery app (Redis broker), worker entry point and compose service
  - Ingestion enqueues and the worker persists; retries with exponential backoff; eager mode in tests
- [ ] S21 · Dead-letter handling and worker metrics
  - Failed-after-retries messages go to a `dead_letters` table with reason; replay command
  - Worker Prometheus metrics (processed, failed, latency); poison-message test
- [ ] S22 · Token and cost accounting
  - Model pricing catalog (seed data, per-org overrides) and cost computation per span
  - Trace rollups: total tokens, cost, latency
- [ ] S23 · Python SDK client
  - `sdk/python` package `assay-sdk`: client with background batching, flush on exit, retries, timeouts
  - Own tests (no network: mock transport); `make test` runs them
- [ ] S24 · SDK tracing decorator and context propagation
  - `@observe` decorator and context manager; nested spans via contextvars; sync and async functions
  - Example script under `sdk/python/examples/`
- [ ] S25 · OTLP/HTTP ingestion
  - `POST /v1/otlp/v1/traces` accepting protobuf and JSON
  - Map OpenTelemetry GenAI semantic conventions (model, tokens, prompts) to spans
- [ ] S26 · Trace query API
  - `GET /v1/projects/{id}/traces` with filters (time range, name, status, tags, metadata key/value)
  - Cursor pagination, sort by start time; query-count test (no N+1)
- [ ] S27 · Trace detail and full-text search
  - `GET /v1/traces/{id}` returns the span tree with rollups
  - Postgres `tsvector` search over inputs/outputs with a GIN index

## Phase 3 · Evaluation

- [ ] S28 · Datasets and items
  - Org/project-scoped datasets with items (input, expected output, metadata) CRUD
- [ ] S29 · Dataset import, export and versions
  - JSONL/CSV import (large files processed by worker), export endpoint
  - Immutable dataset version snapshots referenced by eval runs
- [ ] S30 · Prompt registry
  - Prompts with immutable versions and movable labels (`production`, `staging`)
  - Template variable rendering with validation of missing variables
- [ ] S31 · Encrypted provider credentials
  - Org secrets for LLM providers, envelope-encrypted (data key + master key from settings)
  - Never returned by the API (only masked hint); rotation of master key documented and tested
- [ ] S32 · LLM provider abstraction and fake provider
  - `assay.llm` interface (complete, structured output, usage); deterministic `fake` provider for tests
  - OpenAI-compatible adapter (httpx, retries, timeouts); tests with `respx`
- [ ] S33 · Anthropic adapter
  - Messages API adapter with usage and latency capture; error mapping to domain errors; `respx` tests
- [ ] S34 · Scorer framework and deterministic scorers
  - Scorer interface (score, pass/fail, explanation) and registry
  - exact match, contains, regex, JSON-schema valid, numeric tolerance
- [ ] S35 · LLM-as-judge scorer
  - Rubric templates, structured verdict parsing with fallback, judge result caching
  - Tested only against the fake provider
- [ ] S36 · Eval run definition
  - `POST /v1/projects/{id}/eval-runs`: dataset version × prompt version × model × scorers
  - Validation of every reference; run states (queued, running, succeeded, failed, cancelled)
- [ ] S37 · Eval run execution
  - Worker fans out per item with a per-org concurrency limit; progress tracking; cancellation
  - Retries per item without re-running finished items
- [ ] S38 · Eval results and aggregates
  - Per-item results API; aggregates per scorer (mean, pass rate, 95% CI)
- [ ] S39 · Experiment comparison
  - `GET /v1/eval-runs/compare?a=&b=`: per-scorer deltas, regressed and improved items
- [ ] S40 · Online evals and human feedback
  - Sampling rules on incoming traces run scorers asynchronously
  - Feedback API (thumbs/score + comment) on traces and eval results

## Phase 4 · Dashboard (web/)

- [ ] S41 · Next.js app skeleton
  - `web/` Next.js + TypeScript (strict) + Tailwind; ESLint, Vitest; `make web-ci`
  - API client generated from the OpenAPI schema; Dockerfile for web; compose service
- [ ] S42 · Auth pages
  - Sign-up, login, logout; token refresh handling; protected-route redirect
- [ ] S43 · App shell
  - Org and project switcher, navigation, empty states, error boundary
- [ ] S44 · Organization settings
  - Members list, role changes, invites (RBAC-aware UI)
- [ ] S45 · Traces list
  - Filterable, paginated table with search and time-range picker
- [ ] S46 · Trace detail
  - Span waterfall, inputs/outputs viewer, token and cost breakdown
- [ ] S47 · Datasets and prompts UI
  - Browse/edit datasets and items; prompt versions with diff and label management
- [ ] S48 · Eval runs UI
  - Create run form, live progress, results table with per-item drill-down
- [ ] S49 · Comparison view
  - Side-by-side run comparison with regressed/improved items highlighted
- [ ] S50 · Dashboards, API keys and audit pages
  - Cost, latency p50/p95 and error-rate charts per project; API key management; audit log viewer

## Phase 5 · Hardening and release

- [ ] S51 · End-to-end tests
  - `e2e/` Playwright suite against the compose stack: sign up → create project → ingest via SDK → see trace
  - `make e2e`
- [ ] S52 · CI regression gate
  - `assay` CLI command that runs an eval and exits non-zero on score regression vs a baseline run
  - Reusable composite action under `actions/eval-gate/` with docs and an example
- [ ] S53 · Alerts and signed webhooks
  - Alert rules (error rate, cost, score drop) evaluated by Celery beat
  - Webhook deliveries signed with HMAC-SHA256, retries with backoff, delivery log
- [ ] S54 · Usage quotas
  - Per-org monthly limits (spans, eval items); 429 problem+json when exceeded; usage endpoint
- [ ] S55 · Data retention and org deletion
  - Configurable retention per project (worker job); full org deletion with verified cascade
- [ ] S56 · Security hardening
  - Security headers, strict CORS from settings, password reset flow with single-use tokens
  - `pip-audit` (and `pnpm audit` if web exists) in `make lint`; `make sbom`; `docs/security/threat-model.md`
- [ ] S57 · Load test and ingestion performance
  - Locust scenario for ingestion; bulk inserts; documented before/after numbers in `docs/perf.md`
- [ ] S58 · Operational dashboards and runbook
  - Prometheus + Grafana in compose with provisioned dashboards; `docs/runbook.md` (alerts, on-call steps)
- [ ] S59 · Helm chart and release images
  - `deploy/helm/assay` (api, worker, web, migration job, probes, resources); `helm lint` in `make lint`
  - `make release-images REGISTRY=… VERSION=…` builds and pushes all images (used by the release workflow)
- [ ] S60 · Documentation site and final polish
  - MkDocs site: architecture, API reference, SDK guide, deployment; CHANGELOG.md
  - Resolve `[partial]` items where feasible; README final pass; ready to tag v1.0.0
