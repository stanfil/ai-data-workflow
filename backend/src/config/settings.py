"""Application settings using Pydantic Settings for environment variable management."""

from typing import Literal

from pydantic import Field, PostgresDsn, validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application configuration loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # Environment
    environment: Literal["development", "staging", "production"] = Field(
        default="development",
        description="Deployment environment",
    )
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"] = Field(
        default="INFO",
        description="Logging level",
    )
    secret_key: str = Field(
        default="dev-secret-key-change-in-production",
        description="Secret key for session signing",
    )

    # Database
    database_url: PostgresDsn = Field(
        ...,
        description="PostgreSQL connection string with asyncpg driver",
    )

    # OpenRouter API (Unified LLM Gateway)
    openrouter_api_key: str = Field(
        default="",
        description="OpenRouter API key for unified LLM access",
    )

    # Legacy API Keys (optional fallback)
    openai_api_key: str = Field(
        default="",
        description="OpenAI API key (fallback if OpenRouter unavailable)",
    )
    anthropic_api_key: str = Field(
        default="",
        description="Anthropic API key (fallback if OpenRouter unavailable)",
    )

    # Model Configuration
    default_embedding_model: str = Field(
        default="text-embedding-ada-002",
        description="Default embedding model",
    )
    default_summarization_model: str = Field(
        default="gpt-4o-mini",
        description="Default model for summarization and scoring",
    )
    default_draft_model: str = Field(
        default="claude-3-5-sonnet",
        description="Default model for draft generation",
    )

    # LLM Provider Mode
    llm_provider: str = Field(
        default="openrouter",
        description="LLM provider: 'openrouter' (unified) or 'direct' (legacy multi-key)",
    )

    # LLM Configuration
    max_concurrent_llm_calls: int = Field(
        default=10,
        ge=1,
        le=100,
        description="Maximum concurrent LLM API calls",
    )
    llm_timeout_seconds: int = Field(
        default=30,
        ge=5,
        le=120,
        description="Timeout for LLM API calls in seconds",
    )

    # Deduplication
    deduplication_similarity_threshold: float = Field(
        default=0.85,
        ge=0.0,
        le=1.0,
        description="Cosine similarity threshold for detecting duplicates",
    )

    # Content Collection
    default_fetch_frequency_minutes: int = Field(
        default=60,
        ge=5,
        le=1440,
        description="Default content fetch frequency in minutes",
    )

    # Platform API Keys - Twitter/X
    twitter_api_key: str = Field(default="", description="Twitter API key")
    twitter_api_secret: str = Field(default="", description="Twitter API secret")
    twitter_access_token: str = Field(default="", description="Twitter access token")
    twitter_access_secret: str = Field(default="", description="Twitter access secret")

    # Platform API Keys - YouTube
    youtube_api_key: str = Field(default="", description="YouTube API key")
    youtube_client_id: str = Field(default="", description="YouTube OAuth client ID")
    youtube_client_secret: str = Field(default="", description="YouTube OAuth client secret")

    # Platform API Keys - 小红书
    xiaohongshu_app_key: str = Field(default="", description="小红书 app key")
    xiaohongshu_app_secret: str = Field(default="", description="小红书 app secret")

    # Platform API Keys - 抖音
    douyin_client_key: str = Field(default="", description="抖音 client key")
    douyin_client_secret: str = Field(default="", description="抖音 client secret")

    # Platform API Keys - 微信
    wechat_app_id: str = Field(default="", description="微信公众号 app ID")
    wechat_app_secret: str = Field(default="", description="微信公众号 app secret")

    @validator("database_url")
    def validate_asyncpg_driver(cls, v: PostgresDsn) -> PostgresDsn:
        """Ensure database URL uses asyncpg driver."""
        if v.scheme not in ("postgresql+asyncpg", "postgresql"):
            raise ValueError(
                f"Database URL must use postgresql+asyncpg driver, got: {v.scheme}"
            )
        return v

    @property
    def is_production(self) -> bool:
        """Check if running in production environment."""
        return self.environment == "production"

    @property
    def is_development(self) -> bool:
        """Check if running in development environment."""
        return self.environment == "development"


# Global settings instance
settings = Settings()
