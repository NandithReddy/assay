import httpx
import pytest
from fastapi import FastAPI, Query
from starlette.exceptions import HTTPException

from assay.errors import ProblemError
from assay.main import create_app
from assay.pagination import (
    DEFAULT_LIMIT,
    MAX_LIMIT,
    clamp_limit,
    decode_cursor,
    encode_cursor,
)


def make_app() -> FastAPI:
    app = create_app()

    @app.get("/boom")
    async def boom() -> None:
        raise RuntimeError("secret internal detail")

    @app.get("/teapot")
    async def teapot() -> None:
        raise ProblemError(409, "Conflict", code="dup", detail="Already exists", field="name")

    @app.get("/forbidden")
    async def forbidden() -> None:
        raise HTTPException(403, "nope")

    @app.get("/typed")
    async def typed(n: int = Query()) -> dict[str, int]:
        return {"n": n}

    return app


@pytest.fixture
async def client():  # type: ignore[no-untyped-def]
    transport = httpx.ASGITransport(app=make_app(), raise_app_exceptions=False)
    async with httpx.AsyncClient(transport=transport, base_url="http://t") as c:
        yield c


async def test_unhandled_is_problem_without_leak(client: httpx.AsyncClient) -> None:
    r = await client.get("/boom", headers={"X-Request-ID": "abc123"})
    assert r.status_code == 500
    assert r.headers["content-type"].startswith("application/problem+json")
    body = r.json()
    assert body["status"] == 500
    assert body["request_id"] == "abc123"
    assert "secret" not in r.text
    assert "Traceback" not in r.text


async def test_404_and_405_are_problems(client: httpx.AsyncClient) -> None:
    r = await client.get("/nope")
    assert r.status_code == 404
    assert r.headers["content-type"].startswith("application/problem+json")
    assert r.json()["title"] == "Not Found"
    r = await client.post("/healthz")
    assert r.status_code == 405
    assert r.headers["content-type"].startswith("application/problem+json")


async def test_http_exception_detail(client: httpx.AsyncClient) -> None:
    r = await client.get("/forbidden")
    assert r.status_code == 403
    assert r.json()["detail"] == "nope"


async def test_validation_error(client: httpx.AsyncClient) -> None:
    r = await client.get("/typed", params={"n": "x"})
    assert r.status_code == 422
    body = r.json()
    assert r.headers["content-type"].startswith("application/problem+json")
    assert body["errors"][0]["loc"] == ["query", "n"]


async def test_problem_error_extras(client: httpx.AsyncClient) -> None:
    r = await client.get("/teapot")
    body = r.json()
    assert r.status_code == 409
    assert body["field"] == "name"
    assert body["type"].endswith("/dup")
    assert body["instance"] == "/teapot"


async def test_v1_mounted_and_probes_unversioned(client: httpx.AsyncClient) -> None:
    assert (await client.get("/v1")).json()["api_version"] == "v1"
    assert (await client.get("/healthz")).status_code == 200
    assert (await client.get("/v1/healthz")).status_code == 404


def test_cursor_roundtrip() -> None:
    payload = {"id": "abc", "ts": 5}
    c = encode_cursor(payload)
    assert "=" not in c
    assert decode_cursor(c) == payload


@pytest.mark.parametrize("bad", ["!!!", "bm90anNvbg", "WzFd", ""])
def test_bad_cursor(bad: str) -> None:
    with pytest.raises(ProblemError) as e:
        decode_cursor(bad)
    assert e.value.status == 400


def test_limit_bounds() -> None:
    assert clamp_limit(None) == DEFAULT_LIMIT
    assert clamp_limit(MAX_LIMIT) == MAX_LIMIT
    for bad in (0, -1, MAX_LIMIT + 1):
        with pytest.raises(ProblemError):
            clamp_limit(bad)
