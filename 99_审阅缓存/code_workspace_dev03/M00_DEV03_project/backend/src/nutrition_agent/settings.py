"""Safe DEV-03 settings. Only local/test and no implicit .env file."""
from __future__ import annotations
from typing import Literal
from pydantic import Field, SecretStr, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy.engine import make_url

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="PN_", env_file=None, extra="forbid", case_sensitive=False, validate_default=True)
    environment: Literal["local", "test", "staging", "production"] = "local"
    service_name: str = Field(default="nutrition-agent-api", min_length=3, max_length=72)
    build_version: str = Field(default="0.3.0-dev03", min_length=3, max_length=80)
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR"] = "INFO"
    db_enabled: bool = False
    database_url: SecretStr | None = Field(default=None, repr=False)
    db_pool_size: int = Field(default=3, ge=1, le=20)
    db_max_overflow: int = Field(default=3, ge=0, le=40)
    db_pool_timeout_seconds: int = Field(default=5, ge=1, le=30)
    db_connect_timeout_seconds: int = Field(default=3, ge=1, le=15)
    db_statement_timeout_ms: int = Field(default=5000, ge=100, le=60000)
    db_idle_tx_timeout_ms: int = Field(default=15000, ge=1000, le=120000)

    @field_validator("service_name", "build_version")
    @classmethod
    def _safe_token(cls, value: str) -> str:
        allowed = set("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789._-")
        if any(char not in allowed for char in value):
            raise ValueError("must contain only ASCII letters, digits, dot, underscore or hyphen")
        return value

    @model_validator(mode="after")
    def _check_db(self):
        if self.db_enabled:
            if self.database_url is None:
                raise ValueError("PN_DATABASE_URL is required when PN_DB_ENABLED=true")
            try:
                url = make_url(self.database_url.get_secret_value())
            except Exception as exc:
                raise ValueError("PN_DATABASE_URL is not a valid SQLAlchemy URL") from None
            if url.drivername != "postgresql+psycopg" or not url.database or not url.username or not url.host:
                raise ValueError("DEV-03 requires a PostgreSQL psycopg URL with database, user and host")
        return self

    def assert_dev02_allowed(self) -> None:
        # Backward compatible method name with previous slice's tests.
        if self.environment not in {"local", "test"}:
            raise RuntimeError("M00-DEV-03 is not approved for staging/production; missing authentication/ops approval")
