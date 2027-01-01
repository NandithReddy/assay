import asyncio
from typing import Annotated

import httpx
from alembic import command
from fastapi import Depends
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, create_async_engine

from assay.config import Settings
from assay.db import get_session
from assay.main import create_app
from tests.conftest import alembic_config

EXT = text("SELECT count(*) FROM pg_extension WHERE extname = 'pgcrypto'")


async def _ext_count(url: str) -> int:
    eng = create_async_engine(url)
    try:
        async with eng.connect() as conn:
            return (await conn.execute(EXT)).scalar_one()
    finally:
        await eng.dispose()


async def test_upgrade_downgrade_upgrade(postgres_url: str) -> None:
    cfg = alembic_config(postgres_url)
    await asyncio.to_thread(command.upgrade, cfg, "head")
    assert await _ext_count(postgres_url) == 1
    await asyncio.to_thread(command.downgrade, cfg, "base")
    assert await _ext_count(postgres_url) == 0
    await asyncio.to_thread(command.upgrade, cfg, "head")
    assert await _ext_count(postgres_url) == 1


async def test_session_dependency_and_readyz(migrated_url: str, engine: AsyncEngine) -> None:
    app = create_app(settings=Settings(env="test", database_url=migrated_url))

    @app.get("/_one")
    async def one(session: Annotated[AsyncSession, Depends(get_session)]) -> int:
        return (await session.execute(text("SELECT 1"))).scalar_one()

    async with (
        app.router.lifespan_context(app),
        httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as c,
    ):
        r = await c.get("/readyz")
        assert r.status_code == 200
        assert r.json()["checks"] == {"db": "ok"}
        assert (await c.get("/_one")).json() == 1


async def test_readyz_fails_when_db_unreachable() -> None:
    url = "postgresql+asyncpg://x:y@127.0.0.1:1/none"
    app = create_app(settings=Settings(env="test", database_url=url))
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="http://test"
    ) as c:
        r = await c.get("/readyz")
    assert r.status_code == 503
    assert r.json()["checks"] == {"db": "fail"}
