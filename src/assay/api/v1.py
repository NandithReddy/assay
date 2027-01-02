"""Version 1 of the product API. All product routers are mounted here."""

from fastapi import APIRouter

import assay

router = APIRouter(prefix="/v1")


@router.get("", tags=["meta"], summary="API version info")
async def info() -> dict[str, str]:
    return {"api_version": "v1", "version": assay.__version__}
