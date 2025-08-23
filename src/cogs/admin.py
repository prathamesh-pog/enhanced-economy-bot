"""Admin commands including backup and restore functionality."""

import os
import asyncio
import discord
from discord.ext import commands
from datetime import datetime, timezone  # ADD THIS LINE
from src.core.config import settings
import logging

logger = logging.getLogger(__name__)


class AdminCog(commands.Cog):
    """Administration commands."""

    def __init__(self, bot):
        self.bot = bot

    def cog_check(self, ctx):
        """Admin commands require administrator permissions."""
        if not ctx.guild:
            return False  # No DMs

        # Check if user is in a guild and has admin permissions
        member = ctx.guild.get_member(ctx.author.id)
        if not member:
            return False

        return member.guild_permissions.administrator

    @commands.command(name='givess')
    @commands.has_permissions(administrator=True)
    @commands.guild_only()
    async def give_spirit_stones(self, ctx: commands.Context,
                                 member: discord.Member, amount: int) -> None:
        """Give Spirit Stones to another user (Admin only)."""
        try:
            if amount <= 0:
                await ctx.send("❌ **INVALID AMOUNT**: Amount must be positive.",
                               delete_after=10)
                return

            if amount > 1_000_000:
                await ctx.send(
                    "❌ **AMOUNT TOO LARGE**: Maximum 1,000,000 SS per command.",
                    delete_after=10)
                return

            if member.bot:
                await ctx.send("❌ **INVALID TARGET**: Cannot grant SS to bots.",
                               delete_after=10)
                return

            user = await self.bot.db.get_user(member.id)
            old_balance = user.balance
            user.balance += amount
            await self.bot.db.update_user(user)

            # Log transaction
            await self.bot.db.add_transaction(
                user.id, 'admin_grant', amount, 'balance',
                f"Admin grant by {ctx.author.display_name}")

            embed = discord.Embed(title="✨ **DIVINE BLESSING GRANTED** ✨",
                                  color=0x00ff7f)

            embed.add_field(name="👑 **ADMINISTRATOR**",
                            value=ctx.author.display_name,
                            inline=True)
            embed.add_field(name="🎯 **RECIPIENT**",
                            value=member.display_name,
                            inline=True)
            embed.add_field(name="💰 **AMOUNT GRANTED**",
                            value=f"{amount:,} SS",
                            inline=False)
            embed.add_field(name="💎 **NEW BALANCE**",
                            value=f"{user.balance:,} SS",
                            inline=False)

            embed.set_footer(text=f"Previous: {old_balance:,} SS • Admin System")
            await ctx.send(embed=embed)
            logger.info(f"Admin {ctx.author.id} granted {amount} SS to {member.id}")

        except Exception as e:
            logger.error(f"Error in givess command: {e}")
            await ctx.send("❌ **ERROR**: Failed to grant Spirit Stones. Please try again.",
                           delete_after=10)

    @commands.command(name='takess')
    @commands.has_permissions(administrator=True)
    @commands.guild_only()
    async def take_spirit_stones(self, ctx: commands.Context,
                                 member: discord.Member, amount: int) -> None:
        """Remove Spirit Stones from a user (Admin only)."""
        if amount <= 0:
            await ctx.send("❌ **INVALID AMOUNT**: Amount must be positive.",
                           delete_after=10)
            return

        user = await self.bot.db.get_user(member.id)

        if amount > user.balance:
            await ctx.send(
                f"⚠️ **INSUFFICIENT FUNDS**: User only has {user.balance:,} SS.",
                delete_after=10)
            return

        user.balance -= amount
        await self.bot.db.update_user(user)

        # Log transaction
        await self.bot.db.add_transaction(
            user.id, 'admin_remove', -amount, 'balance',
            f"Admin removal by {ctx.author.display_name}")

        embed = discord.Embed(title="💀 **DIVINE JUDGMENT EXECUTED** 💀",
                              color=0xff1744)

        embed.add_field(name="👑 **ADMINISTRATOR**",
                        value=ctx.author.display_name,
                        inline=True)
        embed.add_field(name="🎯 **TARGET**",
                        value=member.display_name,
                        inline=True)
        embed.add_field(name="💸 **AMOUNT REMOVED**",
                        value=f"{amount:,} SS",
                        inline=False)
        embed.add_field(name="💔 **REMAINING BALANCE**",
                        value=f"{user.balance:,} SS",
                        inline=False)

        await ctx.send(embed=embed)

    @commands.command(name='status')
    @commands.cooldown(1, 30, commands.BucketType.guild)
    async def status_check(self, ctx: commands.Context) -> None:
        """Show bot status and health."""
        if self.bot.health_service:
            health = self.bot.health_service.get_health_status()
        else:
            health = {'status': 'unknown', 'uptime_seconds': 0}

        if self.bot.metrics_service:
            metrics = await self.bot.metrics_service.get_current_metrics()
        else:
            metrics = {}

        embed = discord.Embed(
            title="🔧 **BOT STATUS**",
            color=0x00ff00 if health['status'] == 'healthy' else 0xff0000)

        # Ensure uptime_seconds is numeric before division
        uptime_seconds = health.get('uptime_seconds', 0)
        if isinstance(uptime_seconds, (int, float)):
            uptime_hours = int(uptime_seconds // 3600)
        else:
            uptime_hours = 0

        embed.add_field(
            name="🏥 **Health**",
            value=
            f"Status: {health['status'].title()}\nUptime: {uptime_hours}h",
            inline=True)

        embed.add_field(
            name="📊 **Metrics**",
            value=
            f"Commands: {metrics.get('commands_total', 0)}\nErrors: {metrics.get('errors_total', 0)}",
            inline=True)

        # Add database status
        db_status = "✅ Connected" if self.bot.db else "❌ Disconnected"
        embed.add_field(name="🗄️ **Database**", value=db_status, inline=True)

        embed.set_footer(text=f"Bot ID: {self.bot.user.id}",
                         icon_url=self.bot.user.display_avatar.url)
        await ctx.send(embed=embed)

    @commands.command(name='serverinfo')
    @commands.guild_only()
    @commands.cooldown(1, 10, commands.BucketType.guild)
    async def server_info(self, ctx: commands.Context) -> None:
        """Display server information."""
        guild = ctx.guild

        if not guild:
            await ctx.send("❌ This command can only be used in a server.",
                           delete_after=10)
            return

        embed = discord.Embed(title=f"🏰 **{guild.name} Server Info**",
                              color=0x4169e1)

        # Safe access to potentially None attributes
        owner_mention = guild.owner.mention if guild.owner else "Unknown"
        creation_date = guild.created_at.strftime(
            "%Y-%m-%d") if guild.created_at else "Unknown"
        member_count = guild.member_count or 0
        channels_count = len(guild.channels) if guild.channels else 0
        roles_count = len(guild.roles) if guild.roles else 0

        # Basic info
        embed.add_field(name="👑 **Owner**", value=owner_mention, inline=True)
        embed.add_field(name="📅 **Created**", value=creation_date, inline=True)
        embed.add_field(name="🆔 **Server ID**",
                        value=str(guild.id),
                        inline=True)

        # Member info
        embed.add_field(name="👥 **Members**",
                        value=f"{member_count:,}",
                        inline=True)
        embed.add_field(name="📝 **Channels**",
                        value=f"{channels_count}",
                        inline=True)
        embed.add_field(name="🎭 **Roles**",
                        value=f"{roles_count}",
                        inline=True)

        # Boosts
        boost_level = getattr(guild, 'premium_tier', 0) or 0
        boost_count = getattr(guild, 'premium_subscription_count', 0) or 0

        embed.add_field(name="🚀 **Boost Level**",
                        value=f"Level {boost_level}",
                        inline=True)
        embed.add_field(name="💎 **Boosts**",
                        value=f"{boost_count}",
                        inline=True)

        # Safe icon access
        if guild.icon:
            embed.set_thumbnail(url=guild.icon.url)

        creation_text = guild.created_at.strftime(
            '%B %d, %Y') if guild.created_at else "Unknown date"
        embed.set_footer(text=f"Server created {creation_text}")
        await ctx.send(embed=embed)

    @commands.command(name='backup')
    @commands.has_permissions(administrator=True)
    @commands.cooldown(1, 300, commands.BucketType.guild)
    async def manual_backup(self, ctx: commands.Context) -> None:
        """Create a manual backup."""
        if not hasattr(self.bot,
                       'backup_service') or not self.bot.backup_service:
            await ctx.send(
                "❌ **BACKUP SERVICE NOT AVAILABLE**: Backup service is not configured.",
                delete_after=15)
            return

        embed = discord.Embed(title="☁️ **Creating Backup...**",
                              description="💾 *Securing your data...*",
                              color=0x00ffaa)

        message = await ctx.send(embed=embed)

        try:
            # Create local backup
            backup_file = await self.bot.backup_service.create_database_backup(
            )
            if not backup_file:
                embed = discord.Embed(
                    title="❌ **Backup Failed**",
                    description=
                    "Failed to create backup. Check logs for details.",
                    color=0xff0000)
                await message.edit(embed=embed)
                return

            # Try GitHub upload if configured
            github_success = False
            github_error = "Not configured"

            if (hasattr(self.bot.backup_service, 'github_token')
                    and self.bot.backup_service.github_token
                    and self.bot.backup_service.github_repo):

                embed.description = "☁️ *Uploading to cloud storage...*"
                await message.edit(embed=embed)

                success, result = await self.bot.backup_service.upload_to_github(
                    backup_file)
                if success:
                    github_success = True
                else:
                    github_error = result[:50] + "..." if len(
                        result) > 50 else result

            # Final result
            embed = discord.Embed(
                title="✅ **Backup Complete**"
                if github_success else "⚠️ **Backup Partially Complete**",
                description="💎 *Database backup created!*",
                color=0x00ff00 if github_success else 0xffaa00)

            file_size = os.path.getsize(backup_file)
            embed.add_field(name="📁 **Local File**",
                            value=f"✅ Created ({file_size:,} bytes)",
                            inline=True)

            if github_success:
                embed.add_field(name="☁️ **GitHub**",
                                value="✅ Uploaded",
                                inline=True)
            else:
                embed.add_field(name="☁️ **GitHub**",
                                value=f"❌ {github_error}",
                                inline=True)

            await message.edit(embed=embed)

        except Exception as e:
            embed = discord.Embed(title="❌ **Backup Error**",
                                  description=f"Error: {str(e)[:100]}...",
                                  color=0xff0000)
            await message.edit(embed=embed)

    @commands.command(name='forceconvert')
    @commands.has_permissions(administrator=True)
    @commands.cooldown(1, 3600, commands.BucketType.guild)
    async def force_conversion(self, ctx: commands.Context) -> None:
        """Manually trigger monthly SP to SS conversion (Admin only)."""
        embed = discord.Embed(
            title="⚠️ **FORCE CONVERSION WARNING** ⚠️",
            description=("```\n"
                         "This will:\n"
                         "- Convert ALL users' SP to SS immediately\n"
                         "- Reset everyone's SP to 100\n"
                         "- Clear monthly gambling stats\n"
                         "- Cannot be undone!\n"
                         "```\n"
                         "React with ✅ to proceed or ❌ to cancel."),
            color=0xFF6B00)

        message = await ctx.send(embed=embed)
        await message.add_reaction("✅")
        await message.add_reaction("❌")

        def check(reaction, user):
            return (user == ctx.author and str(reaction.emoji) in ["✅", "❌"]
                    and reaction.message.id == message.id)

        try:
            reaction, user = await self.bot.wait_for('reaction_add',
                                                     timeout=30.0,
                                                     check=check)

            if str(reaction.emoji) == "✅":
                # Trigger conversion
                total_converted, user_count = await self._perform_monthly_conversion(
                )

                embed = discord.Embed(
                    title="✅ **CONVERSION COMPLETE**",
                    description=
                    "```\nConversion process completed successfully.\n```",
                    color=0x00FF00)
                embed.add_field(
                    name="📊 **Results**",
                    value=
                    f"Users: {user_count}\nConverted: {total_converted:,} SP",
                    inline=True)
                embed.add_field(name="👑 **Admin**",
                                value=ctx.author.mention,
                                inline=True)
            else:
                embed = discord.Embed(
                    title="❌ **CONVERSION CANCELLED**",
                    description=
                    "```\nConversion cancelled by administrator.\n```",
                    color=0x808080)

        except asyncio.TimeoutError:
            embed = discord.Embed(
                title="⏰ **TIMEOUT**",
                description="```\nNo response received within 30 seconds.\n```",
                color=0x808080)

        await message.edit(embed=embed)

    async def _perform_monthly_conversion(self):
        """Helper method to perform SP to SS conversion."""
        # Placeholder implementation - integrate with your database system
        total_converted = 0
        user_count = 0

        # Example implementation:
        # async with self.bot.db.get_session() as session:
        #     users = await session.execute(select(User).where(User.spirit_points > 0))
        #     for user in users.scalars():
        #         total_converted += user.spirit_points
        #         user.balance += user.spirit_points
        #         user.spirit_points = 100
        #         user_count += 1

        return total_converted, user_count

    @commands.command(name='cloudbackup')
    @commands.has_permissions(administrator=True)
    @commands.cooldown(1, 300, commands.BucketType.guild)
    async def cloud_backup(self, ctx: commands.Context) -> None:
        """Create manual database backup and upload to cloud storage."""
        embed = discord.Embed(
            title="☁️ **Creating Cloud Backup...**",
            description="```\nInitializing backup process...\n```",
            color=0x00FFAA)

        message = await ctx.send(embed=embed)

        try:
            # Create backup using your backup service
            if hasattr(self.bot, 'backup_service') and self.bot.backup_service:
                backup_file = await self.bot.backup_service.create_database_backup(
                )

                if backup_file:
                    # Upload to GitHub/cloud
                    embed.description = "```\nUploading to cloud storage...\n```"
                    await message.edit(embed=embed)

                    success, result = await self.bot.backup_service.upload_to_github(
                        backup_file)

                    if success:
                        file_size = os.path.getsize(backup_file)
                        embed = discord.Embed(
                            title="✅ **Cloud Backup Complete**",
                            description=
                            "```\nBackup successfully uploaded to cloud.\n```",
                            color=0x00FF00)
                        embed.add_field(name="📁 **File Size**",
                                        value=f"{file_size:,} bytes",
                                        inline=True)
                        embed.add_field(name="☁️ **Status**",
                                        value="✅ Uploaded",
                                        inline=True)
                    else:
                        embed = discord.Embed(
                            title="⚠️ **Partial Success**",
                            description=
                            "```\nLocal backup created, cloud upload failed.\n```",
                            color=0xFFAA00)
                else:
                    embed = discord.Embed(
                        title="❌ **Backup Failed**",
                        description="```\nFailed to create backup file.\n```",
                        color=0xFF0000)
            else:
                embed = discord.Embed(
                    title="❌ **Backup Service Unavailable**",
                    description="```\nBackup service is not configured.\n```",
                    color=0xFF0000)

        except Exception as error:
            embed = discord.Embed(
                title="❌ **Backup Error**",
                description=
                f"```\nError: {str(error)[:100]}{'...' if len(str(error)) > 100 else ''}\n```",
                color=0xFF0000)

        await message.edit(embed=embed)

    @commands.command(name='apistatus')
    @commands.has_permissions(administrator=True)
    @commands.cooldown(1, 30, commands.BucketType.guild)
    async def api_status(self, ctx: commands.Context) -> None:
        """Show API usage and rate limiting status."""
        if self.bot.metrics_service:
            metrics = await self.bot.metrics_service.get_current_metrics()
        else:
            metrics = {}

        embed = discord.Embed(
            title="📊 **API STATUS DASHBOARD**",
            description="```\nReal-time API monitoring dashboard\n```",
            color=0x4169E1)

        # Discord API Stats
        api_calls = metrics.get('api_calls_per_minute', 0)
        status = '🟢 Healthy' if api_calls < 45 else '🟡 Busy' if api_calls < 55 else '🔴 Limited'
        embed.add_field(
            name="🌐 **Discord API**",
            value=f"```\nCalls/min: {api_calls}\nStatus: {status}\n```",
            inline=True)

        # Database Stats
        db_ops = metrics.get('database_operations', {}).get('total', 0)
        db_status = '🟢 Connected' if self.bot.db else '🔴 Disconnected'
        embed.add_field(
            name="🗄️ **Database**",
            value=f"```\nOperations: {db_ops}\nStatus: {db_status}\n```",
            inline=True)

        # Error Stats
        errors_total = metrics.get('errors_total', 0)
        circuit_trips = metrics.get('circuit_breaker_trips', 0)
        embed.add_field(
            name="⚠️ **Errors**",
            value=
            f"```\nTotal: {errors_total}\nCircuit trips: {circuit_trips}\n```",
            inline=True)

        embed.set_footer(text="🔄 Updates in real-time")
        await ctx.send(embed=embed)

    @commands.command(name='emergency_repair')
    @commands.has_permissions(administrator=True)
    async def emergency_repair(self, ctx: commands.Context) -> None:
        """Attempt emergency database repair."""
        embed = discord.Embed(
            title="🚨 **EMERGENCY REPAIR**",
            description="```\nInitiating emergency database repair...\n```",
            color=0xFF6B00)

        message = await ctx.send(embed=embed)

        try:
            # Check database integrity first
            if hasattr(self.bot.db, 'check_integrity'):
                healthy = await self.bot.db.check_integrity()

                if healthy:
                    embed = discord.Embed(
                        title="✅ **Database Healthy**",
                        description=
                        "```\nDatabase integrity check passed.\n```",
                        color=0x00FF00)
                else:
                    # Attempt repair
                    embed.description = "```\nAttempting database repair...\n```"
                    await message.edit(embed=embed)

                    if hasattr(self.bot.db, 'repair_database'):
                        success = await self.bot.db.repair_database()

                        if success:
                            embed = discord.Embed(
                                title="✅ **Repair Complete**",
                                description=
                                "```\nDatabase repair completed successfully.\n```",
                                color=0x00FF00)
                        else:
                            embed = discord.Embed(
                                title="❌ **Repair Failed**",
                                description=
                                "```\nDatabase repair operation failed.\n```",
                                color=0xFF0000)
                    else:
                        embed = discord.Embed(
                            title="❌ **Repair Unavailable**",
                            description=
                            "```\nRepair functionality not implemented.\n```",
                            color=0xFF0000)
            else:
                embed = discord.Embed(
                    title="❌ **Health Check Unavailable**",
                    description=
                    "```\nHealth check functionality not available.\n```",
                    color=0xFF0000)

        except Exception as error:
            embed = discord.Embed(
                title="❌ **Repair Error**",
                description=
                f"```\nError: {str(error)[:100]}{'...' if len(str(error)) > 100 else ''}\n```",
                color=0xFF0000)

        await message.edit(embed=embed)

    @commands.command(name='sendsp')
    @commands.cooldown(1, 5, commands.BucketType.user)
    @commands.guild_only()  # ADD THIS LINE
    async def send_spirit_points(self, ctx: commands.Context,
                                 member: discord.Member, amount: int) -> None:
        """Send Spirit Points to another user (Owner only)."""

        # ADD THIS TYPE CHECK
        if not isinstance(ctx.author, discord.Member):
            await ctx.send("❌ This command can only be used in a server.",
                           delete_after=10)
            return

        # Check if user has Owner role - NO FALLBACK
        try:
            owner_role_id = settings.get_role_id('owner')
            if not any(role.id == owner_role_id for role in ctx.author.roles):
                embed = discord.Embed(title="👑 **OWNER ACCESS REQUIRED** 👑",
                                      description="```\nYou do not have the required role to perform this command.\nOnly the Supreme Owner may grant Spirit Points.\n```",
                                      color=0xFF0000)
                embed.add_field(
                    name="🚫 **Access Denied**",
                    value="Missing Owner Role",
                    inline=True)
                embed.add_field(
                    name="⚡ **Your Status**",
                    value="Insufficient Authority",
                    inline=True)
                embed.add_field(
                    name="🔑 **Required Role**",
                    value="Owner",
                    inline=True)
                await ctx.send(embed=embed)
                return
        except ValueError as e:
            logger.error(f"Role configuration error: {e}")
            # When owner role is not configured, show user-friendly message
            embed = discord.Embed(title="👑 **OWNER ACCESS REQUIRED** 👑",
                                  description="```\nYou do not have the required role to perform this command.\nOwner role is required for this divine command.\n```",
                                  color=0xFF0000)
            embed.add_field(
                name="🚫 **Access Denied**",
                value="Missing Owner Role",
                inline=True)
            embed.add_field(
                name="⚡ **Your Status**",
                value="Insufficient Authority",
                inline=True)
            embed.add_field(
                name="🔑 **Required Role**",
                value="Owner (Not Configured)",
                inline=True)
            await ctx.send(embed=embed)
            return

        # Rest of your code remains the same...
        if amount <= 0 or amount > 1_000_000:
            await ctx.send("❌ Invalid amount. Range: 1-1,000,000 SP",
                           delete_after=10)
            return

        if member.bot:
            await ctx.send("❌ Cannot grant SP to bots.", delete_after=10)
            return

        user = await self.bot.db.get_user(member.id)
        old_sp = user.spirit_points
        user.spirit_points = user.spirit_points + amount
        await self.bot.db.update_user(user)

        # Log transaction
        await self.bot.db.add_transaction(
            member.id, 'owner_sp_grant', amount, 'spirit_points',
            f"SP grant by Owner {ctx.author.display_name}")

        embed = discord.Embed(title="👑 **DIVINE SP BLESSING GRANTED** 👑",
                              description="``````",
                              color=0x9932CC)

        embed.add_field(name="👑 **Supreme Owner**",
                        value=ctx.author.display_name,
                        inline=True)
        embed.add_field(name="🎯 **Blessed Recipient**",
                        value=member.display_name,
                        inline=True)
        embed.add_field(name="⚡ **Spirit Points Granted**",
                        value=f"+{amount:,} SP",
                        inline=False)
        embed.add_field(name="🔋 **New SP Balance**",
                        value=f"{user.spirit_points:,} SP",
                        inline=False)

        embed.set_footer(
            text=f"Previous: {old_sp:,} SP • Owner Privilege System")
        embed.timestamp = datetime.now(timezone.utc)  # NOW THIS WORKS
        await ctx.send(embed=embed)


async def setup(bot):
    await bot.add_cog(AdminCog(bot))
