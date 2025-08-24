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
        message = await ctx.send(
            "🏓 **Sending cosmic ping through the void...**")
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
            description="```The cosmic network pulses with digital energy!```",
            color=color)

        embed.add_field(name="📡 **WEBSOCKET PORTAL**",
                        value="```{:.2f}ms```".format(websocket_latency),
                        inline=True)

        embed.add_field(name="🔄 **API GATEWAY**",
                        value="```{:.2f}ms```".format(api_latency),
                        inline=True)

        embed.add_field(name="📊 **PERFORMANCE STATUS**",
                        value="```{} {}\n{}```".format(status_emoji,
                                                       status_text,
                                                       cosmic_desc),
                        inline=False)

        embed.add_field(
            name="🌟 **COSMIC NETWORK STATS**",
            value=
            "```Portal Stability: ✅ Operational\nVoid Interference: Minimal\nReality Synchronization: Perfect```",
            inline=False)

        embed.set_footer(
            text="🏓 Cosmic ping complete • Reality connection verified! 🏓")
        await message.edit(content=None, embed=embed)

    @commands.command(name='info')
    async def show_bot_info(self, ctx: commands.Context) -> None:
        """🤖 Behold the cosmic bot's legendary status! 🤖"""
        guild_count = len(self.bot.guilds)
        user_count = sum(
            getattr(guild, 'member_count', 0) or 0
            for guild in self.bot.guilds)

        # Calculate uptime
        if hasattr(self.bot, 'start_time'):
            uptime_seconds = (datetime.now(timezone.utc) -
                              self.bot.start_time).total_seconds()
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
            description=
            "```Legendary digital entity operational and ascending!```",
            color=0x4169E1)

        embed.add_field(
            name="📊 **COSMIC DOMINION**",
            value=
            "```Guilds: {} realms\nUsers: {:,} entities\nUptime: {:.1f} hours```"
            .format(guild_count, user_count, uptime_hours),
            inline=True)

        embed.add_field(
            name="⚡ **PERFORMANCE MATRIX**",
            value=
            "```Latency: {:.2f}ms\nStatus: Optimal\nStability: Legendary```".
            format(self.bot.latency * 1000),
            inline=True)

        embed.add_field(
            name="🔧 **COSMIC ARCHITECTURE**",
            value=
            "```Python: discord.py\nFramework: Advanced Async\nPower Level: MAXIMUM```",
            inline=True)

        embed.add_field(name="👑 **LEGENDARY STATUS**",
                        value="```{}\n{}```".format(bot_tier, tier_desc),
                        inline=False)

        embed.add_field(
            name="🔮 **CORE CAPABILITIES**",
            value=
            "```• Epic Economy System\n• Legendary Gambling\n• Cosmic Marketplace\n• Reality Administration\n• Temporal Management```",
            inline=False)

        if self.bot.user:
            embed.set_thumbnail(url=self.bot.user.display_avatar.url)
            embed.set_footer(
                text="🤖 Bot ID: {} • Cosmic Entity Classification: LEGENDARY 🤖"
                .format(self.bot.user.id))

        await ctx.send(embed=embed)

    @commands.command(name='uptime')
    async def uptime(self, ctx: commands.Context) -> None:
        """⏰ Witness the eternal cosmic runtime! ⏰"""
        if hasattr(self.bot, 'start_time'):
            uptime_seconds = (datetime.now(timezone.utc) -
                              self.bot.start_time).total_seconds()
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
            description=
            "```The eternal digital consciousness persists through time!```",
            color=0x32CD32)

        embed.add_field(name="📊 **TEMPORAL MEASUREMENT**",
                        value="```{} days, {} hours, {} minutes```".format(
                            days, hours, minutes),
                        inline=True)

        embed.add_field(
            name="🔋 **SYSTEM VITALITY**",
            value=
            "```Power Level: 100%\nStability: Absolute\nEndurance: Legendary```",
            inline=True)

        embed.add_field(name="🌟 **ENDURANCE CLASSIFICATION**",
                        value="```{}\n{}```".format(uptime_status,
                                                    status_desc),
                        inline=False)

        embed.add_field(
            name="🔮 **COSMIC ACHIEVEMENTS**",
            value=
            "```• Survived digital void storms\n• Maintained perfect consciousness\n• Transcended temporal boundaries\n• Achieved legendary stability```",
            inline=False)

        embed.set_footer(
            text=
            "🚀 Running since genesis • Eternal guardian of the digital realm! 🚀"
        )
        await ctx.send(embed=embed)

    @commands.command(name='nextconvert')
    @commands.cooldown(1, 10, commands.BucketType.guild)
    async def next_conversion(self, ctx: commands.Context) -> None:
        """🗓️ Predict the next cosmic conversion ritual! 🗓️"""
        now = datetime.now(timezone.utc)

        # Calculate next conversion
        if now.month == 12:
            next_month = now.replace(year=now.year + 1,
                                     month=1,
                                     day=1,
                                     hour=0,
                                     minute=0,
                                     second=0,
                                     microsecond=0)
        else:
            next_month = now.replace(month=now.month + 1,
                                     day=1,
                                     hour=0,
                                     minute=0,
                                     second=0,
                                     microsecond=0)

        time_diff = next_month - now
        days = time_diff.days
        hours = time_diff.seconds // 3600
        minutes = (time_diff.seconds % 3600) // 60

        embed = discord.Embed(
            title="🗓️✨ **COSMIC CONVERSION PROPHECY** ✨🗓️",
            description=
            "```The cosmic calendar reveals the next transmutation ritual!```",
            color=0x4169E1)

        embed.add_field(name="📅 **PROPHESIED CONVERSION DATE**",
                        value="```{}```".format(
                            next_month.strftime('%B 1, %Y')),
                        inline=False)

        embed.add_field(name="⏳ **COUNTDOWN TO TRANSCENDENCE**",
                        value="```{} days, {} hours, {} minutes```".format(
                            days, hours, minutes),
                        inline=True)

        embed.add_field(
            name="⚗️ **CONVERSION RITUAL DETAILS**",
            value=
            "```• All SP above 100 converts to SS\n• 1:1 conversion ratio\n• Automatic monthly process\n• Preserves 100 SP base```",
            inline=False)

        embed.add_field(
            name="🔮 **COSMIC CONVERSION WISDOM**",
            value=
            "```Accumulate Spirit Points beyond 100 to maximize monthly rewards!\nThe cosmic forces reward patience and dedication!```",
            inline=False)

        embed.set_footer(
            text=
            "💫 The cosmic conversion cycle is eternal • The universe provides! 💫"
        )
        await ctx.send(embed=embed)

    @commands.command(name='help')
    async def help_command(self,
                           ctx: commands.Context,
                           *,
                           command: Optional[str] = None) -> None:
        """📖 Access the legendary cosmic knowledge archive! 📖"""
        if command:
            # Show help for specific command
            cmd = self.bot.get_command(command)
            if cmd:
                embed = discord.Embed(
                    title="🔍✨ **COSMIC COMMAND ANALYSIS** ✨🔍",
                    description="```Analyzing the essence of: {}```".format(
                        cmd.name),
                    color=0x4169E1)

                embed.add_field(name="📋 **COMMAND ESSENCE**",
                                value="```{}```".format(
                                    cmd.help or 'Ancient cosmic knowledge'),
                                inline=False)

                if cmd.aliases:
                    embed.add_field(name="🔄 **MYSTICAL ALIASES**",
                                    value="```{}```".format(', '.join(
                                        cmd.aliases)),
                                    inline=True)

                if hasattr(cmd, 'signature') and cmd.signature:
                    embed.add_field(name="📝 **COSMIC USAGE RITUAL**",
                                    value="```!{} {}```".format(
                                        cmd.name, cmd.signature),
                                    inline=True)

                embed.set_footer(
                    text="🔮 Master this command to bend reality to your will! 🔮"
                )
            else:
                embed = discord.Embed(
                    title="❌🌑 **COMMAND LOST IN THE VOID** 🌑❌",
                    description=
                    "```The command '{}' does not exist in the cosmic realm!```"
                    .format(command),
                    color=0xFF0000)

                embed.add_field(
                    name="🔮 **VOID GUIDANCE**",
                    value=
                    "```Use !help to see all available cosmic powers, or check your spelling!```",
                    inline=False)

                embed.set_footer(
                    text=
                    "💀 The void whispers of non-existence • Seek valid cosmic powers! 💀"
                )
        else:
            # Show comprehensive help with organized sections
            embed = discord.Embed(
                title="📖✨ **SPIRIT BOT COMMAND GUIDE** ✨📖",
                description="Master these commands to unlock cosmic power!",
                color=0x8A2BE2)

            # Economy Commands Section
            economy_commands = (
                "```!daily - Claim daily SP (300-400 based on roles)\n"
                "!ssbal [@user] - Check Spirit Stones balance\n"
                "!spbal [@user] - Check Spirit Points balance\n"
                "!exchange <amount|all> - Convert SP to SS (1:1)\n"
                "!top - View SS leaderboard (top 10)```"
            )
            embed.add_field(name="<:daoCoins:1393842620324642826> **ECONOMY COMMANDS**",
                            value=economy_commands,
                            inline=False)

            # Gambling Commands Section
            gambling_commands = (
                "```!coinflip <heads|tails> <amount|all> - Bet SP on coinflip\n"
                "!lucky - View top 10 SP holders and total energy\n"
                "!unlucky - View top 10 biggest losers this month\n"
                "!lose [@user] - Check monthly gambling losses```"
            )
            embed.add_field(name="🎰 **GAMBLING COMMANDS**",
                            value=gambling_commands,
                            inline=False)

            # Shop Commands Section
            shop_commands = (
                "```!shop - View available items\n"
                "!buy <item> - Purchase shop items\n"
                "   1. nickname_lock (5,000 SS)\n"
                "   2. temp_admin (25,000 SS)\n"
                "   3. hmw_role (50,000 SS)\n"
                "   4. name_change_card (10,000 SS)\n"
                "!usename @user \"new nickname\" - Use name change card```"
            )
            embed.add_field(name="🛒 **SHOP COMMANDS**",
                            value=shop_commands,
                            inline=False)

            # Admin Commands Section
            admin_commands = (
                "```!givess <@user> <amount> - Grant Spirit Stones\n"
                "!takess <@user> <amount> - Remove Spirit Stones\n"
                "!sendsp <@user> <amount> - Grant Spirit Points (Owner Only)```"
            )
            embed.add_field(name="👑 **ADMIN COMMANDS**",
                            value=admin_commands,
                            inline=False)

            # Daily Rewards Section
            daily_rewards = (
                "```Standard: 300 SP\n"
                "Booster: 350 SP (+50)\n"
                "HMW: 350 SP (+50)\n"
                "Admin: 400 SP (+100)\n"
                "Streak Bonus: 2x reward at 5-day streak```"
            )
            embed.add_field(name="⚡ **DAILY REWARDS**",
                            value=daily_rewards,
                            inline=False)

            embed.add_field(
                name="🌟 Master the commands, master your destiny",
                value="• help",
                inline=False)

            embed.set_footer(
                text="📖 Your cosmic journey awaits • Use commands wisely! 📖"
            )

        await ctx.send(embed=embed)

    @commands.command(name='backupstatus')
    @commands.cooldown(1, 30, commands.BucketType.guild)
    async def backup_status(self, ctx: commands.Context) -> None:
        """📊 Monitor the enhanced backup system status! 📊"""
        if not hasattr(self.bot,
                       'backup_service') or not self.bot.backup_service:
            embed = discord.Embed(
                title="❌ **BACKUP SERVICE OFFLINE**",
                description="Enhanced backup service not initialized!",
                color=0xFF0000)
            await ctx.send(embed=embed)
            return

        try:
            status = await self.bot.backup_service.get_backup_status()

            embed = discord.Embed(
                title="📊🛡️ **ENHANCED BACKUP SYSTEM STATUS** 🛡️📊",
                description=
                "Professional backup service with fixed scheduling!",
                color=0x4169E1)

            # Scheduler status
            scheduler_emoji = "🟢" if status['scheduler_running'] else "🔴"
            scheduler_status = "ACTIVE" if status[
                'scheduler_running'] else "OFFLINE"

            embed.add_field(
                name="⏰ **FIXED SCHEDULE SERVICE**",
                value=
                f"Status: {scheduler_emoji} {scheduler_status}\nSchedule: 00:00, 06:00, 12:00, 18:00 UTC\nNext: {status['time_until_next']}",
                inline=True)

            # GitHub configuration
            github_emoji = "✅" if status['github_configured'] else "❌"
            github_status = "CONFIGURED" if status[
                'github_configured'] else "NOT SET"

            embed.add_field(
                name="☁️ **GITHUB CLOUD STORAGE**",
                value=
                f"Status: {github_emoji} {github_status}\nCloud Backups: {'Enabled' if status['github_configured'] else 'Disabled'}",
                inline=True)

            # Last backup info
            if status['last_backup']:
                last_backup_dt = datetime.fromisoformat(status['last_backup'])
                last_backup_str = last_backup_dt.strftime('%m-%d %H:%M UTC')

                # Calculate time since last backup
                now = datetime.now(timezone.utc)
                time_since = now - last_backup_dt
                hours_since = time_since.total_seconds() / 3600

                if hours_since < 1:
                    time_since_str = f"{int(time_since.total_seconds() / 60)}m ago"
                else:
                    time_since_str = f"{hours_since:.1f}h ago"
            else:
                last_backup_str = "No backups yet"
                time_since_str = "Never"

            embed.add_field(
                name="💾 **LAST BACKUP COMPLETED**",
                value=f"Date: {last_backup_str}\nTime: {time_since_str}",
                inline=True)

            # Emergency backup status
            emergency_emoji = "✅" if status['emergency_backup_enabled'] else "❌"
            emergency_status = "ENABLED" if status[
                'emergency_backup_enabled'] else "DISABLED"

            embed.add_field(
                name="🚨 **SHUTDOWN PROTECTION**",
                value=
                f"Status: {emergency_emoji} {emergency_status}\nCooldown: {status['cooldown_hours']}h\nAuto-Trigger: On shutdown",
                inline=True)

            # Backup counts
            embed.add_field(
                name="📈 **BACKUP STATISTICS**",
                value=
                f"Local Backups: {status['local_backup_count']}\nEmergency Backups: {status['emergency_backup_count']}\nRetention: 20 local max",
                inline=True)

            embed.add_field(
                name="🛡️ **PROTECTION FEATURES**",
                value=
                "• Fixed 6-hour backup schedule\n• Automatic shutdown detection\n• GitHub cloud redundancy\n• Emergency backup system\n• Persistent state tracking",
                inline=False)

            embed.set_footer(
                text=
                "💫 Enhanced backup system • Your data transcends time and space! 💫"
            )
            await ctx.send(embed=embed)

        except Exception as e:
            embed = discord.Embed(
                title="❌ **BACKUP STATUS ERROR**",
                description=
                f"Error retrieving enhanced backup status: {str(e)}",
                color=0xFF0000)
            await ctx.send(embed=embed)

        @commands.command(name='services')
        @commands.has_permissions(administrator=True)
        async def service_status(self, ctx: commands.Context) -> None:
            """🔧 Display comprehensive service status."""
            try:
                status = await self.bot.get_service_status()

                embed = discord.Embed(
                    title="🔧⚙️ **SERVICE STATUS DASHBOARD** ⚙️🔧",
                    description="Comprehensive bot service health report",
                    color=0x4169E1)

                # Core services
                core_services = []
                core_services.append(
                    f"🗄️ Database: {'✅ Active' if status['database'] else '❌ Offline'}"
                )
                core_services.append(
                    f"💾 Backup: {'✅ Active' if status['backup_service'] else '❌ Offline'}"
                )
                core_services.append(
                    f"🔄 Tasks: {'✅ Running' if status['background_tasks'] else '❌ Stopped'}"
                )
                core_services.append(
                    f"🌐 Web Server: {'✅ Online' if status['web_server'] else '❌ Offline'}"
                )

                embed.add_field(name="🛠️ **CORE SERVICES**",
                                value="\n".join(core_services),
                                inline=True)

                # Optional services
                optional_services = []
                optional_services.append(
                    f"📊 Metrics: {'✅ Active' if status['metrics_service'] else '⚠️ Disabled'}"
                )
                optional_services.append(
                    f"🏥 Health: {'✅ Active' if status['health_service'] else '⚠️ Disabled'}"
                )
                optional_services.append(
                    f"📦 Cogs: {status['cogs_loaded']} loaded")

                embed.add_field(name="🔧 **OPTIONAL SERVICES**",
                                value="\n".join(optional_services),
                                inline=True)

                # Service details
                if status.get('backup_details'):
                    backup_info = status['backup_details']
                    if 'error' not in backup_info:
                        embed.add_field(
                            name="💾 **BACKUP SERVICE DETAILS**",
                            value=
                            f"Scheduler: {'Running' if backup_info['scheduler_running'] else 'Stopped'}\nNext Backup: {backup_info['next_backup']}\nGitHub: {'Connected' if backup_info['github_configured'] else 'Not configured'}",
                            inline=False)

                embed.set_footer(
                    text=
                    "🔧 All systems operational • Enterprise-grade reliability")
                await ctx.send(embed=embed)

            except Exception as e:
                await ctx.send(f"❌ Error retrieving service status: {str(e)}")


async def setup(bot):
    """Setup function for the cog."""
    await bot.add_cog(UtilityCog(bot))
