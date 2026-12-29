"""Liveness and readiness endpoints."""

import asyncio
from collections.abc import Awaitable, Callable

from fastapi import APIRouter, Request, Response, status

import assay

ReadinessCheck = Callable[[], Awaitable[None]]
"""A readiness check: returns normally when healthy, raises when not."""

CHECK_TIMEOUT_SECONDS = 2.0

router = APIRouter(tags=["health"])


@router.get("/healthz", summary="Liveness probe")
async def healthz() -> dict[str, str]:
    return {"status": "ok", "version": assay.__version__}


@router.get("/readyz", summary="Readiness probe")
async def readyz(request: Request, response: Response) -> dict[str, object]:
    checks: dict[str, ReadinessCheck] = request.app.state.readiness_checks
    results: dict[str, str] = {}
    for name, check in checks.items():
        try:
            async with asyncio.timeout(CHECK_TIMEOUT_SECONDS):
                await check()
            results[name] = "ok"
        except Exception:  # any failure means not ready
            results[name] = "fail"
    ready = all(v == "ok" for v in results.values())
    if not ready:
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    return {"status": "ok" if ready else "unavailable", "checks": results}
