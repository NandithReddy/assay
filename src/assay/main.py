"""Application factory and ASGI entry point."""

from collections.abc import Mapping

from fastapi import FastAPI

import assay
from assay.api import health
from assay.api.health import ReadinessCheck


def create_app(readiness_checks: Mapping[str, ReadinessCheck] | None = None) -> FastAPI:
    """Build the FastAPI app. `readiness_checks` plug extra dependencies into /readyz."""
    app = FastAPI(
        title="Assay",
        version=assay.__version__,
        description="Multi-tenant LLM evaluation and observability platform",
        docs_url="/docs",
    )
    app.state.readiness_checks = dict(readiness_checks or {})
    app.include_router(health.router)
    return app
