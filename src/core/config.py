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

    @field_validator('admin', 'hmw', 'booster', 'owner', 'temp_admin', mode='before')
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
                    raise ValueError(f"Invalid role ID for {field_name}: {env_value}")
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

    def validate_all_roles(self) -> List[str]:
        """Validate all role configurations and return missing ones."""
        missing_roles = []
        required_roles = ['admin', 'owner']  # Critical roles
        optional_roles = ['hmw', 'booster', 'temp_admin']

        for role in required_roles:
            try:
                self.get_role_id(role)
            except ValueError:
                missing_roles.append(f"Required role '{role}' not configured")

        for role in optional_roles:
            if getattr(self, role, 0) == 0:
                missing_roles.append(f"Optional role '{role}' not configured")

        return missing_roles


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
                print(f"⚠️ WARNING: No API_SECRET set. Generated temporary secret: {generated_secret}")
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
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        env_nested_delimiter="__",
        case_sensitive=False,
        extra="ignore"  # This is the KEY FIX - ignore extra fields
    )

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

    def __init__(self, **data):
        # Handle flat environment variables and map them to nested structure
        env_data = {}

        # Bot configuration from environment
        if os.getenv('DISCORD_BOT_TOKEN'):
            env_data['bot'] = {'token': os.getenv('DISCORD_BOT_TOKEN')}

        # Role configuration from environment
        role_data = {}
        for role_name, env_var in [
            ('admin', 'ADMIN_ROLE_ID'),
            ('hmw', 'HMW_ROLE_ID'), 
            ('booster', 'BOOSTER_ROLE_ID'),
            ('owner', 'OWNER_ROLE_ID'),
            ('temp_admin', 'TEMP_ADMIN_ROLE_ID')
        ]:
            env_value = os.getenv(env_var)
            if env_value:
                try:
                    role_data[role_name] = int(env_value)
                except ValueError:
                    print(f"⚠️ Invalid {env_var}: {env_value}")

        if role_data:
            env_data['roles'] = role_data

        # Security configuration from environment
        security_data = {}
        if os.getenv('API_SECRET'):
            security_data['api_secret'] = os.getenv('API_SECRET')
        if os.getenv('FLASK_HOST'):
            security_data['flask_host'] = os.getenv('FLASK_HOST')
        flask_port_env = os.getenv('FLASK_PORT')
        if flask_port_env:
            try:
                security_data['flask_port'] = int(flask_port_env)
            except ValueError:
                pass
        rate_limit_requests_env = os.getenv('RATE_LIMIT_REQUESTS')
        if rate_limit_requests_env:
            try:
                security_data['rate_limit_requests'] = int(rate_limit_requests_env)
            except ValueError:
                pass
        rate_limit_window_env = os.getenv('RATE_LIMIT_WINDOW')
        if rate_limit_window_env:
            try:
                security_data['rate_limit_window'] = int(rate_limit_window_env)
            except ValueError:
                pass

        if security_data:
            env_data['security'] = security_data

        # Backup configuration from environment
        backup_data = {}
        if os.getenv('GITHUB_TOKEN'):
            backup_data['github_token'] = os.getenv('GITHUB_TOKEN')
        if os.getenv('GITHUB_BACKUP_REPO'):
            backup_data['github_repo'] = os.getenv('GITHUB_BACKUP_REPO')
        max_local_backups_env = os.getenv('MAX_LOCAL_BACKUPS')
        if max_local_backups_env:
            try:
                backup_data['max_local_backups'] = int(max_local_backups_env)
            except ValueError:
                pass
        emergency_backup_env = os.getenv('EMERGENCY_BACKUP_ENABLED')
        if emergency_backup_env:
            backup_data['emergency_backup_enabled'] = emergency_backup_env.lower() == 'true'

        if backup_data:
            env_data['backup'] = backup_data

        # Database configuration
        if os.getenv('DATABASE_URL'):
            env_data['database'] = {'url': os.getenv('DATABASE_URL')}

        # Merge with provided data
        env_data.update(data)

        super().__init__(**env_data)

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
        if self.security.api_secret == "" or len(self.security.api_secret) < 16:
            warnings.append("API secret is not set or too short (minimum 16 characters)")

        # Check backup configuration
        if not self.backup.is_github_configured:
            warnings.append("GitHub backup not configured (GITHUB_TOKEN and GITHUB_BACKUP_REPO required)")

        # Check database configuration
        if "sqlite" not in self.database.url.lower() and not self.database.url.startswith("postgresql"):
            warnings.append("Database URL might be invalid")

        return warnings

    def validate_startup_config(self) -> Dict[str, bool]:
        """Comprehensive startup configuration validation."""
        validation_results = {
            'database_url': bool(self.database.url),
            'discord_token': bool(os.getenv('DISCORD_BOT_TOKEN')),
            'required_roles': len([r for r in ['admin', 'owner'] if getattr(self.roles, r, 0) > 0]) == 2,
            'backup_encryption': bool(os.getenv('BACKUP_ENCRYPTION_KEY')),
            'github_backup': bool(os.getenv('GITHUB_TOKEN') and os.getenv('GITHUB_BACKUP_REPO')),
        }
        
        return validation_results
    
    def get_startup_warnings(self) -> List[str]:
        """Get list of startup warnings for missing configurations."""
        warnings = []
        validation = self.validate_startup_config()
        
        if not validation['database_url']:
            warnings.append("Database URL not configured - using default SQLite")
        if not validation['discord_token']:
            warnings.append("Discord token missing - bot will not start")
        if not validation['required_roles']:
            warnings.append("Required roles (admin/owner) not configured")
        if not validation['backup_encryption']:
            warnings.append("Backup encryption not configured - using default key")
        if not validation['github_backup']:
            warnings.append("GitHub backup not configured - local backups only")
            
        return warnings

    def get_role_id(self, role_name: str) -> int:
        """Convenience method to get role ID."""
        return self.roles.get_role_id(role_name)


# Global settings instance
settings = Settings()
