"""Application settings, read from the environment (NFR-8).

Values come from environment variables, or from a git-ignored `.env` file at the repo
root for local development. `.env.example` documents every variable.
"""

from enum import StrEnum
from functools import lru_cache
from pathlib import Path

from pydantic import Field, PostgresDsn
from pydantic_settings import BaseSettings, SettingsConfigDict

REPO_ROOT = Path(__file__).resolve().parents[2]


class Environment(StrEnum):
    DEVELOPMENT = "development"
    TEST = "test"
    PRODUCTION = "production"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=REPO_ROOT / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    environment: Environment = Environment.DEVELOPMENT
    database_url: PostgresDsn = Field(
        description="SQLAlchemy URL using the asyncpg driver, e.g. postgresql+asyncpg://…",
    )
    migration_database_url: PostgresDsn | None = Field(
        default=None,
        description="Database owner URL for Alembic. Defaults to DATABASE_URL; deployed "
        "environments set it because the API's login role cannot change the schema.",
    )
    database_role: str | None = Field(
        default="devbox_app",
        description="Role the API switches to on every connection (SPEC.md §12.1). "
        "Empty disables the switch, for a login role that already is the application role.",
    )
    log_level: str = "INFO"
    frontend_dist: Path | None = Field(
        default=None,
        description="Built SPA (frontend/dist) to serve from the API process. Unset in local "
        "development, where Vite serves the SPA and proxies /api.",
    )

    @property
    def is_production(self) -> bool:
        return self.environment is Environment.PRODUCTION

    @property
    def send_hsts(self) -> bool:
        """HSTS is sent everywhere except local development and tests (SEC-6)."""
        return self.environment not in (Environment.DEVELOPMENT, Environment.TEST)


@lru_cache
def get_settings() -> Settings:
    return Settings()  # required values come from the environment
