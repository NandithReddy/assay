"""Pluggable readiness checks."""

from collections.abc import Awaitable, Callable

ReadinessCheck = Callable[[], Awaitable[None]]
"""A check raises any exception to signal that the dependency is not ready."""


class ReadinessRegistry:
    """Holds named async readiness checks, run on every ``/readyz`` call."""

    def __init__(self) -> None:
        self._checks: dict[str, ReadinessCheck] = {}

    def register(self, name: str, check: ReadinessCheck) -> None:
        self._checks[name] = check

    async def run(self) -> dict[str, str]:
        results: dict[str, str] = {}
        for name, check in self._checks.items():
            try:
                await check()
            except Exception:
                results[name] = "fail"
            else:
                results[name] = "ok"
        return results
