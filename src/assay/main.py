"""Application factory and ASGI entry point."""

from fastapi import FastAPI

from assay import __version__
from assay.api.health import router as health_router
from assay.health import ReadinessRegistry


def create_app() -> FastAPI:
    app = FastAPI(
        title="Assay",
        version=__version__,
        description="Multi-tenant LLM evaluation and observability platform",
        docs_url="/docs",
    )
    app.state.readiness = ReadinessRegistry()
    app.include_router(health_router)
    return app
