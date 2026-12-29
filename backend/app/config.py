"""Application settings, read from the environment (NFR-8).

Values come from environment variables, or from a git-ignored `.env` file at the repo
root for local development. `.env.example` documents every variable.
"""

from enum import StrEnum
from functools import lru_cache
from pathlib import Path
from urllib.parse import urlsplit

from pydantic import Field, PostgresDsn, SecretStr, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

REPO_ROOT = Path(__file__).resolve().parents[2]

# SEC-17: the only GitHub endpoints production may talk to. Anything else (the test-only fake
# GitHub) is refused at start-up when ENVIRONMENT=production.
GITHUB_OAUTH_URL = "https://github.com"
GITHUB_API_URL = "https://api.github.com"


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

    portal_origin: str = Field(
        default="http://localhost:5173",
        description="Scheme, host and port the browser uses for the portal. Writes must send it "
        "as Origin (SEC-3); GitHub redirects back to it; https means secure cookies (SEC-2).",
    )
    github_client_id: str = Field(default="", description="GitHub OAuth app client id (FR-6).")
    github_client_secret: SecretStr = Field(
        default=SecretStr(""), description="GitHub OAuth app client secret (FR-6)."
    )
    github_oauth_url: str = Field(
        default=GITHUB_OAUTH_URL,
        description="GitHub's OAuth base URL. Tests point it at a fake GitHub (SEC-17).",
    )
    github_api_url: str = Field(
        default=GITHUB_API_URL,
        description="GitHub's REST API base URL. Tests point it at a fake GitHub (SEC-17).",
    )

    @field_validator("portal_origin", "github_oauth_url", "github_api_url")
    @classmethod
    def _is_origin(cls, value: str) -> str:
        """Scheme and host (and port) only, without a trailing slash or path."""
        parts = urlsplit(value)
        if parts.scheme not in ("http", "https") or not parts.netloc or parts.path:
            raise ValueError("must be an http(s) origin such as https://example.org")
        if parts.query or parts.fragment:
            raise ValueError("must be an http(s) origin such as https://example.org")
        return value

    @model_validator(mode="after")
    def _production_uses_real_github(self) -> "Settings":
        """SEC-17: production refuses to start with any GitHub other than the real one."""
        if not self.is_production:
            return self
        if (self.github_oauth_url, self.github_api_url) != (GITHUB_OAUTH_URL, GITHUB_API_URL):
            raise ValueError(
                "production must use https://github.com and https://api.github.com (SEC-17)"
            )
        if not self.secure_cookies:
            raise ValueError("production needs an https PORTAL_ORIGIN (SEC-2)")
        if not self.github_client_id or not self.github_client_secret.get_secret_value():
            raise ValueError("production needs GITHUB_CLIENT_ID and GITHUB_CLIENT_SECRET")
        return self

    @property
    def secure_cookies(self) -> bool:
        """SEC-2: ``Secure`` and the ``__Host-`` prefix, dropped only for plain-http localhost."""
        return urlsplit(self.portal_origin).scheme == "https"

    @property
    def github_callback_url(self) -> str:
        return f"{self.portal_origin}/api/v1/auth/github/callback"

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
