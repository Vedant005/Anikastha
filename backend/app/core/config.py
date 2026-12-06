from functools import lru_cache
from typing import Literal

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # Application
    ENVIRONMENT: Literal["development", "production", "test"] = "development"
    LOG_LEVEL: str = "INFO"
    APP_HOST: str = "0.0.0.0"
    APP_PORT: int = 8000
    FRONTEND_URL: str = "http://localhost:3000"

    # PostgreSQL Database
    DATABASE_URL: str = "postgresql+asyncpg://postgres:postgres@localhost:5432/pr_sentinel"

    @field_validator("DATABASE_URL", mode="before")
    @classmethod
    def assemble_db_connection(cls, v: str) -> str:
        if isinstance(v, str):
            # Automatically normalize standard cloud PostgreSQL URLs to asyncpg
            if v.startswith("postgres://"):
                v = v.replace("postgres://", "postgresql+asyncpg://", 1)
            elif v.startswith("postgresql://") and not v.startswith("postgresql+asyncpg://"):
                v = v.replace("postgresql://", "postgresql+asyncpg://", 1)
            # Handle asyncpg sslmode compatibility
            if "sslmode=" in v:
                v = v.replace("sslmode=require", "ssl=require").replace("sslmode=prefer", "ssl=prefer")
        return v

    # Redis
    REDIS_URL: str = "redis://localhost:6379/0"
    WEBHOOK_DELIVERY_TTL_SECONDS: int = 86400  # 24 hours for X-GitHub-Delivery idempotency
    PR_DEBOUNCE_SECONDS: int = 5  # Defer window for rapid synchronize pushes
    OSV_CACHE_TTL_SECONDS: int = 21600  # 6 hours for OSV vulnerability details
    LICENSE_CACHE_TTL_SECONDS: int = 86400  # 24 hours for SPDX package licenses

    # Concurrency & Scaling Limits
    GITHUB_FETCH_CONCURRENCY: int = 10
    LLM_HUNK_CONCURRENCY: int = 5
    MAX_HUNKS_PER_PR: int = 100

    # Rate-Limit Retries & Fallback
    HTTP_MAX_RETRIES: int = 3
    LLM_MAX_RETRIES: int = 3
    RETRY_BASE_DELAY_SECONDS: float = 1.0
    RETRY_MAX_DELAY_SECONDS: float = 30.0
    LLM_FALLBACK_PROVIDER: str = ""
    LLM_FALLBACK_MODEL: str = ""

    # GitHub App Integration
    GITHUB_APP_ID: str = ""
    GITHUB_APP_PRIVATE_KEY_PATH: str = "./github_app_private_key.pem"
    GITHUB_APP_PRIVATE_KEY_BASE64: str = ""
    GITHUB_WEBHOOK_SECRET: str = ""

    # GitHub OAuth & Authentication
    GITHUB_CLIENT_ID: str = ""
    GITHUB_CLIENT_SECRET: str = ""
    JWT_SECRET: str = "dev-insecure-jwt-secret-pr-sentinel-2026-superkey"
    JWT_ALGORITHM: str = "HS256"
    JWT_EXPIRE_MINUTES: int = 60 * 24 * 7  # 7 days

    # LLM Settings
    LLM_PROVIDER: Literal[
        "gemini", "openai", "anthropic", "groq", "openrouter", "huggingface", "custom"
    ] = "gemini"
    LLM_MODEL: str = "gemini-2.5-flash"
    LLM_BASE_URL: str = ""
    LLM_TEMPERATURE: float = 0.1
    GEMINI_API_KEY: str = ""
    OPENAI_API_KEY: str = ""
    ANTHROPIC_API_KEY: str = ""
    GROQ_API_KEY: str = ""
    OPENROUTER_API_KEY: str = ""
    HUGGINGFACE_API_KEY: str = ""

    # Security & Policy Defaults
    DEFAULT_FAIL_ON_SEVERITY: Literal["CRITICAL", "HIGH", "MEDIUM", "LOW"] = "HIGH"
    AUTO_REQUEST_CHANGES: bool = True
    BLOCK_PROHIBITED_LICENSES: bool = True
    PROHIBITED_LICENSES: list[str] = Field(
        default_factory=lambda: ["GPL-3.0", "AGPL-3.0", "SSPL-1.0"]
    )


@lru_cache
def get_settings() -> Settings:
    return Settings()
