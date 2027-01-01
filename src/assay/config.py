"""Application settings. The only place environment variables are read."""

from functools import lru_cache
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict

LogLevel = Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"]


class Settings(BaseSettings):
    """Runtime configuration, loaded from `ASSAY_*` env vars and an optional `.env`."""

    model_config = SettingsConfigDict(env_prefix="ASSAY_", env_file=".env", extra="ignore")

    env: Literal["dev", "test", "prod"] = "dev"
    log_level: LogLevel = "INFO"
    log_json: bool | None = None  # None: JSON in prod, console otherwise

    database_url: str | None = None  # e.g. postgresql+asyncpg://user:pw@host:5432/assay
    db_pool_size: int = 5
    db_echo: bool = False

    @property
    def json_logs(self) -> bool:
        return self.env == "prod" if self.log_json is None else self.log_json


@lru_cache
def get_settings() -> Settings:
    return Settings()
