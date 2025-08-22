"""Discord event listeners for bot functionality."""

import logging
from discord.ext import commands
import discord

logger = logging.getLogger(__name__)


class EventListeners(commands.Cog):
    """Discord event listeners."""

    def __init__(self, bot):
        self.bot = bot

    @commands.Cog.listener()
    async def on_ready(self):
        """Bot ready event - start background services."""
        logger.info(f"✅ {self.bot.user.name} is ready!")
        logger.info(f"🏰 Connected to {len(self.bot.guilds)} guilds")
        logger.info(
            f"👥 Serving {sum(guild.member_count for guild in self.bot.guilds)} users"
        )

        # Start background tasks
        if hasattr(self.bot, 'background_tasks') and self.bot.background_tasks:
            #self.bot.background_tasks.start_all_tasks()
            logger.info("🔄 Background tasks started")

        # Start Flask web server if configured
        if hasattr(self.bot,
                   'flask_thread') and not self.bot.flask_thread.is_alive():
            logger.info("🌐 Flask server is running on http://0.0.0.0:8000")

    @commands.Cog.listener()
    async def on_member_update(self, before, after):
        """Enforce nickname locks when members try to change names."""
        if before.nick != after.nick:
            # Check if nickname is locked
            is_locked = await self.bot.db.is_nickname_locked(after.id)
            if is_locked:
                try:
                    # Revert to original nickname
                    await after.edit(nick=before.nick,
                                     reason="Nickname lock enforced")
                    logger.info(
                        f"🔒 Reverted locked nickname for {after.display_name}")

                    # Optionally notify user
                    try:
                        embed = discord.Embed(
                            title="🔒 **NICKNAME LOCK ACTIVE**",
                            description="``````",
                            color=0x4169E1)
                        await after.send(embed=embed)
                    except discord.Forbidden:
                        pass  # User has DMs disabled

                except discord.Forbidden:
                    logger.warning(
                        f"⚠️ Failed to revert locked nickname for {after.id} - insufficient permissions"
                    )

    @commands.Cog.listener()
    async def on_guild_join(self, guild):
        """Bot joins a new guild."""
        logger.info(
            f"📈 Joined new guild: {guild.name} (ID: {guild.id}) with {guild.member_count} members"
        )

        # Optional: Send welcome message to guild owner
        try:
            if guild.owner:
                embed = discord.Embed(title="🎉 **SPIRIT BOT ACTIVATED**",
                                      description="``````",
                                      color=0x00FF7F)
                embed.add_field(name="🚀 **Get Started**",
                                value="Use `!help` to see available commands",
                                inline=False)
                embed.add_field(
                    name="⚡ **Key Features**",
                    value=
                    "• Economy system with Spirit Stones & Points\n• Gambling and leaderboards\n• Shop with special items\n• Admin tools",
                    inline=False)
                await guild.owner.send(embed=embed)
        except discord.Forbidden:
            pass

    @commands.Cog.listener()
    async def on_guild_remove(self, guild):
        """Bot leaves a guild."""
        logger.info(f"📉 Left guild: {guild.name} (ID: {guild.id})")

    @commands.Cog.listener()
    async def on_command_completion(self, ctx):
        """Log successful command usage."""
        logger.info(
            f"✅ Command '{ctx.command}' used by {ctx.author} in {ctx.guild.name if ctx.guild else 'DM'}"
        )

        # Update metrics if service exists
        if hasattr(self.bot, 'metrics_service') and self.bot.metrics_service:
            await self.bot.metrics_service.record_command(str(ctx.command))

    @commands.Cog.listener()
    async def on_message(self, message):
        """Process messages for potential features."""
        # Ignore bot messages
        if message.author.bot:
            return

        # Optional: Auto-react to certain messages, track activity, etc.
        # This is where you'd add features like auto-moderation, activity tracking, etc.
        pass


async def setup(bot):
    await bot.add_cog(EventListeners(bot))
