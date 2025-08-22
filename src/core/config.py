"""Enhanced configuration management using Pydantic v2 for type safety."""

import os
from typing import Optional, List, Dict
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


class RoleConfig(BaseModel):
    """Role ID configuration with validation."""
    admin: int = 0
    hmw: int = 0
    booster: int = 0
    owner: int = 0
    temp_admin: int = 0

    @field_validator('admin',
                     'hmw',
                     'booster',
                     'owner',
                     'temp_admin',
                     mode='before')
    @classmethod
    def validate_role_id(cls, v, info):
        """Validate role IDs from environment variables."""
        if v == 0 or not v:
            # Map field names to environment variable names
            env_map = {
                'admin': 'ADMIN_ROLE_ID',
                'hmw': 'HMW_ROLE_ID',
                'booster': 'BOOSTER_ROLE_ID',
                'owner': 'OWNER_ROLE_ID',
                'temp_admin': 'TEMP_ADMIN_ROLE_ID'
            }

            field_name = info.field_name
            env_var = env_map.get(field_name, f'{field_name.upper()}_ROLE_ID')
            env_value = os.getenv(env_var)

            if env_value:
                try:
                    return int(env_value)
                except ValueError:
                    raise ValueError(
                        f"Invalid role ID for {field_name}: {env_value}")
            else:
                # Only raise error for critical roles
                if field_name in ['admin', 'owner']:
                    raise ValueError(f"Required role ID missing: {env_var}")
                return 0  # Optional roles can be 0

        return int(v)

    def get_role_id(self, role_name: str) -> int:
        """Get role ID by name with validation."""
        if not hasattr(self, role_name):
            raise ValueError(f"Unknown role: {role_name}")

        role_id = getattr(self, role_name)
        if role_id == 0:
            raise ValueError(f"Role {role_name} not configured")

        return role_id


class SecurityConfig(BaseModel):
    """Security configuration."""
    api_secret: str = ""
    rate_limit_requests: int = 60
    rate_limit_window: int = 60
    flask_host: str = "0.0.0.0"
    flask_port: int = 8000

    @field_validator('api_secret', mode='before')
    @classmethod
    def validate_api_secret(cls, v):
        if not v:
            env_secret = os.getenv("API_SECRET", "")
            if not env_secret:
                # Generate a warning but allow startup
                import secrets
                generated_secret = secrets.token_urlsafe(32)
                print(
                    f"⚠️  WARNING: No API_SECRET set. Generated temporary secret: {generated_secret}"
                )
                return generated_secret
            return env_secret
        return v


class BackupConfig(BaseModel):
    """Backup service configuration."""
    github_token: str = ""
    github_repo: str = ""
    backup_interval_hours: int = 3
    max_local_backups: int = 20
    max_github_backups: int = 50
    emergency_backup_enabled: bool = True

    @field_validator('github_token', mode='before')
    @classmethod
    def validate_github_token(cls, v):
        if not v:
            return os.getenv("GITHUB_TOKEN", "")
        return v

    @field_validator('github_repo', mode='before')
    @classmethod
    def validate_github_repo(cls, v):
        if not v:
            return os.getenv("GITHUB_BACKUP_REPO", "")
        return v

    @property
    def is_github_configured(self) -> bool:
        """Check if GitHub backup is properly configured."""
        return bool(self.github_token and self.github_repo)


class Settings(BaseSettings):
    """Main settings container with enhanced configuration."""

    model_config = SettingsConfigDict(env_file=".env",
                                      env_file_encoding="utf-8",
                                      env_nested_delimiter="__",
                                      case_sensitive=False)

    # Core configurations
    bot: BotConfig = BotConfig()
    database: DatabaseConfig = DatabaseConfig()
    logging: LoggingConfig = LoggingConfig()
    redis: RedisConfig = RedisConfig()
    metrics: MetricsConfig = MetricsConfig()

    # Enhanced configurations
    roles: RoleConfig = RoleConfig()
    security: SecurityConfig = SecurityConfig()
    backup: BackupConfig = BackupConfig()

    # Environment
    environment: str = "production"
    debug: bool = False

    def validate_configuration(self) -> List[str]:
        """Validate complete configuration and return warnings."""
        warnings = []

        # Check critical role configuration
        try:
            self.roles.get_role_id('admin')
            self.roles.get_role_id('owner')
        except ValueError as e:
            warnings.append(f"Role configuration: {e}")

        # Check security configuration
        if self.security.api_secret == "" or len(
                self.security.api_secret) < 16:
            warnings.append(
                "API secret is not set or too short (minimum 16 characters)")

        # Check backup configuration
        if not self.backup.is_github_configured:
            warnings.append(
                "GitHub backup not configured (GITHUB_TOKEN and GITHUB_BACKUP_REPO required)"
            )

        # Check database configuration
        if "sqlite" not in self.database.url.lower(
        ) and not self.database.url.startswith("postgresql"):
            warnings.append("Database URL might be invalid")

        return warnings

    def get_role_id(self, role_name: str) -> int:
        """Convenience method to get role ID."""
        return self.roles.get_role_id(role_name)


# Global settings instance
settings = Settings()
