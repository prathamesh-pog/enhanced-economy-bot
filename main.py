"""Main entry point for Spirit Bot Enterprise Edition - FULLY FIXED VERSION."""

import asyncio
import logging
import signal
import sys
import os
from datetime import datetime, timezone
from typing import Dict, Any, Union  # FIXED: Added Union for type compatibility

import discord
from discord.ext import commands

# Import your bot components
from src.core.database import DatabaseManager
from src.core.config import DatabaseConfig, BotConfig, Settings
from src.tasks.background_tasks import BackgroundTasks
from src.web.app import create_flask_app, run_flask_app
from src.core.config import settings
from typing import TYPE_CHECKING

from dotenv import load_dotenv

load_dotenv()


# Dummy backup service for when GitHub is not configured
class BackupService:

    def __init__(self, settings=None):
        pass

    async def start_scheduled_backups(self):
        pass

    async def graceful_shutdown(self):
        pass

    async def create_database_backup(self):
        """Dummy method to prevent background task errors."""
        return None

    async def get_backup_status(self):
        return {
            'scheduler_running': False,
            'next_backup': 'N/A',
            'time_until_next': 'N/A',
            'github_configured': False,
            'local_backup_count': 0,
            'emergency_backup_count': 0
        }


# FIXED: Safer conditional import to resolve type incompatibility
GITHUB_CONFIGURED = bool(
    os.getenv('GITHUB_TOKEN') and os.getenv('GITHUB_BACKUP_REPO'))

if TYPE_CHECKING or GITHUB_CONFIGURED:
    from src.services.backup_service import EnhancedGitHubBackupService as BackupServiceReal
    BackupService = BackupServiceReal  # type: ignore[assignment]

# ADD this function:
def validate_critical_config():
    """Validate critical configuration before startup."""
    errors = []
    warnings = []

    # Check bot token
    if not os.getenv('DISCORD_BOT_TOKEN') or os.getenv('DISCORD_BOT_TOKEN') == 'YOUR_BOT_TOKEN_HERE':
        errors.append("DISCORD_BOT_TOKEN not set or invalid")

    # Check database URL
    db_url = os.getenv('DATABASE_URL')
    if db_url and not (db_url.startswith('sqlite') or db_url.startswith('postgresql')):
        warnings.append("Database URL format may be invalid")

    # Check role configuration
    role_errors = settings.roles.validate_all_roles()
    warnings.extend(role_errors)

    # Check GitHub backup
    if not (os.getenv('GITHUB_TOKEN') and os.getenv('GITHUB_BACKUP_REPO')):
        warnings.append("GitHub backup not configured - local backups only")

    return errors, warnings

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('spirit_bot.log'),
        logging.StreamHandler(sys.stdout)
    ])

logger = logging.getLogger(__name__)

# Bot configuration
BOT_TOKEN = os.getenv('DISCORD_BOT_TOKEN', 'YOUR_BOT_TOKEN_HERE')
DATABASE_URL = os.getenv('DATABASE_URL', 'sqlite+aiosqlite:///spirit_bot.db')

# Discord bot setup
intents = discord.Intents.all()

# Settings are imported from src.core.config


def validate_startup_config():
    """Validate configuration before starting bot."""
    print("🔧 Validating configuration...")

    warnings = settings.validate_configuration()
    if warnings:
        print("⚠️  Configuration warnings:")
        for warning in warnings:
            print(f"   • {warning}")
        print()

    print("📋 Configuration summary:")
    print(f"   • Environment: {settings.environment}")
    print(f"   • Debug mode: {settings.debug}")
    print(f"   • Database: {settings.database.url}")
    print(
        f"   • GitHub backup: {'✅ Configured' if settings.backup.is_github_configured else '❌ Not configured'}"
    )
    print(
        f"   • Flask API: {settings.security.flask_host}:{settings.security.flask_port}"
    )
    print(
        f"   • Role configuration: {'✅ Valid' if not any('Role configuration' in w for w in warnings) else '❌ Issues found'}"
    )
    print()


# ADD this call at the beginning of main():


class SpiritBot(commands.Bot):
    """Enhanced Discord bot with enterprise features and scheduled backups."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.db = None
        self.background_tasks = None
        self.backup_service: Union[BackupService,
                                   None] = None  # FIXED: Type annotation
        self.flask_thread = None
        self.start_time = datetime.now(timezone.utc)

    async def get_service_status(self) -> Dict[str, Any]:
        """Get comprehensive service status for monitoring."""
        status = {
            'database':
            bool(self.db),
            'backup_service':
            bool(self.backup_service),
            'background_tasks':
            bool(self.background_tasks),
            'web_server':
            bool(getattr(self, 'flask_app', None)),
            'metrics_service':
            bool(getattr(self, 'metrics_service', None)),
            'health_service':
            bool(getattr(self, 'health_service', None)),
            'cogs_loaded':
            len(self.cogs),
            'initialization_time':
            getattr(self, 'initialization_complete_time', None)
        }

        # Add detailed backup status if available
        if self.backup_service:
            try:
                backup_status = await self.backup_service.get_backup_status()
                status['backup_details'] = {
                    'scheduler_running':
                    backup_status.get('scheduler_running', False),
                    'next_backup':
                    backup_status.get('time_until_next', 'Unknown'),
                    'github_configured':
                    backup_status.get('github_configured', False)
                }
            except Exception as e:
                status['backup_details'] = {'error': str(e)}

        return status

    async def setup_hook(self):
        """Initialize bot components on startup - ENHANCED VERSION."""
        logger.info("🔄 Initializing Spirit Bot Enterprise Edition...")

        initialization_errors = []

        # 1. Initialize database (CRITICAL - must succeed)
        try:
            db_config = DatabaseConfig(url=DATABASE_URL, echo=False)
            self.db = DatabaseManager(db_config)
            await self.db.initialize()
            logger.info("✅ Database initialized")
        except Exception as e:
            logger.error(f"❌ CRITICAL: Database initialization failed: {e}")
            raise  # Stop bot if database fails

        # 2. Initialize backup service (optional) - FIXED
        try:
            backup_settings = self.create_backup_settings()
            if GITHUB_CONFIGURED:
                self.backup_service = BackupService(backup_settings)
                await self.backup_service.start_scheduled_backups()
                logger.info("✅ Enhanced backup service initialized")
            else:
                logger.info(
                    "ℹ️ GitHub backup not configured - using dummy service")
                self.backup_service = BackupService(
                    backup_settings)  # Use dummy service
        except Exception as e:
            logger.error(f"❌ Backup service initialization failed: {e}")
            logger.debug(f"Backup error details: {str(e)}")
            # Create dummy backup service as fallback
            self.backup_service = BackupService()
            initialization_errors.append("Backup Service")

        # 3. Initialize metrics service (optional)
        try:
            from src.services.metrics_service import EnhancedMetricsService  # noqa: E402
            self.metrics_service = EnhancedMetricsService()
            await self.metrics_service.start_collection()
            logger.info("✅ Metrics service initialized")
        except Exception as e:
            logger.error(f"❌ Failed to initialize metrics service: {e}")
            self.metrics_service = None
            initialization_errors.append("Metrics Service")

        # 4. Initialize health service (optional)
        try:
            from src.services.health_service import EnhancedHealthService  # noqa: E402
            self.health_service = EnhancedHealthService(self, self.db)
            await self.health_service.start_monitoring()
            logger.info("✅ Health monitoring service initialized")
        except Exception as e:
            logger.error(f"❌ Failed to initialize health service: {e}")
            self.health_service = None
            initialization_errors.append("Health Service")

        # 5. Initialize background tasks
        try:
            self.background_tasks = BackgroundTasks(self)
            logger.info("✅ Background tasks initialized")
        except Exception as e:
            logger.error(f"❌ Failed to initialize background tasks: {e}")
            self.background_tasks = None
            initialization_errors.append("Background Tasks")

        # 6. Start Flask web server
        try:
            flask_app = create_flask_app(self)
            self.flask_thread = run_flask_app(host='0.0.0.0', port=8000)
            self.flask_app = flask_app
            logger.info("🌐 Flask web server started")
        except Exception as e:
            logger.error(f"❌ Failed to start Flask web server: {e}")
            self.flask_thread = None
            initialization_errors.append("Web Server")

        # 7. Load all cogs
        await self.load_all_cogs()

        # 8. Log initialization summary
        if initialization_errors:
            logger.warning(
                f"⚠️ Initialization completed with errors in: {', '.join(initialization_errors)}"
            )
        else:
            logger.info("✅ All services initialized successfully")

        self.initialization_complete_time = datetime.now(timezone.utc)
        logger.info("🚀 Spirit Bot Enterprise Edition initialization complete!")

    def create_backup_settings(self):
        """Create pydantic-compatible settings object for backup service."""
        return Settings(database=DatabaseConfig(url=DATABASE_URL),
                        bot=BotConfig(token=BOT_TOKEN))

    async def load_all_cogs(self):
        """Load all bot cogs with error handling."""
        cogs_to_load = [
            'src.cogs.admin', 'src.cogs.economy', 'src.cogs.gambling',
            'src.cogs.leaderboard', 'src.cogs.shop', 'src.cogs.utility',
            'src.events.listeners', 'src.utils.error_handling'
        ]

        for cog in cogs_to_load:
            try:
                await self.load_extension(cog)
                logger.info(f"✅ Loaded cog: {cog}")
            except Exception as e:
                logger.error(f"❌ Failed to load cog {cog}: {e}")

        logger.info(f"📦 Loaded {len(self.cogs)} cogs successfully")

    async def on_ready(self):
        """Called when bot is ready."""
        bot_name = self.user.name if self.user else "Unknown Bot"
        logger.info(f"🤖 {bot_name} is ready!")
        logger.info(f"🏰 Connected to {len(self.guilds)} guilds")

        total_members = sum(guild.member_count or 0 for guild in self.guilds)
        logger.info(f"👥 Serving {total_members} users")

        # Start background tasks
        if self.background_tasks:
            self.background_tasks.start_all_tasks()
            logger.info("🔄 Background tasks started")

        # Set bot activity
        activity = discord.Activity(type=discord.ActivityType.watching,
                                    name="over the Spirit Realm | !help")
        await self.change_presence(activity=activity,
                                   status=discord.Status.online)

    async def close(self):
        """Enhanced graceful shutdown with backup protection."""
        logger.info("🛑 Shutting down Spirit Bot Enterprise Edition...")

        # Graceful backup service shutdown
        if self.backup_service:
            try:
                await self.backup_service.graceful_shutdown()
                logger.info("✅ Backup service shutdown complete")
            except Exception as e:
                logger.error(f"❌ Error during backup service shutdown: {e}")

        # Stop background tasks
        if self.background_tasks:
            self.background_tasks.stop_all_tasks()
            logger.info("✅ Background tasks stopped")

        # Close database connections
        if self.db:
            await self.db.close()
            logger.info("✅ Database connections closed")

        # Close bot connection
        await super().close()
        logger.info("✅ Bot shutdown complete")


def setup_signal_handlers(bot_instance):
    """Setup signal handlers for graceful shutdown - FIXED VERSION."""

    def signal_handler(sig, frame):
        logger.info(
            f"🔔 Received signal {sig}, initiating graceful shutdown...")

        # FIXED: Don't try to run event loop operations from signal handler
        if not bot_instance.is_closed():
            try:
                # Schedule shutdown on the existing event loop
                loop = asyncio.get_running_loop()
                loop.create_task(bot_instance.close())
                # Give time for graceful shutdown then exit
                asyncio.get_event_loop().call_later(3.0, lambda: sys.exit(0))
            except RuntimeError:
                # No event loop running, exit immediately
                logger.warning("No event loop running, forcing exit")
                sys.exit(0)
        else:
            sys.exit(0)

    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)


async def main():
    """Main entry point."""
    # Validate token
    if BOT_TOKEN == 'YOUR_BOT_TOKEN_HERE' or not BOT_TOKEN:
        logger.error("❌ Discord bot token not configured!")
        sys.exit(1)

    # Create bot instance
    bot = SpiritBot(command_prefix='!', intents=intents, help_command=None)

    # Setup signal handlers
    setup_signal_handlers(bot)

    try:
        # Start the bot
        logger.info("🚀 Starting Spirit Bot Enterprise Edition...")
        await bot.start(BOT_TOKEN)
    except discord.LoginFailure:
        logger.error("❌ Invalid bot token!")
    except Exception as e:
        logger.exception(f"❌ Unexpected error: {e}")
    finally:
        if not bot.is_closed():
            await bot.close()


if __name__ == '__main__':
    # Print startup banner
    print("=" * 70)
    print("🌟✨ SPIRIT BOT ENTERPRISE EDITION ✨🌟")
    print("Advanced Discord Economy & Gaming System")
    print("🛡️ Enhanced Backup & Data Protection System 🛡️")
    print("=" * 70)
    print()

    # Print configuration status
    print("🔧 Configuration Status:")
    print(
        f"   Discord Token: {'✅ Set' if os.getenv('DISCORD_BOT_TOKEN') != 'YOUR_BOT_TOKEN_HERE' else '❌ Not Set'}"
    )
    print(
        f"   GitHub Token:  {'✅ Set' if os.getenv('GITHUB_TOKEN') else '❌ Not Set'}"
    )
    print(
        f"   GitHub Repo:   {'✅ Set' if os.getenv('GITHUB_BACKUP_REPO') else '❌ Not Set'}"
    )
    print(
        f"   Database URL:  {'✅ Set' if os.getenv('DATABASE_URL') else '📁 Using Default'}"
    )
    print()

    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("👋 Bot stopped by user")
    except Exception as e:
        logger.exception(f"💥 Fatal error: {e}")
