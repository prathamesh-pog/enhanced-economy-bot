#!/usr/bin/env python3
"""
Enterprise Discord Bot - Main Application
Modern, scalable Discord bot with proper architecture
"""

import asyncio
import logging
from typing import Optional

import discord
from discord.ext import commands

from src.core.config import Settings
from src.core.database import DatabaseManager
from src.core.logging import setup_logging
from src.core.exceptions import BotStartupError
from src.services.health_service import HealthService
from src.services.metrics_service import MetricsService
from src.cogs.economy import EconomyCog
from src.cogs.gambling import GamblingCog
from src.cogs.admin import AdminCog
from src.cogs.utility import UtilityCog


class EnterpriseBot(commands.Bot):
    """Main bot class with enterprise features."""

    def __init__(self, settings: Settings):
        self.settings = settings
        self.db: Optional[DatabaseManager] = None
        self.health_service: Optional[HealthService] = None
        self.metrics_service: Optional[MetricsService] = None

        # Configure bot intents
        intents = discord.Intents.default()
        intents.message_content = True
        intents.members = True

        super().__init__(
            command_prefix=settings.bot.command_prefix,
            intents=intents,
            help_command=None,
            case_insensitive=True,
            strip_after_prefix=True
        )

    async def setup_hook(self) -> None:
        """Setup hook called when bot is starting."""
        logger = logging.getLogger(__name__)
        logger.info("🚀 Starting Enterprise Discord Bot...")

        try:
            # Initialize core services
            await self._initialize_services()

            # Load cogs
            await self._load_cogs()

            # Setup background tasks
            await self._setup_background_tasks()

            logger.info("✅ Bot setup completed successfully")

        except Exception as e:
            logger.exception("❌ Failed to setup bot")
            raise BotStartupError(f"Bot setup failed: {e}")

    async def _initialize_services(self) -> None:
        """Initialize all core services."""
        # Database
        self.db = DatabaseManager(self.settings.database)
        await self.db.initialize()

        # Health monitoring
        self.health_service = HealthService(self.db)

        # Metrics collection
        self.metrics_service = MetricsService()

    async def _load_cogs(self) -> None:
        """Load all bot cogs."""
        cogs_to_load = [
            EconomyCog,
            GamblingCog,
            AdminCog,
            UtilityCog
        ]

        for cog_class in cogs_to_load:
            try:
                await self.add_cog(cog_class(self))
                logging.getLogger(__name__).info(f"✅ Loaded {cog_class.__name__}")
            except Exception as e:
                logging.getLogger(__name__).error(f"❌ Failed to load {cog_class.__name__}: {e}")

    async def _setup_background_tasks(self) -> None:
        """Setup background tasks."""
        if self.health_service:
            await self.health_service.start_monitoring()

        if self.metrics_service:
            await self.metrics_service.start_collection()

    async def on_ready(self) -> None:
        """Called when bot is ready."""
        logger = logging.getLogger(__name__)
        logger.info(f"🤖 {self.user} is ready!")
        logger.info(f"📊 Connected to {len(self.guilds)} guilds")

        # Calculate total users (handle None values)
        total_users = sum(guild.member_count or 0 for guild in self.guilds)
        logger.info(f"👥 Serving {total_users} users")

        # Update metrics
        if self.metrics_service:
            await self.metrics_service.update_connection_metrics(
                guilds=len(self.guilds),
                users=total_users
            )

    async def on_command_error(self, ctx: commands.Context, error: commands.CommandError) -> None:
        """Global error handler."""
        logger = logging.getLogger(__name__)

        # Update error metrics
        if self.metrics_service:
            await self.metrics_service.increment_error_counter(type(error).__name__)

        # Handle specific errors
        if isinstance(error, commands.CommandOnCooldown):
            await ctx.send(
                f"⏰ Command on cooldown. Try again in {error.retry_after:.1f}s",
                delete_after=10
            )
        elif isinstance(error, commands.MissingPermissions):
            await ctx.send("❌ You don't have permission to use this command.", delete_after=10)
        elif isinstance(error, commands.BadArgument):
            await ctx.send("❌ Invalid argument provided.", delete_after=10)
        else:
            logger.error(f"Unhandled error in {ctx.command}: {error}", exc_info=error)
            await ctx.send("❌ An unexpected error occurred.", delete_after=10)

    async def close(self) -> None:
        """Graceful shutdown."""
        logger = logging.getLogger(__name__)
        logger.info("🛑 Shutting down bot...")

        # Stop services
        if self.health_service:
            await self.health_service.stop_monitoring()

        if self.db:
            await self.db.close()

        await super().close()
        logger.info("✅ Bot shutdown complete")


async def main():
    """Main entry point."""
    # Load configuration
    settings = Settings()

    # Setup logging
    setup_logging(settings.logging)
    logger = logging.getLogger(__name__)

    try:
        # Validate configuration
        if not settings.bot.token:
            raise BotStartupError("Discord bot token not configured")

        # Create and start bot
        bot = EnterpriseBot(settings)

        async with bot:
            await bot.start(settings.bot.token)

    except KeyboardInterrupt:
        logger.info("🛑 Received shutdown signal")
    except Exception as e:
        logger.exception(f"❌ Bot crashed: {e}")
        raise


if __name__ == "__main__":
    asyncio.run(main())
