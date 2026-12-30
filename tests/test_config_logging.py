import json

import httpx
import pytest
import structlog
from fastapi import FastAPI

from assay.config import Settings
from assay.main import create_app


def make_client(settings: Settings) -> tuple[FastAPI, httpx.AsyncClient]:
    app = create_app(settings=settings)
    return app, httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://t")


def test_settings_env_prefix(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("ASSAY_ENV", "prod")
    monkeypatch.setenv("ASSAY_LOG_LEVEL", "DEBUG")
    s = Settings()
    assert s.env == "prod"
    assert s.log_level == "DEBUG"
    assert s.json_logs is True


def test_settings_invalid_level(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("ASSAY_LOG_LEVEL", "LOUD")
    with pytest.raises(ValueError, match="log_level"):
        Settings()


def test_json_override() -> None:
    assert Settings(env="dev", log_json=True).json_logs is True
    assert Settings(env="dev").json_logs is False


async def test_request_id_generated_and_echoed() -> None:
    _, c = make_client(Settings())
    async with c:
        r = await c.get("/healthz")
    assert len(r.headers["X-Request-ID"]) == 32


async def test_request_id_propagated() -> None:
    _, c = make_client(Settings())
    async with c:
        r = await c.get("/healthz", headers={"X-Request-ID": "abc-123"})
    assert r.headers["X-Request-ID"] == "abc-123"


async def test_unsafe_request_id_replaced() -> None:
    _, c = make_client(Settings())
    async with c:
        r = await c.get("/healthz", headers={"X-Request-ID": "bad id\twith spaces"})
    assert r.headers["X-Request-ID"] != "bad id\twith spaces"


async def test_json_logs_carry_request_id(capsys: pytest.CaptureFixture[str]) -> None:
    app, c = make_client(Settings(env="prod", log_level="INFO"))

    @app.get("/log")
    async def log_route() -> dict[str, str]:
        structlog.get_logger().info("hello", key="value")
        structlog.get_logger().debug("hidden")
        return {}

    async with c:
        await c.get("/log", headers={"X-Request-ID": "rid-1"})
    lines = [json.loads(x) for x in capsys.readouterr().out.splitlines() if x.startswith("{")]
    assert len(lines) == 1
    assert lines[0]["event"] == "hello"
    assert lines[0]["request_id"] == "rid-1"
    assert lines[0]["level"] == "info"


async def test_console_logs_in_dev(capsys: pytest.CaptureFixture[str]) -> None:
    app, c = make_client(Settings(env="dev", log_level="DEBUG"))

    @app.get("/log")
    async def log_route() -> dict[str, str]:
        structlog.get_logger().debug("hello-dev")
        return {}

    async with c:
        await c.get("/log", headers={"X-Request-ID": "rid-2"})
    out = capsys.readouterr().out
    assert "hello-dev" in out
    assert "rid-2" in out
    assert not out.lstrip().startswith("{")
