"""
Centralized application configuration.

All configurable values (ports, DB URLs, thresholds, CORS origins, etc.)
are read from environment variables so that nothing is hardcoded across
the codebase. See `.env.example` for the full list of supported values.
"""

from functools import lru_cache
from typing import List

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # --- General ---
    app_name: str = "AI Risk Manager"
    app_env: str = "development"
    api_v1_prefix: str = "/api"
    debug: bool = True

    # --- Server ---
    backend_host: str = "0.0.0.0"
    backend_port: int = 8000

    # --- CORS ---
    cors_origins: List[str] = [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ]

    # --- Database (used from Phase 2 onward) ---
    database_url: str = (
        "postgresql+psycopg2://risk_user:risk_password@localhost:5432/ai_risk_manager"
    )

    # --- Risk scoring thresholds (used from Phase 6+ onward) ---
    # Kept here now so the whole app reads thresholds from one
    # configurable place instead of hardcoding them later.
    risk_threshold_low: int = 30
    risk_threshold_medium: int = 60
    risk_threshold_high: int = 80

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


@lru_cache
def get_settings() -> Settings:
    """Return a cached Settings instance (avoids re-parsing env on every call)."""
    return Settings()
