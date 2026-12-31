"""Static checks on the deployment files (no Docker daemon needed)."""

from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
DOCKERFILE = (ROOT / "deploy/docker/api.Dockerfile").read_text()
COMPOSE = yaml.safe_load((ROOT / "deploy/docker-compose.yml").read_text())


def test_dockerfile_is_multistage_uv_with_nonroot_user_and_healthcheck() -> None:
    assert DOCKERFILE.count("\nFROM ") + DOCKERFILE.startswith("FROM ") >= 2
    assert "astral-sh/uv" in DOCKERFILE
    assert "uv sync --locked" in DOCKERFILE
    assert "slim" in DOCKERFILE
    assert "HEALTHCHECK" in DOCKERFILE
    user_lines = [ln for ln in DOCKERFILE.splitlines() if ln.startswith("USER ")]
    assert user_lines
    assert user_lines[-1].split()[1] not in {"root", "0"}


def test_compose_services_have_healthchecks() -> None:
    services = COMPOSE["services"]
    assert {"api", "postgres", "redis"} <= set(services)
    assert services["postgres"]["image"].startswith("postgres:16")
    assert services["redis"]["image"].startswith("redis:7")
    assert "healthcheck" in services["postgres"]
    assert "healthcheck" in services["redis"]


def test_compose_uses_named_volumes_and_waits_for_dependencies() -> None:
    services = COMPOSE["services"]
    assert {"postgres_data", "redis_data"} <= set(COMPOSE["volumes"])
    assert any(v.startswith("postgres_data:") for v in services["postgres"]["volumes"])
    assert any(v.startswith("redis_data:") for v in services["redis"]["volumes"])
    deps = services["api"]["depends_on"]
    assert deps["postgres"]["condition"] == "service_healthy"
    assert deps["redis"]["condition"] == "service_healthy"


def test_makefile_build_builds_image() -> None:
    makefile = (ROOT / "Makefile").read_text()
    assert "docker build" in makefile
    assert "build: docker-build" in makefile
