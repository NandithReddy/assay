"""Liveness and readiness endpoints."""

from typing import Literal

from fastapi import APIRouter, Request, Response, status
from pydantic import BaseModel

from assay import __version__
from assay.health import ReadinessRegistry

router = APIRouter(tags=["health"])


class LiveResponse(BaseModel):
    status: Literal["ok"] = "ok"
    version: str


class ReadyResponse(BaseModel):
    status: Literal["ok", "unavailable"]
    checks: dict[str, str]


@router.get("/healthz", summary="Liveness probe")
async def healthz() -> LiveResponse:
    return LiveResponse(version=__version__)


@router.get(
    "/readyz",
    summary="Readiness probe",
    responses={503: {"model": ReadyResponse}},
)
async def readyz(request: Request, response: Response) -> ReadyResponse:
    registry: ReadinessRegistry = request.app.state.readiness
    checks = await registry.run()
    ok = all(v == "ok" for v in checks.values())
    if not ok:
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    return ReadyResponse(status="ok" if ok else "unavailable", checks=checks)
