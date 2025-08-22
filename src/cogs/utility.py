"""Utility commands cog."""

from datetime import datetime, timezone
from typing import Optional

import discord
from discord.ext import commands


class UtilityCog(commands.Cog):
    """Utility commands for the bot."""

    def __init__(self, bot):
        self.bot = bot

    @commands.command(name='ping')
    async def ping(self, ctx: commands.Context) -> None:
        """Check bot latency."""
        start_time = datetime.now(timezone.utc)
        message = await ctx.send("🏓 Pinging...")
        end_time = datetime.now(timezone.utc)

        api_latency = (end_time - start_time).total_seconds() * 1000
        websocket_latency = self.bot.latency * 1000

        embed = discord.Embed(
            title="🏓 **PONG!**",
            color=0x00ff00 if websocket_latency < 100 else 0xffaa00 if websocket_latency < 200 else 0xff0000
        )

        embed.add_field(name="📡 **WebSocket**", value=f"{websocket_latency:.1f}ms", inline=True)
        embed.add_field(name="🔄 **API**", value=f"{api_latency:.1f}ms", inline=True)

        status = "🟢 Excellent" if websocket_latency < 100 else "🟡 Good" if websocket_latency < 200 else "🔴 Poor"
        embed.add_field(name="📊 **Status**", value=status, inline=False)

        await message.edit(content=None, embed=embed)

    @commands.command(name='info')
    async def show_bot_info(self, ctx: commands.Context) -> None:
        """Display bot information."""
        # FIXED: Use all calculated variables in embed
        guild_count = len(self.bot.guilds)
        user_count = sum(getattr(guild, 'member_count', 0) or 0 for guild in self.bot.guilds)

        # Calculate uptime
        if hasattr(self.bot, 'start_time'):
            uptime_seconds = (datetime.now(timezone.utc) - self.bot.start_time).total_seconds()
            uptime_hours = uptime_seconds / 3600
        else:
            uptime_hours = 0

        embed = discord.Embed(
            title="🤖 **BOT INFORMATION**",
            description="``````",
            color=0x4169e1
        )

        embed.add_field(
            name="📊 **Statistics**", 
            value=f"``````", 
            inline=True
        )

        embed.add_field(
            name="⚡ **Performance**", 
            value=f"``````", 
            inline=True
        )

        embed.add_field(
            name="🔧 **System**", 
            value="``````", 
            inline=True
        )

        if self.bot.user:
            embed.set_footer(text=f"Bot ID: {self.bot.user.id}", icon_url=self.bot.user.display_avatar.url)

        await ctx.send(embed=embed)

    @commands.command(name='uptime')
    async def uptime(self, ctx: commands.Context) -> None:
        """Show bot uptime."""
        if hasattr(self.bot, 'start_time'):
            uptime_seconds = (datetime.now(timezone.utc) - self.bot.start_time).total_seconds()
            uptime_hours = uptime_seconds / 3600
        else:
            uptime_hours = 0

        # FIXED: Use all calculated variables
        days = int(uptime_hours // 24)
        hours = int(uptime_hours % 24)
        minutes = int((uptime_hours * 60) % 60)

        embed = discord.Embed(
            title="⏰ **BOT UPTIME**",
            description="``````",
            color=0x32cd32
        )

        embed.add_field(
            name="📊 **Runtime**",
            value=f"``````",
            inline=True
        )

        embed.add_field(
            name="🔋 **Status**",
            value="``````",
            inline=True
        )

        embed.set_footer(text="🚀 Running smoothly since last restart")
        await ctx.send(embed=embed)

    @commands.command(name='nextconvert')
    @commands.cooldown(1, 10, commands.BucketType.guild)
    async def next_conversion(self, ctx: commands.Context) -> None:
        """Show when the next monthly conversion will happen."""
        now = datetime.now(timezone.utc)

        # Calculate next conversion (1st of next month, 00:00 UTC)
        if now.month == 12:
            next_month = now.replace(year=now.year + 1, month=1, day=1, hour=0, minute=0, second=0, microsecond=0)
        else:
            next_month = now.replace(month=now.month + 1, day=1, hour=0, minute=0, second=0, microsecond=0)

        time_diff = next_month - now
        # FIXED: Use all calculated variables
        days = time_diff.days
        hours = time_diff.seconds // 3600
        minutes = (time_diff.seconds % 3600) // 60

        embed = discord.Embed(
            title="🗓️ **MONTHLY CONVERSION SCHEDULE**",
            description="``````",
            color=0x4169E1
        )

        embed.add_field(
            name="📅 **Next Conversion**",
            value=f"``````",
            inline=False
        )

        embed.add_field(
            name="⏳ **Time Remaining**",
            value=f"``````",
            inline=True
        )

        embed.add_field(
            name="⚗️ **What Happens?**",
            value="``````",
            inline=False
        )

        embed.set_footer(text="💫 Automatic monthly conversion system")
        await ctx.send(embed=embed)

    @commands.command(name='backupstatus')
    @commands.cooldown(1, 30, commands.BucketType.guild)
    async def backup_status(self, ctx: commands.Context) -> None:
        """Show backup system status."""
        embed = discord.Embed(
            title="📊 **BACKUP SYSTEM STATUS**",
            description="``````",
            color=0x4169E1
        )

        # Check if backup service exists
        if hasattr(self.bot, 'backup_service') and self.bot.backup_service:
            cloud_status = "``````"
        else:
            cloud_status = "``````"

        embed.add_field(
            name="☁️ **Cloud Storage**",
            value=cloud_status,
            inline=True
        )

        # Local backup info
        embed.add_field(
            name="💾 **Local Storage**",
            value="``````",
            inline=True
        )

        # Auto backup schedule
        embed.add_field(
            name="⏰ **Schedule**",
            value="``````",
            inline=False
        )

        # FIXED: Use task_status variable
        if hasattr(self.bot, 'background_tasks') and self.bot.background_tasks:
            task_status = "🟢 Running"
        else:
            task_status = "🔴 Stopped"

        embed.add_field(
            name="🔄 **Background Tasks**",
            value=f"``````",
            inline=False
        )

        embed.set_footer(text="💫 Regular backups ensure data preservation")
        await ctx.send(embed=embed)

    @commands.command(name='help')
    async def help_command(self, ctx: commands.Context, *, command: Optional[str] = None) -> None:
        """Custom help command."""
        if command:
            # Show help for specific command
            cmd = self.bot.get_command(command)
            if cmd:
                embed = discord.Embed(
                    title=f"🔍 **Command: !{cmd.name}**",
                    description=f"``````",
                    color=0x4169E1
                )

                if cmd.aliases:
                    embed.add_field(
                        name="🔄 **Aliases**",
                        value=f"``````",
                        inline=True
                    )

                if hasattr(cmd, 'signature') and cmd.signature:
                    embed.add_field(
                        name="📝 **Usage**",
                        value=f"``````",
                        inline=True
                    )
            else:
                embed = discord.Embed(
                    title="❌ **Command Not Found**",
                    description=f"``````",
                    color=0xFF0000
                )
        else:
            # Show general help
            embed = discord.Embed(
                title="📖 **SPIRIT BOT HELP**",
                description="``````",
                color=0x4169E1
            )

            # Economy commands
            embed.add_field(
                name="💰 **Economy**",
                value="``````",
                inline=True
            )

            # Gaming commands
            embed.add_field(
                name="🎮 **Gaming**",
                value="``````",
                inline=True
            )

            # Shop commands
            embed.add_field(
                name="🛒 **Shop**",
                value="``````",
                inline=True
            )

            # Admin commands
            embed.add_field(
                name="🔧 **Admin**",
                value="``````",
                inline=True
            )

            # Utility commands
            embed.add_field(
                name="🛠️ **Utility**",
                value="``````",
                inline=True
            )

            embed.add_field(
                name="❓ **Need Help?**",
                value="``````",
                inline=False
            )

        await ctx.send(embed=embed)


async def setup(bot):
    """Setup function for the cog."""
    await bot.add_cog(UtilityCog(bot))
