"""Application factory and ASGI entry point."""

from collections.abc import AsyncIterator, Mapping
from contextlib import asynccontextmanager

from fastapi import FastAPI

import assay
from assay.api import health, v1
from assay.api.health import ReadinessCheck
from assay.config import Settings, get_settings
from assay.db import check_database, create_engine, create_session_factory
from assay.errors import install_error_handlers
from assay.logging import RequestIdMiddleware, configure_logging


def create_app(
    readiness_checks: Mapping[str, ReadinessCheck] | None = None,
    settings: Settings | None = None,
) -> FastAPI:
    """Build the FastAPI app. `readiness_checks` plug extra dependencies into /readyz."""
    settings = settings or get_settings()
    configure_logging(settings)

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        yield
        engine = getattr(app.state, "engine", None)
        if engine is not None:
            await engine.dispose()

    app = FastAPI(
        lifespan=lifespan,
        title="Assay",
        version=assay.__version__,
        description="Multi-tenant LLM evaluation and observability platform",
        docs_url="/docs",
    )
    app.state.settings = settings
    install_error_handlers(app)
    app.add_middleware(RequestIdMiddleware)
    app.state.engine = None
    app.state.session_factory = None
    checks = dict(readiness_checks or {})
    if settings.database_url:
        engine = create_engine(settings)
        app.state.engine = engine
        app.state.session_factory = create_session_factory(engine)
        checks.setdefault("db", lambda: check_database(engine))
    app.state.readiness_checks = checks
    app.include_router(health.router)  # probes stay unversioned
    app.include_router(v1.router)
    return app
