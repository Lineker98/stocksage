"""Application settings loaded from environment."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    anthropic_api_key: str = ""
    fred_api_key: str = ""
    sec_user_agent: str = "StockSage/1.0 (stocksage@example.com)"
    cache_dir: str = ".cache/stocksage"
    log_level: str = "INFO"
    claude_model: str = "claude-sonnet-4-20250514"


@lru_cache
def get_settings() -> Settings:
    return Settings()


def get_cache_path() -> Path:
    p = Path(get_settings().cache_dir)
    p.mkdir(parents=True, exist_ok=True)
    return p
