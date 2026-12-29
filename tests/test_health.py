from collections.abc import AsyncIterator

import httpx
import pytest

import assay
from assay.main import create_app


@pytest.fixture
async def client() -> AsyncIterator[httpx.AsyncClient]:
    app = create_app()
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="http://test"
    ) as c:
        c.app = app  # type: ignore[attr-defined]
        yield c


async def test_healthz(client: httpx.AsyncClient) -> None:
    r = await client.get("/healthz")
    assert r.status_code == 200
    assert r.json() == {"status": "ok", "version": assay.__version__}


async def test_readyz_without_checks_is_ready(client: httpx.AsyncClient) -> None:
    r = await client.get("/readyz")
    assert r.status_code == 200
    assert r.json() == {"status": "ok", "checks": {}}


async def test_readyz_reports_failing_check(client: httpx.AsyncClient) -> None:
    async def good() -> None: ...

    async def bad() -> None:
        raise ConnectionError("db down")

    registry = client.app.state.readiness  # type: ignore[attr-defined]
    registry.register("good", good)
    registry.register("bad", bad)
    r = await client.get("/readyz")
    assert r.status_code == 503
    assert r.json() == {"status": "unavailable", "checks": {"good": "ok", "bad": "fail"}}
    assert "db down" not in r.text


async def test_docs_and_openapi_version(client: httpx.AsyncClient) -> None:
    assert (await client.get("/docs")).status_code == 200
    schema = (await client.get("/openapi.json")).json()
    assert schema["info"]["version"] == assay.__version__
    assert "/healthz" in schema["paths"]
    assert "/readyz" in schema["paths"]
