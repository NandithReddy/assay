"""Opaque cursor pagination helpers."""

import base64
import binascii
import json
from typing import Annotated, Any

from fastapi import Query
from pydantic import BaseModel

from assay.errors import ProblemError

DEFAULT_LIMIT = 50
MAX_LIMIT = 200

LimitParam = Annotated[int, Query(ge=1, le=MAX_LIMIT, description="Page size")]
CursorParam = Annotated[str | None, Query(description="Opaque cursor from a previous page")]


class Page[T](BaseModel):
    """Standard list envelope."""

    items: list[T]
    next_cursor: str | None = None


def encode_cursor(payload: dict[str, Any]) -> str:
    raw = json.dumps(payload, separators=(",", ":"), sort_keys=True).encode()
    return base64.urlsafe_b64encode(raw).decode().rstrip("=")


def decode_cursor(cursor: str) -> dict[str, Any]:
    """Decode a cursor; raises a 400 ProblemError if it is malformed."""
    try:
        padded = cursor + "=" * (-len(cursor) % 4)
        data = json.loads(base64.urlsafe_b64decode(padded.encode()))
    except (binascii.Error, ValueError, UnicodeDecodeError):
        data = None
    if not isinstance(data, dict):
        raise ProblemError(400, "Invalid cursor", code="invalid-cursor", detail="Malformed cursor.")
    return data


def clamp_limit(limit: int | None) -> int:
    """Default/validate a limit for non-HTTP callers; raises 422-style problem if out of range."""
    if limit is None:
        return DEFAULT_LIMIT
    if not 1 <= limit <= MAX_LIMIT:
        raise ProblemError(
            422, "Invalid limit", code="invalid-limit", detail=f"limit must be 1..{MAX_LIMIT}."
        )
    return limit
