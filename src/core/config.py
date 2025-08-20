"""Configuration management using Pydantic for type safety."""

import os
from typing import Optional
from pydantic import validator
from pydantic_settings import BaseSettings


class DatabaseConfig(BaseSettings):
    """Database configuration."""
    url: str = "sqlite+aiosqlite:///bot.db"
    echo: bool = False
    pool_size: int = 10
    max_overflow: int = 20

    class Config:
        env_prefix = "DB_"


class BotConfig(BaseSettings):
    """Bot configuration."""
    token: str
    command_prefix: str = "!"
    owner_ids: list[int] = []

    @validator('token')
    def validate_token(cls, v):
        if not v:
            raise ValueError("Bot token is required")
        return v

    class Config:
        env_prefix = "BOT_"


class LoggingConfig(BaseSettings):
    """Logging configuration."""
    level: str = "INFO"
    format: str = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    file_path: Optional[str] = None
    max_bytes: int = 10_000_000  # 10MB
    backup_count: int = 5

    class Config:
        env_prefix = "LOG_"


class RedisConfig(BaseSettings):
    """Redis configuration for caching."""
    url: str = "redis://localhost:6379/0"
    enabled: bool = False

    class Config:
        env_prefix = "REDIS_"


class MetricsConfig(BaseSettings):
    """Metrics configuration."""
    enabled: bool = True
    prometheus_port: int = 8000

    class Config:
        env_prefix = "METRICS_"


class Settings(BaseSettings):
    """Main settings container."""

    bot: BotConfig = BotConfig()
    database: DatabaseConfig = DatabaseConfig()
    logging: LoggingConfig = LoggingConfig()
    redis: RedisConfig = RedisConfig()
    metrics: MetricsConfig = MetricsConfig()

    # Environment
    environment: str = "production"
    debug: bool = False

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"