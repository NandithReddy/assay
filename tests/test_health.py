from collections.abc import AsyncIterator

import httpx
import pytest

import assay
from assay.main import create_app


def client_for(**checks: object) -> httpx.AsyncClient:
    app = create_app(checks)  # type: ignore[arg-type]
    return httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test")


@pytest.fixture
async def client() -> AsyncIterator[httpx.AsyncClient]:
    async with client_for() as c:
        yield c


async def test_healthz(client: httpx.AsyncClient) -> None:
    r = await client.get("/healthz")
    assert r.status_code == 200
    assert r.json() == {"status": "ok", "version": assay.__version__}


async def test_readyz_without_checks_is_ready(client: httpx.AsyncClient) -> None:
    r = await client.get("/readyz")
    assert r.status_code == 200
    assert r.json() == {"status": "ok", "checks": {}}


async def test_readyz_reports_failing_check() -> None:
    async def good() -> None:
        return None

    async def bad() -> None:
        raise RuntimeError("down")

    async with client_for(db=good, redis=bad) as c:
        r = await c.get("/readyz")
    assert r.status_code == 503
    assert r.json() == {"status": "unavailable", "checks": {"db": "ok", "redis": "fail"}}


async def test_docs_and_openapi_version(client: httpx.AsyncClient) -> None:
    assert (await client.get("/docs")).status_code == 200
    spec = (await client.get("/openapi.json")).json()
    assert spec["info"]["version"] == assay.__version__
    assert "/healthz" in spec["paths"]
    assert "/readyz" in spec["paths"]
