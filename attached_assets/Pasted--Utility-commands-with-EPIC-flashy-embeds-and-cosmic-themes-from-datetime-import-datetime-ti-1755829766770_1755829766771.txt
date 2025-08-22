"""Utility commands with EPIC flashy embeds and cosmic themes."""

from datetime import datetime, timezone
from typing import Optional

import discord
from discord.ext import commands


class UtilityCog(commands.Cog):
    """Utility commands with EPIC cosmic flair."""

    def __init__(self, bot):
        self.bot = bot

    @commands.command(name='ping')
    async def ping(self, ctx: commands.Context) -> None:
        """🏓 Test the cosmic connection speed! 🏓"""
        start_time = datetime.now(timezone.utc)
        message = await ctx.send("🏓 **Sending cosmic ping through the void...**")
        end_time = datetime.now(timezone.utc)

        api_latency = (end_time - start_time).total_seconds() * 1000
        websocket_latency = self.bot.latency * 1000

        # Dynamic color based on performance
        if websocket_latency < 100:
            color = 0x00FF00
            status_emoji = "🟢"
            status_text = "LEGENDARY SPEED"
            cosmic_desc = "The cosmic forces flow at light speed!"
        elif websocket_latency < 200:
            color = 0xFFAA00
            status_emoji = "🟡"
            status_text = "STELLAR PERFORMANCE"
            cosmic_desc = "Energy flows steadily through space-time!"
        else:
            color = 0xFF0000
            status_emoji = "🔴"
            status_text = "VOID INTERFERENCE"
            cosmic_desc = "Dark cosmic forces slow our connection!"

        embed = discord.Embed(
            title="🏓⚡ **COSMIC CONNECTION ANALYSIS** ⚡🏓",
            description="``````",
            color=color
        )

        embed.add_field(
            name="📡 **WEBSOCKET PORTAL**", 
            value="``````".format(websocket_latency), 
            inline=True
        )

        embed.add_field(
            name="🔄 **API GATEWAY**", 
            value="``````".format(api_latency), 
            inline=True
        )

        embed.add_field(
            name="📊 **PERFORMANCE STATUS**", 
            value="``````".format(status_emoji, status_text, cosmic_desc), 
            inline=False
        )

        embed.add_field(
            name="🌟 **COSMIC NETWORK STATS**",
            value="``````",
            inline=False
        )

        embed.set_footer(text="🏓 Cosmic ping complete • Reality connection verified! 🏓")
        await message.edit(content=None, embed=embed)

    @commands.command(name='info')
    async def show_bot_info(self, ctx: commands.Context) -> None:
        """🤖 Behold the cosmic bot's legendary status! 🤖"""
        guild_count = len(self.bot.guilds)
        user_count = sum(getattr(guild, 'member_count', 0) or 0 for guild in self.bot.guilds)

        # Calculate uptime
        if hasattr(self.bot, 'start_time'):
            uptime_seconds = (datetime.now(timezone.utc) - self.bot.start_time).total_seconds()
            uptime_hours = uptime_seconds / 3600
        else:
            uptime_hours = 0

        # Determine bot status tier
        if guild_count >= 100:
            bot_tier = "🌌 COSMIC EMPEROR"
            tier_desc = "Rules over vast digital galaxies!"
        elif guild_count >= 50:
            bot_tier = "👑 STELLAR SOVEREIGN"
            tier_desc = "Commands multiple star systems!"
        elif guild_count >= 10:
            bot_tier = "⚡ VOID MASTER"
            tier_desc = "Dominates the digital void!"
        elif guild_count >= 2:
            bot_tier = "🌟 RISING LEGEND"
            tier_desc = "Ascends through cosmic realms!"
        else:
            bot_tier = "✨ COSMIC SPARK"
            tier_desc = "Beginning the legendary journey!"

        embed = discord.Embed(
            title="🤖✨ **SPIRIT BOT COSMIC STATUS REPORT** ✨🤖",
            description="``````",
            color=0x4169E1
        )

        embed.add_field(
            name="📊 **COSMIC DOMINION**", 
            value="``````".format(guild_count, user_count, uptime_hours), 
            inline=True
        )

        embed.add_field(
            name="⚡ **PERFORMANCE MATRIX**", 
            value="``````".format(self.bot.latency * 1000), 
            inline=True
        )

        embed.add_field(
            name="🔧 **COSMIC ARCHITECTURE**", 
            value="``````", 
            inline=True
        )

        embed.add_field(
            name="👑 **LEGENDARY STATUS**",
            value="``````".format(bot_tier, tier_desc),
            inline=False
        )

        embed.add_field(
            name="🔮 **CORE CAPABILITIES**",
            value="``````",
            inline=False
        )

        if self.bot.user:
            embed.set_thumbnail(url=self.bot.user.display_avatar.url)
            embed.set_footer(text="🤖 Bot ID: {} • Cosmic Entity Classification: LEGENDARY 🤖".format(self.bot.user.id))

        await ctx.send(embed=embed)

    @commands.command(name='uptime')
    async def uptime(self, ctx: commands.Context) -> None:
        """⏰ Witness the eternal cosmic runtime! ⏰"""
        if hasattr(self.bot, 'start_time'):
            uptime_seconds = (datetime.now(timezone.utc) - self.bot.start_time).total_seconds()
            uptime_hours = uptime_seconds / 3600
        else:
            uptime_hours = 0

        days = int(uptime_hours // 24)
        hours = int(uptime_hours % 24)
        minutes = int((uptime_hours * 60) % 60)

        # Epic uptime status
        if days >= 30:
            uptime_status = "🌌 ETERNAL GUARDIAN"
            status_desc = "Transcending time itself!"
        elif days >= 7:
            uptime_status = "👑 LEGENDARY ENDURANCE"
            status_desc = "Defying mortal limitations!"
        elif days >= 1:
            uptime_status = "⚡ STELLAR STABILITY"
            status_desc = "Standing strong through cosmic storms!"
        else:
            uptime_status = "🌟 RISING POWER"
            status_desc = "Building cosmic momentum!"

        embed = discord.Embed(
            title="⏰🌟 **COSMIC RUNTIME ANALYSIS** 🌟⏰",
            description="``````",
            color=0x32CD32
        )

        embed.add_field(
            name="📊 **TEMPORAL MEASUREMENT**",
            value="``````".format(days, hours, minutes),
            inline=True
        )

        embed.add_field(
            name="🔋 **SYSTEM VITALITY**",
            value="``````",
            inline=True
        )

        embed.add_field(
            name="🌟 **ENDURANCE CLASSIFICATION**",
            value="``````".format(uptime_status, status_desc),
            inline=False
        )

        embed.add_field(
            name="🔮 **COSMIC ACHIEVEMENTS**",
            value="``````",
            inline=False
        )

        embed.set_footer(text="🚀 Running since genesis • Eternal guardian of the digital realm! 🚀")
        await ctx.send(embed=embed)

    @commands.command(name='nextconvert')
    @commands.cooldown(1, 10, commands.BucketType.guild)
    async def next_conversion(self, ctx: commands.Context) -> None:
        """🗓️ Predict the next cosmic conversion ritual! 🗓️"""
        now = datetime.now(timezone.utc)

        # Calculate next conversion
        if now.month == 12:
            next_month = now.replace(year=now.year + 1, month=1, day=1, hour=0, minute=0, second=0, microsecond=0)
        else:
            next_month = now.replace(month=now.month + 1, day=1, hour=0, minute=0, second=0, microsecond=0)

        time_diff = next_month - now
        days = time_diff.days
        hours = time_diff.seconds // 3600
        minutes = (time_diff.seconds % 3600) // 60

        embed = discord.Embed(
            title="🗓️✨ **COSMIC CONVERSION PROPHECY** ✨🗓️",
            description="``````",
            color=0x4169E1
        )

        embed.add_field(
            name="📅 **PROPHESIED CONVERSION DATE**",
            value="``````".format(next_month.strftime('%B 1, %Y')),
            inline=False
        )

        embed.add_field(
            name="⏳ **COUNTDOWN TO TRANSCENDENCE**",
            value="``````".format(days, hours, minutes),
            inline=True
        )

        embed.add_field(
            name="⚗️ **CONVERSION RITUAL DETAILS**",
            value="``````",
            inline=False
        )

        embed.add_field(
            name="🔮 **COSMIC CONVERSION WISDOM**",
            value="``````",
            inline=False
        )

        embed.set_footer(text="💫 The cosmic conversion cycle is eternal • The universe provides! 💫")
        await ctx.send(embed=embed)

    @commands.command(name='backupstatus')
    @commands.cooldown(1, 30, commands.BucketType.guild)
    async def backup_status(self, ctx: commands.Context) -> None:
        """📊 Monitor the cosmic data preservation system! 📊"""
        embed = discord.Embed(
            title="📊🛡️ **COSMIC DATA PRESERVATION STATUS** 🛡️📊",
            description="``````",
            color=0x4169E1
        )

        # Check if backup service exists
        if hasattr(self.bot, 'backup_service') and self.bot.backup_service:
            cloud_status = "``````"
        else:
            cloud_status = "``````"

        embed.add_field(
            name="☁️ **COSMIC CLOUD STORAGE**",
            value=cloud_status,
            inline=True
        )

        embed.add_field(
            name="💾 **DIMENSIONAL LOCAL STORAGE**",
            value="``````",
            inline=True
        )

        embed.add_field(
            name="⏰ **PRESERVATION SCHEDULE**",
            value="``````",
            inline=False
        )

        # Background tasks status
        if hasattr(self.bot, 'background_tasks') and self.bot.background_tasks:
            task_status = "🟢 COSMIC ACTIVE"
            task_desc = "Reality-bending tasks operational"
        else:
            task_status = "🔴 VOID DORMANT"
            task_desc = "Cosmic processes require activation"

        embed.add_field(
            name="🔄 **COSMIC BACKGROUND PROCESSES**",
            value="``````".format(task_status, task_desc),
            inline=False
        )

        embed.add_field(
            name="🛡️ **DATA PROTECTION MATRIX**",
            value="``````",
            inline=False
        )

        embed.set_footer(text="💫 Your cosmic data transcends destruction • Eternal preservation guaranteed! 💫")
        await ctx.send(embed=embed)

    @commands.command(name='help')
    async def help_command(self, ctx: commands.Context, *, command: Optional[str] = None) -> None:
        """📖 Access the legendary cosmic knowledge archive! 📖"""
        if command:
            # Show help for specific command
            cmd = self.bot.get_command(command)
            if cmd:
                embed = discord.Embed(
                    title="🔍✨ **COSMIC COMMAND ANALYSIS** ✨🔍",
                    description="``````".format(cmd.name),
                    color=0x4169E1
                )

                embed.add_field(
                    name="📋 **COMMAND ESSENCE**",
                    value="``````".format(cmd.help or 'Ancient cosmic knowledge'),
                    inline=False
                )

                if cmd.aliases:
                    embed.add_field(
                        name="🔄 **MYSTICAL ALIASES**",
                        value="``````".format(', '.join(cmd.aliases)),
                        inline=True
                    )

                if hasattr(cmd, 'signature') and cmd.signature:
                    embed.add_field(
                        name="📝 **COSMIC USAGE RITUAL**",
                        value="``````".format(cmd.name, cmd.signature),
                        inline=True
                    )

                embed.set_footer(text="🔮 Master this command to bend reality to your will! 🔮")
            else:
                embed = discord.Embed(
                    title="❌🌑 **COMMAND LOST IN THE VOID** 🌑❌",
                    description="``````".format(command),
                    color=0xFF0000
                )

                embed.add_field(
                    name="🔮 **VOID GUIDANCE**",
                    value="``````",
                    inline=False
                )

                embed.set_footer(text="💀 The void whispers of non-existence • Seek valid cosmic powers! 💀")
        else:
            # Show general help
            embed = discord.Embed(
                title="📖🌟 **LEGENDARY SPIRIT BOT COSMIC GRIMOIRE** 🌟📖",
                description="``````",
                color=0x4169E1
            )

            embed.add_field(
                name="💰 **WEALTH & PROSPERITY MAGIC**",
                value="``````",
                inline=True
            )

            embed.add_field(
                name="🎮 **FATE & FORTUNE RITUALS**",
                value="``````",
                inline=True
            )

            embed.add_field(
                name="🛒 **COSMIC MARKETPLACE**",
                value="``````",
                inline=True
            )

            embed.add_field(
                name="🔧 **DIVINE ADMINISTRATION**",
                value="``````",
                inline=True
            )

            embed.add_field(
                name="🛠️ **COSMIC UTILITIES**",
                value="``````",
                inline=True
            )

            embed.add_field(
                name="❓ **SEEK DEEPER KNOWLEDGE?**",
                value="``````",
                inline=False
            )

            embed.add_field(
                name="🔮 **COSMIC WISDOM ARCHIVE**",
                value="``````",
                inline=False
            )

            embed.set_footer(text="📖 The cosmic grimoire reveals all • Master these powers to reshape reality! 📖")

        await ctx.send(embed=embed)


async def setup(bot):
    """Setup function for the cog."""
    await bot.add_cog(UtilityCog(bot))
