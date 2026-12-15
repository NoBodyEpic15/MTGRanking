"""Runtime settings loaded from environment variables."""

from __future__ import annotations

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Configuration for the MTGRanking FastAPI engine."""

    model_config = SettingsConfigDict(
        env_file=(".env", "../.env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    database_url: str = ""
    profile_snapshot_path: str = ""
    moxfield_user_agent: str = "MTGRanking/0.1 (contact: maintainers@mtgranking.dev)"
    scryfall_user_agent: str = "MTGRanking/0.1 (+https://github.com/NoBodyEpic15/MTGRanking)"
    commander_spellbook_api_url: str = "https://backend.commanderspellbook.com/find-my-combos"
    combo_cache_ttl_hours: int = 24
    cors_origins: str = "http://localhost:5173"
    engine_version: str = "0.1.0"

    @property
    def cors_origin_list(self) -> list[str]:
        """Return configured CORS origins as a non-empty list."""
        origins = [item.strip() for item in self.cors_origins.split(",") if item.strip()]
        return origins or ["http://localhost:5173"]


@lru_cache
def get_settings() -> Settings:
    """Return cached settings instance."""
    return Settings()
