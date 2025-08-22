"""Main entry point for Spirit Bot Enterprise Edition."""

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

from dotenv import load_dotenv
load_dotenv()  # Add this line after imports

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
DATABASE_URL = os.getenv('DATABASE_URL', 'sqlite:///spirit_bot.db')

# Discord bot setup
intents = discord.Intents.all()


class SpiritBot(commands.Bot):
    """Enhanced Discord bot with enterprise features."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.db = None
        self.background_tasks = None
        self.flask_thread = None
        self.start_time = datetime.now(timezone.utc)

    async def setup_hook(self):
        """Initialize bot components on startup."""
        logger.info("🔄 Initializing Spirit Bot Enterprise Edition...")

        # Initialize database
        db_config = DatabaseConfig(url=DATABASE_URL, echo=False)
        self.db = DatabaseManager(db_config)
        await self.db.initialize()
        logger.info("✅ Database initialized")

        # Initialize background tasks
        self.background_tasks = BackgroundTasks(self)
        logger.info("✅ Background tasks initialized")

        # Start Flask web server and store reference
        flask_app = create_flask_app(self)
        self.flask_thread = run_flask_app(host='0.0.0.0', port=8000)
        # Store flask_app in bot instance to avoid unused variable warning
        self.flask_app = flask_app
        logger.info("🌐 Flask web server started on http://0.0.0.0:8000")

        # Load all cogs
        await self.load_all_cogs()

    async def load_all_cogs(self):
        """Load all bot cogs."""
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

        for cog in cogs_to_load:
            try:
                await self.load_extension(cog)
                logger.info(f"✅ Loaded cog: {cog}")
            except Exception as e:
                logger.error(f"❌ Failed to load cog {cog}: {e}")

        logger.info(f"📦 Loaded {len(self.cogs)} cogs successfully")

    async def on_ready(self):
        """Called when bot is ready."""
        # FIXED: Check if self.user is not None before accessing .name
        bot_name = self.user.name if self.user else "Unknown Bot"
        logger.info(f"🤖 {bot_name} is ready!")
        logger.info(f"🏰 Connected to {len(self.guilds)} guilds")

        # FIXED: Safely handle guild member count with None values
        total_members = sum(guild.member_count or 0 for guild in self.guilds)
        logger.info(f"👥 Serving {total_members} users")

        # Start background tasks
        if self.background_tasks:
            self.background_tasks.start_all_tasks()
            logger.info("🔄 Background tasks started")

        # Set bot activity
        activity = discord.Activity(
            type=discord.ActivityType.watching,
            name="over the Spirit Realm | !help"
        )
        await self.change_presence(activity=activity, status=discord.Status.online)

    async def on_command_error(self, ctx, error):
        """Global command error handler."""
        # The GlobalErrorHandler cog will handle this automatically
        # This method can remain empty or add additional logging
        if not hasattr(ctx.command, 'on_error'):
            logger.error(f"Unhandled command error in {ctx.command}: {error}")

    async def close(self):
        """Graceful shutdown."""
        logger.info("🛑 Shutting down Spirit Bot...")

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
    """Setup signal handlers for graceful shutdown."""
    def signal_handler(sig, frame):
        logger.info(f"🔔 Received signal {sig}, initiating shutdown...")
        asyncio.create_task(bot_instance.close())
        sys.exit(0)

    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)


async def main():
    """Main entry point."""
    # Validate token
    if BOT_TOKEN == 'YOUR_BOT_TOKEN_HERE' or not BOT_TOKEN:
        logger.error("❌ Discord bot token not configured!")
        logger.error("Set DISCORD_BOT_TOKEN environment variable or update main.py")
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
        logger.error("❌ Invalid bot token! Please check your token.")
    except Exception as e:
        logger.exception(f"❌ Unexpected error: {e}")
    finally:
        # Ensure cleanup
        if not bot.is_closed():
            await bot.close()


if __name__ == '__main__':
    # Print startup banner
    print("=" * 60)
    print("🌟 SPIRIT BOT ENTERPRISE EDITION 🌟")
    print("Advanced Discord Economy & Gaming System")
    print("=" * 60)

    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("👋 Bot stopped by user")
    except Exception as e:
        logger.exception(f"💥 Fatal error: {e}")
