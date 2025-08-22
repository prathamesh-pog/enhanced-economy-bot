"""Main entry point for Spirit Bot Enterprise Edition - FULLY FIXED VERSION."""

import asyncio
import logging
import signal
import sys
import os
from datetime import datetime, timezone

import discord
from discord.ext import commands

# Import your bot components
from src.core.database import DatabaseManager
from src.core.config import DatabaseConfig
from src.tasks.background_tasks import BackgroundTasks
from src.web.app import create_flask_app, run_flask_app

# Only import backup service if GitHub is configured
GITHUB_CONFIGURED = bool(os.getenv('GITHUB_TOKEN') and os.getenv('GITHUB_BACKUP_REPO'))
if GITHUB_CONFIGURED:
    from src.services.backup_service import EnhancedGitHubBackupService

from dotenv import load_dotenv
load_dotenv()

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('spirit_bot.log'),
        logging.StreamHandler(sys.stdout)
    ]
)

logger = logging.getLogger(__name__)

# Bot configuration
BOT_TOKEN = os.getenv('DISCORD_BOT_TOKEN', 'YOUR_BOT_TOKEN_HERE')
DATABASE_URL = os.getenv('DATABASE_URL', 'sqlite+aiosqlite:///spirit_bot.db')

# Discord bot setup
intents = discord.Intents.all()


class SpiritBot(commands.Bot):
    """Enhanced Discord bot with enterprise features and scheduled backups."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.db = None
        self.background_tasks = None
        self.backup_service = None
        self.flask_thread = None
        self.start_time = datetime.now(timezone.utc)
        self._shutdown_initiated = False

    async def setup_hook(self):
        """Initialize bot components on startup."""
        logger.info("🔄 Initializing Spirit Bot Enterprise Edition...")

        # Initialize database
        db_config = DatabaseConfig(url=DATABASE_URL, echo=False)
        self.db = DatabaseManager(db_config)
        await self.db.initialize()
        logger.info("✅ Database initialized")

        # Initialize enhanced backup service ONLY if GitHub is configured
        if GITHUB_CONFIGURED:
            try:
                backup_settings = self.create_backup_settings()
                self.backup_service = EnhancedGitHubBackupService(backup_settings)
                await self.backup_service.start_scheduled_backups()
                logger.info("✅ Enhanced backup service initialized with fixed schedule")
            except Exception as e:
                logger.error(f"❌ Failed to initialize backup service: {e}")
                logger.warning("⚠️ Bot will continue without backup service")
                self.backup_service = None
        else:
            logger.info("ℹ️ GitHub backup not configured - backup service disabled")
            self.backup_service = None

        # Initialize background tasks
        self.background_tasks = BackgroundTasks(self)
        logger.info("✅ Background tasks initialized")

        # Start Flask web server
        flask_app = create_flask_app(self)
        self.flask_thread = run_flask_app(host='0.0.0.0', port=8000)
        self.flask_app = flask_app
        logger.info("🌐 Flask web server started on http://0.0.0.0:8000")

        # Load all cogs
        await self.load_all_cogs()

    def create_backup_settings(self):
        """Create minimal settings object for backup service - FIXED VERSION."""
        class DatabaseSettings:
            def __init__(self, url: str):
                self.url = url

        class BackupSettings:
            def __init__(self, db_url: str):
                self.database = DatabaseSettings(db_url)
                # Don't add any extra attributes that might cause validation errors

        return BackupSettings(DATABASE_URL)

    async def load_all_cogs(self):
        """Load all bot cogs with enhanced error handling."""
        cogs_to_load = [
            'src.cogs.admin',
            'src.cogs.economy',
            'src.cogs.gambling', 
            'src.cogs.leaderboard',
            'src.cogs.shop',
            'src.cogs.utility',
            'src.events.listeners',
            'src.utils.error_handling'
        ]

        loaded_count = 0
        for cog in cogs_to_load:
            try:
                await self.load_extension(cog)
                logger.info(f"✅ Loaded cog: {cog}")
                loaded_count += 1
            except Exception as e:
                logger.error(f"❌ Failed to load cog {cog}: {e}")

        logger.info(f"📦 Loaded {loaded_count}/{len(cogs_to_load)} cogs successfully")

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

        # Check backup service status
        if self.backup_service:
            try:
                status = await self.backup_service.get_backup_status()
                if status['scheduler_running']:
                    next_backup_time = status['time_until_next']
                    logger.info(f"📅 Backup service active - Next backup in {next_backup_time}")
                else:
                    logger.warning("⚠️ Backup scheduler not running")

                # Test GitHub connection
                success, message = await self.backup_service.test_github_connection()
                if success:
                    logger.info("✅ GitHub backup connection verified")
                else:
                    logger.warning(f"⚠️ GitHub backup connection issue: {message}")

            except Exception as e:
                logger.error(f"❌ Error checking backup service: {e}")

        # Set bot activity
        activity = discord.Activity(
            type=discord.ActivityType.watching,
            name="over the Spirit Realm | !help"
        )
        await self.change_presence(activity=activity, status=discord.Status.online)

    async def on_command_error(self, ctx, error):
        """Global command error handler with enhanced logging."""
        if not hasattr(ctx.command, 'on_error'):
            # Log the error with more context
            command_name = ctx.command.name if ctx.command else "Unknown"
            user_info = f"{ctx.author} (ID: {ctx.author.id})"
            guild_info = f"{ctx.guild.name} (ID: {ctx.guild.id})" if ctx.guild else "DM"

            logger.error(f"❌ Command '{command_name}' failed for {user_info} in {guild_info}: {error}")

    async def close(self):
        """Enhanced graceful shutdown with backup protection - FIXED VERSION."""
        if self._shutdown_initiated:
            return  # Prevent multiple shutdown attempts

        self._shutdown_initiated = True
        logger.info("🛑 Shutting down Spirit Bot Enterprise Edition...")

        # Graceful backup service shutdown
        if self.backup_service:
            try:
                logger.info("🔄 Initiating backup service graceful shutdown...")
                await self.backup_service.graceful_shutdown()
                logger.info("✅ Backup service shutdown complete")
            except Exception as e:
                logger.error(f"❌ Error during backup service shutdown: {e}")

        # Stop background tasks
        if self.background_tasks:
            try:
                self.background_tasks.stop_all_tasks()
                logger.info("✅ Background tasks stopped")
            except Exception as e:
                logger.error(f"❌ Error stopping background tasks: {e}")

        # Close database connections
        if self.db:
            try:
                await self.db.close()
                logger.info("✅ Database connections closed")
            except Exception as e:
                logger.error(f"❌ Error closing database: {e}")

        # Close bot connection
        try:
            await super().close()
            logger.info("✅ Bot shutdown complete")
        except Exception as e:
            logger.error(f"❌ Error during bot close: {e}")


def setup_signal_handlers(bot_instance):
    """Setup signal handlers for graceful shutdown - FIXED VERSION."""
    def signal_handler(sig, frame):
        logger.info(f"🔔 Received signal {sig}, initiating graceful shutdown...")

        # FIXED: Don't try to run event loop operations from signal handler
        # Just set a shutdown flag and exit - let the existing event loop handle cleanup
        if not bot_instance.is_closed() and not bot_instance._shutdown_initiated:
            # Schedule shutdown on the existing event loop
            try:
                loop = asyncio.get_running_loop()
                # Create task to shutdown gracefully
                loop.create_task(bot_instance.close())
                # Give time for graceful shutdown
                asyncio.get_event_loop().call_later(5.0, lambda: sys.exit(0))
            except RuntimeError:
                # If no event loop is running, exit immediately
                logger.warning("No event loop running, forcing exit")
                sys.exit(0)
        else:
            sys.exit(0)

    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)


async def main():
    """Main entry point - ENHANCED VERSION."""
    # Validate token
    if BOT_TOKEN == 'YOUR_BOT_TOKEN_HERE' or not BOT_TOKEN:
        logger.error("❌ Discord bot token not configured!")
        logger.error("Set DISCORD_BOT_TOKEN environment variable")
        sys.exit(1)

    # Log backup configuration status
    github_token = os.getenv('GITHUB_TOKEN')
    github_repo = os.getenv('GITHUB_BACKUP_REPO')

    if not github_token or not github_repo:
        logger.warning("⚠️ GitHub backup not configured - backups will be local only")
        logger.warning("Set GITHUB_TOKEN and GITHUB_BACKUP_REPO for cloud backups")
    else:
        logger.info("✅ GitHub backup configuration detected")

    # Create bot instance
    bot = SpiritBot(command_prefix='!', intents=intents, help_command=None)

    # Setup signal handlers
    setup_signal_handlers(bot)

    try:
        # Start the bot
        logger.info("🚀 Starting Spirit Bot Enterprise Edition...")
        await bot.start(BOT_TOKEN)
    except discord.LoginFailure:
        logger.error("❌ Invalid bot token! Please check your token.")
        sys.exit(1)
    except KeyboardInterrupt:
        logger.info("👋 Bot stopped by user (Ctrl+C)")
    except Exception as e:
        logger.exception(f"❌ Unexpected error during bot execution: {e}")
        sys.exit(1)
    finally:
        # Ensure cleanup
        if not bot.is_closed():
            try:
                await bot.close()
            except Exception as e:
                logger.error(f"Error during final cleanup: {e}")


if __name__ == '__main__':
    # Print enhanced startup banner
    print("=" * 70)
    print("🌟✨ SPIRIT BOT ENTERPRISE EDITION ✨🌟")
    print("Advanced Discord Economy & Gaming System")
    print("🛡️ Enhanced Backup & Data Protection System 🛡️")
    print("=" * 70)
    print()

    # Print configuration status
    print("🔧 Configuration Status:")
    discord_token_status = "✅ Set" if os.getenv('DISCORD_BOT_TOKEN', 'YOUR_BOT_TOKEN_HERE') != 'YOUR_BOT_TOKEN_HERE' else "❌ Not Set"
    github_token_status = "✅ Set" if os.getenv('GITHUB_TOKEN') else "❌ Not Set"
    github_repo_status = "✅ Set" if os.getenv('GITHUB_BACKUP_REPO') else "❌ Not Set"
    database_status = "✅ Set" if os.getenv('DATABASE_URL') else "📁 Using Default"

    print(f"   Discord Token: {discord_token_status}")
    print(f"   GitHub Token:  {github_token_status}")
    print(f"   GitHub Repo:   {github_repo_status}")
    print(f"   Database URL:  {database_status}")
    print()

    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("👋 Bot stopped by user")
        sys.exit(0)
    except Exception as e:
        logger.exception(f"💥 Fatal error: {e}")
        sys.exit(1)
