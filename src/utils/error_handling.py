"""Enhanced error handling and decorators."""

import asyncio
import functools
import logging
from datetime import datetime, timezone
from typing import Callable

import discord
from discord.ext import commands

logger = logging.getLogger(__name__)

def safe_command(func: Callable) -> Callable:
    """Decorator to add comprehensive error handling to commands."""
    @functools.wraps(func)
    async def wrapper(*args, **kwargs):
        # FIXED: ctx is always the first argument after self in command methods
        ctx = args[1] if len(args) > 1 and hasattr(args, 'bot') else args

        try:
            await func(*args, **kwargs)
        except discord.Forbidden:
            embed = discord.Embed(
                title="🚫 **PERMISSION DENIED**",
                description="``````",
                color=0xFF0000
            )
            try:
                await ctx.send(embed=embed, delete_after=10)
            except Exception:
                await ctx.send("❌ Permission denied.", delete_after=10)

        except discord.HTTPException as e:
            logger.error(f"Discord HTTP error in {func.__name__}: {e}")
            try:
                await ctx.send("❌ Discord API error. Please try again.", delete_after=10)
            except Exception:
                pass

        except asyncio.TimeoutError:
            logger.warning(f"Timeout in {func.__name__}")
            try:
                await ctx.send("⏰ Operation timed out. Please try again.", delete_after=10)
            except Exception:
                pass

        except Exception as e:
            logger.exception(f"Unexpected error in {func.__name__}: {e}")

            # Create error embed
            embed = discord.Embed(
                title="💥 **SYSTEM ERROR**",
                description="``````",
                color=0xFF1744
            )
            embed.add_field(name="🔧 **What to do**", 
                           value="• Try the command again\n• Contact an administrator if it persists", 
                           inline=False)
            embed.set_footer(text=f"Error ID: {int(datetime.now(timezone.utc).timestamp())}")

            try:
                await ctx.send(embed=embed, delete_after=15)
            except Exception:
                await ctx.send("❌ An unexpected error occurred.", delete_after=10)

    return wrapper


def database_error_handler(func: Callable) -> Callable:
    """Decorator specifically for database operations."""
    @functools.wraps(func)
    async def wrapper(*args, **kwargs):
        max_retries = 3
        retry_count = 0

        while retry_count < max_retries:
            try:
                return await func(*args, **kwargs)
            except Exception as e:
                retry_count += 1
                logger.warning(f"Database operation failed (attempt {retry_count}/{max_retries}): {e}")

                if retry_count < max_retries:
                    await asyncio.sleep(0.5 * retry_count)  # Exponential backoff
                    continue
                else:
                    logger.error(f"Database operation failed after {max_retries} attempts: {e}")
                    raise

    return wrapper


class GlobalErrorHandler(commands.Cog):
    """Global error handler for all commands."""

    def __init__(self, bot):
        self.bot = bot

    @commands.Cog.listener()
    async def on_command_error(self, ctx, error):
        """Global command error handler."""
        # Ignore if command has its own error handler
        if hasattr(ctx.command, 'on_error'):
            return

        # Ignore if cog has its own error handler
        if ctx.cog and ctx.cog._get_overridden_method(ctx.cog.cog_command_error) is not None:
            return

        # Get the original exception if wrapped
        error = getattr(error, 'original', error)

        if isinstance(error, commands.CommandNotFound):
            # Suggest similar commands
            available_commands = [cmd.name for cmd in self.bot.commands if not cmd.hidden]
            # Extract command name from error message
            command_name = str(error).split('"')[1] if '"' in str(error) else "unknown"
            similar = [cmd for cmd in available_commands if command_name.lower() in cmd.lower()]

            if similar:
                embed = discord.Embed(
                    title="❓ **UNKNOWN COMMAND**",
                    description=f"``````",
                    color=0xFFAA00
                )
                await ctx.send(embed=embed, delete_after=10)
            return

        elif isinstance(error, commands.MissingPermissions):
            # FIXED: Use the variable
            missing_perms = ', '.join(error.missing_permissions)
            embed = discord.Embed(
                title="🚫 **INSUFFICIENT PERMISSIONS**",
                description=f"``````",
                color=0xFF0000
            )
            await ctx.send(embed=embed, delete_after=10)

        elif isinstance(error, commands.BotMissingPermissions):
            # FIXED: Use the variable
            missing_perms = ', '.join(error.missing_permissions)
            embed = discord.Embed(
                title="🤖 **BOT MISSING PERMISSIONS**",
                description=f"``````",
                color=0xFF6B00
            )
            await ctx.send(embed=embed, delete_after=15)

        elif isinstance(error, commands.CommandOnCooldown):
            # FIXED: Use the variable
            time_left = round(error.retry_after, 1)
            embed = discord.Embed(
                title="⏰ **COMMAND COOLDOWN**",
                description=f"``````",
                color=0xFF6B47
            )
            await ctx.send(embed=embed, delete_after=10)
            return

        elif isinstance(error, commands.MissingRequiredArgument):
            embed = discord.Embed(
                title="❌ **MISSING ARGUMENT**",
                description=f"``````",
                color=0xFF4500
            )
            await ctx.send(embed=embed, delete_after=10)

        elif isinstance(error, commands.BadArgument):
            embed = discord.Embed(
                title="⚠️ **INVALID ARGUMENT**",
                description=f"``````",
                color=0xFFAA00
            )
            await ctx.send(embed=embed, delete_after=10)

        else:
            # Unexpected error
            logger.exception(f"Unhandled command error in {ctx.command}: {error}")

            embed = discord.Embed(
                title="💥 **UNEXPECTED ERROR**",
                description="``````",
                color=0xFF0000
            )
            embed.add_field(name="🆘 **Support**", 
                           value="Contact an administrator if this persists", 
                           inline=False)

            try:
                await ctx.send(embed=embed, delete_after=15)
            except Exception:
                await ctx.send("❌ An unexpected error occurred.", delete_after=10)


async def setup(bot):
    await bot.add_cog(GlobalErrorHandler(bot))
