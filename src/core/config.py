"""Configuration management using Pydantic v2 for type safety."""

import os
from typing import Optional, List
from pydantic import BaseModel, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class DatabaseConfig(BaseModel):
    """Database configuration."""
    url: str = "sqlite+aiosqlite:///bot.db"
    echo: bool = False
    pool_size: int = 10
    max_overflow: int = 20


class BotConfig(BaseModel):
    """Bot configuration."""
    token: str = ""
    command_prefix: str = "!"
    owner_ids: List[int] = []

    # Allow extra fields for backward compatibility
    model_config = {"extra": "allow"}

    @field_validator('token', mode='before')
    @classmethod
    def validate_token(cls, v):
        if not v:
            # Try to get from environment if not provided
            env_token = os.getenv("DISCORD_BOT_TOKEN", "")
            if not env_token:
                raise ValueError("Bot token is required")
            return env_token
        return v


class LoggingConfig(BaseModel):
    """Logging configuration."""
    level: str = "INFO"
    format: str = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    file_path: Optional[str] = None
    max_bytes: int = 10_000_000  # 10MB
    backup_count: int = 5


class RedisConfig(BaseModel):
    """Redis configuration for caching."""
    url: str = "redis://localhost:6379/0"
    enabled: bool = False


class MetricsConfig(BaseModel):
    """Metrics configuration."""
    enabled: bool = True
    prometheus_port: int = 8000


class Settings(BaseSettings):
    """Main settings container."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        env_nested_delimiter="__",
        case_sensitive=False
    )

    bot: BotConfig = BotConfig()
    database: DatabaseConfig = DatabaseConfig()
    logging: LoggingConfig = LoggingConfig()
    redis: RedisConfig = RedisConfig()
    metrics: MetricsConfig = MetricsConfig()

    # Environment
    environment: str = "production"
    debug: bool = False
