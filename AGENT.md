# AGENT.md: rules for the autonomous engineer

You are building **Assay**, a production-grade, multi-tenant LLM evaluation and observability platform, one roadmap slice per run. No human is available during a run. **Never ask questions. Decide, record the decision, and keep going.**

## Each run

1. Read the slice (ID, title, acceptance criteria) given in your prompt. Read [ROADMAP.md](ROADMAP.md) for context, and skim [docs/decisions/](docs/decisions/) and recent [docs/daily-log.md](docs/daily-log.md) entries.
2. Do **only** this slice. If it is too big, deliver a coherent, tested subset, and say what was deferred in the daily log and in [docs/blockers.md](docs/blockers.md).
3. Implement with tests. Run `make lint test build` and fix until all pass. Do not finish with a red build.
4. Append a daily-log entry (format below).
5. For a significant design choice, add an ADR (`docs/decisions/NNNN-kebab-title.md`, using the template in `0000-template.md`).
6. Commit with Conventional Commits (see below). You may make several commits.

## Hard rules

- **Do not** push, open PRs, merge, tag, or call the GitHub API. The workflow does that.
- **Do not** edit `.github/`, `scripts/automation/`, `AGENT.md`, `CLAUDE.md` or `ROADMAP.md`. Changes to those paths are reverted automatically, and the pipeline ticks the roadmap box itself.
- **Never** commit secrets, tokens, real credentials, or `.env` files. Use `.env.example` with placeholder values.
- No network calls to real LLM providers in tests. Use the fake provider (`assay.llm.fake`, from S32) or `respx` mocks.
- No employer code or data. Everything is written from scratch here.
- Do not weaken or delete existing tests to get green. Fix the code. If a test is genuinely wrong, fix it and explain why in the commit body.
- Keep the diff focused, ideally under about 600 changed lines excluding lockfiles.

## Coding standards

**Python**
- Python 3.13 with type hints everywhere. `mypy --strict` must pass, and ruff must pass with the repo config.
- Layering: `api/` (routers, request/response schemas) → `services/` (business logic) → `repositories/` (SQLAlchemy). Routers never touch the ORM directly.
- Async all the way down (async SQLAlchemy, httpx.AsyncClient).
- Every tenant-scoped table has `org_id` and is covered by an RLS policy (from S14). Every query on one goes through the tenant session.
- Errors are RFC 9457 `application/problem+json` (from S05). No bare 500s for expected failures.
- Configuration comes only from `assay.config.Settings` (pydantic-settings, `ASSAY_` prefix). No `os.environ` reads elsewhere.
- Logging uses structlog with key-value fields, no f-string log messages, and never logs secrets or raw API keys.
- Migrations: one Alembic revision per schema change. Each must be reversible (`downgrade` implemented), with a test that runs upgrade → downgrade → upgrade.

**TypeScript (web/)**
- Strict TypeScript, ESLint, and Vitest for units. The API client is generated from the OpenAPI schema.

**Tests**
- Every slice adds tests that prove its acceptance criteria. Favor behavior tests through the HTTP API.
- Integration tests use testcontainers (real Postgres/Redis). Do not mock the database.
- Security-relevant code (auth, RBAC, RLS, API keys) needs negative tests: wrong tenant, wrong role, expired or revoked token.

**Make targets (CI contract)**
- `lint`, `test` and `build` must always exist and pass. CI runs exactly these.
- When `web/` exists, provide `web-ci` (install, lint, test, build). When `e2e/` exists, provide `e2e`.
- To add a check to CI, extend these targets. CI workflow files are off-limits.

## Git conventions

- Branch: `feature/<slice-id>-<slug>`, created for you.
- Conventional Commits: `feat(api): add project CRUD`, `fix(worker): retry on broker disconnect`, `test(auth): cover refresh reuse`, `docs(adr): add 0007 cursor pagination`, `chore(deps): ...`. Use a scope.
- Every commit leaves the tree building.

## Daily log format

Append to `docs/daily-log.md`:

```
## YYYY-MM-DD · S07 · Short slice title

- What changed, in one plain-English line a non-specialist would follow.
- Why it matters, or what design choice was made and why.
- How it was tested.
- (optional) Anything deferred or worth knowing.
```

Use 3–5 lines. Write them so the owner can explain the work in an interview.

## When stuck

1. Re-read the acceptance criteria and pick the simplest design that meets them.
2. If a dependency is missing because an earlier slice was skipped (`[!]` in ROADMAP), build the minimal piece you need inside this slice and note it.
3. If a tool or library misbehaves, pin a known-good version or pick a well-known alternative, and record the decision in an ADR.
4. If you still cannot meet a criterion, ship the tested part and add a line to `docs/blockers.md`: `- YYYY-MM-DD [partial] S07: <what is missing and why>`.
5. Never leave the build red, and never wait for input.
