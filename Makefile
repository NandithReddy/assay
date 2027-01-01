# CI calls these targets; extend them, don't bypass them.
# Contract (see AGENT.md): lint, test, build must exist and pass.
# Optional targets picked up by CI when their folders exist: web-ci (web/), e2e (e2e/).

.PHONY: install dev lint format test build docker-build migrate

IMAGE ?= assay-api:dev

install:
	uv sync --locked

dev:
	uv run uvicorn assay.main:create_app --factory --reload

lint:
	uv run ruff check .
	uv run ruff format --check .
	uv run mypy

format:
	uv run ruff check --fix .
	uv run ruff format .

migrate:
	uv run alembic upgrade head

test:
	uv run pytest

build: docker-build
	uv build

docker-build:
	docker build -f deploy/docker/api.Dockerfile -t $(IMAGE) .
