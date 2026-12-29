# Instructions for AI coding assistants

The canonical rules live in [AGENT.md](../AGENT.md). Read it before changing anything. In short:

- One roadmap slice per change. Follow the acceptance criteria in [ROADMAP.md](../ROADMAP.md).
- Python 3.13, FastAPI, async SQLAlchemy 2 and Alembic. Use the layering `api/` → `services/` → `repositories/`.
- Tests are required. Integration tests use testcontainers, with no mocked databases and no real LLM calls.
- `make lint test build` must pass. CI runs exactly those targets.
- Branches are named `feature/<slice-id>-<slug>`. Use Conventional Commits. PRs are small and squash-merged.
- Never commit secrets. Never edit `.github/`, `scripts/automation/`, `AGENT.md` or `CLAUDE.md`.
- When stuck, ship the tested subset, log the gap in `docs/blockers.md`, and never leave the build red.
