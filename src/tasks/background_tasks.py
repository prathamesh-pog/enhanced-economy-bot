"""Background tasks for bot maintenance."""

import logging
from datetime import datetime, timezone
from discord.ext import tasks

logger = logging.getLogger(__name__)


class BackgroundTasks:
    """Manages all background tasks for the bot."""

    def __init__(self, bot):
        self.bot = bot
        self.db = bot.db

    def start_all_tasks(self):
        """Start all background tasks."""
        self.auto_backup_task.start()
        self.cleanup_expired_items.start()
        self.monthly_conversion_check.start()
        self.health_monitor.start()
        self.revert_expired_nicknames.start()
        self.remove_expired_temp_admins.start()
        logger.info("✅ All background tasks started")

    def stop_all_tasks(self):
        """Stop all background tasks."""
        self.auto_backup_task.cancel()
        self.cleanup_expired_items.cancel()
        self.monthly_conversion_check.cancel()
        self.health_monitor.cancel()
        self.revert_expired_nicknames.cancel()  # FIXED: Added missing cancels
        self.remove_expired_temp_admins.cancel()  # FIXED: Added missing cancels
        logger.info("🛑 All background tasks stopped")

    @tasks.loop(hours=3)
    async def auto_backup_task(self):
        """Automatic backup every 3 hours."""
        try:
            if hasattr(self.bot, 'backup_service') and self.bot.backup_service:
                if hasattr(self.bot.backup_service, 'create_database_backup'):
                    backup_file = await self.bot.backup_service.create_database_backup()
                    if backup_file:
                        if hasattr(self.bot.backup_service, 'upload_to_github'):
                            success, result = await self.bot.backup_service.upload_to_github(backup_file)
                            if success:
                                logger.info("✅ Automated backup completed successfully")
                            else:
                                logger.warning(f"⚠️ Automated backup upload failed: {result}")
                        else:
                            logger.info("✅ Local backup created (GitHub not configured)")
                    else:
                        logger.warning("⚠️ Backup creation returned None")
                else:
                    logger.debug("ℹ️ Using dummy backup service - no actual backup performed")
            else:
                logger.warning("⚠️ No backup service available")
        except Exception as e:
            logger.error(f"❌ Automated backup failed: {e}")

    @tasks.loop(hours=1)
    async def cleanup_expired_items(self):
        """Clean up expired temporary admin roles and name changes."""
        try:
            # Clean up expired temp admin roles
            expired_admins = await self.db.get_expired_temp_admins()
            for user_id, guild_id in expired_admins:
                try:
                    guild = self.bot.get_guild(int(guild_id))
                    if guild:
                        member = guild.get_member(int(user_id))
                        if member:
                            temp_admin_role = guild.get_role(1393927331101544539)  # Replace with actual role ID
                            if temp_admin_role and temp_admin_role in member.roles:
                                await member.remove_roles(temp_admin_role, reason="Temporary admin expired")
                                logger.info(f"🔄 Removed expired temp admin from {member.display_name}")

                    await self.db.remove_temp_admin(user_id)
                except Exception as e:
                    logger.error(f"❌ Error removing temp admin {user_id}: {e}")

            # Clean up expired name changes
            expired_names = await self.db.get_expired_name_changes()
            for target_id, original_nick, guild_id in expired_names:
                try:
                    guild = self.bot.get_guild(int(guild_id))
                    if guild:
                        member = guild.get_member(int(target_id))
                        if member:
                            await member.edit(nick=original_nick, reason="Name change card expired")
                            logger.info(f"🔄 Reverted nickname for {member.display_name}")

                    await self.db.remove_name_change_record(target_id, guild_id)
                except Exception as e:
                    logger.error(f"❌ Error reverting name change {target_id}: {e}")

        except Exception as e:
            logger.error(f"❌ Cleanup task failed: {e}")

    @tasks.loop(hours=24)
    async def monthly_conversion_check(self):
        """Check if monthly SP to SS conversion should run."""
        try:
            now = datetime.now(timezone.utc)
            if now.day == 1 and now.hour == 0:  # 1st of month at midnight UTC
                logger.info("🔄 Starting monthly conversion...")

                # Get all users with SP > 100
                # FIXED: This method needs to be implemented in DatabaseManager
                # For now, we'll implement a placeholder
                converted_total = 0
                user_count = 0

                try:
                    # Placeholder implementation - replace with actual database query
                    # users = await self.db.get_all_users_with_sp()
                    # 
                    # for user in users:
                    #     if user.spirit_points > 100:
                    #         conversion_amount = user.spirit_points - 100
                    #         user.balance = user.balance + conversion_amount
                    #         user.spirit_points = 100
                    #         await self.db.update_user(user)
                    #
                    #         # Log transaction
                    #         await self.db.add_transaction(
                    #             user.id, 'monthly_conversion', conversion_amount, 'balance',
                    #             "Monthly SP to SS conversion"
                    #         )
                    #
                    #         converted_total += conversion_amount
                    #         user_count += 1

                    logger.info("Monthly conversion placeholder - implement get_all_users_with_sp method")

                except Exception as conversion_error:
                    logger.error(f"❌ Conversion process failed: {conversion_error}")

                logger.info(f"✅ Monthly conversion complete: {user_count} users, {converted_total:,} SP converted")

        except Exception as e:
            logger.error(f"❌ Monthly conversion failed: {e}")

    @tasks.loop(minutes=15)
    async def revert_expired_nicknames(self):
        """Revert expired name changes."""
        try:
            expired_changes = await self.db.get_expired_name_changes()

            for target_id, original_nick, guild_id in expired_changes:
                try:
                    guild = self.bot.get_guild(int(guild_id))
                    if not guild:
                        continue

                    member = guild.get_member(int(target_id))
                    if not member:
                        continue

                    # Revert nickname
                    await member.edit(nick=original_nick, reason="Name change card expired")
                    await self.db.remove_name_change_record(target_id, guild_id)

                    logger.info(f"🔄 Reverted nickname for {member.display_name} in {guild.name}")

                except Exception as e:
                    logger.error(f"❌ Failed to revert nickname for {target_id}: {e}")

        except Exception as e:
            logger.error(f"❌ Nickname revert task failed: {e}")

    @tasks.loop(hours=1)
    async def remove_expired_temp_admins(self):
        """Remove expired temporary admin roles."""
        try:
            expired_admins = await self.db.get_expired_temp_admins()

            for user_id, guild_id in expired_admins:
                try:
                    guild = self.bot.get_guild(int(guild_id))
                    if not guild:
                        continue

                    member = guild.get_member(int(user_id))
                    if not member:
                        continue

                    # Remove temp admin role
                    temp_admin_role = guild.get_role(1393927331101544539)  # Replace with actual
                    if temp_admin_role and temp_admin_role in member.roles:
                        await member.remove_roles(temp_admin_role, reason="Temporary admin expired")

                    await self.db.remove_temp_admin(user_id)
                    logger.info(f"🔄 Removed expired temp admin from {member.display_name}")

                except Exception as e:
                    logger.error(f"❌ Failed to remove temp admin for {user_id}: {e}")

        except Exception as e:
            logger.error(f"❌ Temp admin cleanup task failed: {e}")

    @tasks.loop(minutes=5)
    async def health_monitor(self):
        """Monitor bot health and performance."""
        try:
            # Check database connectivity
            if hasattr(self.db, 'check_integrity'):
                if not await self.db.check_integrity():
                    logger.warning("⚠️ Database connection issues detected")
            else:
                logger.debug("Database integrity check method not available")

        except Exception as e:
            logger.error(f"❌ Health monitor failed: {e}")

    # FIXED: Before loop methods for all tasks
    @auto_backup_task.before_loop
    async def before_auto_backup(self):
        await self.bot.wait_until_ready()

    @cleanup_expired_items.before_loop
    async def before_cleanup(self):
        await self.bot.wait_until_ready()

    @monthly_conversion_check.before_loop
    async def before_conversion_check(self):
        await self.bot.wait_until_ready()

    @health_monitor.before_loop
    async def before_health_monitor(self):
        await self.bot.wait_until_ready()

    @revert_expired_nicknames.before_loop
    async def before_nickname_revert(self):
        await self.bot.wait_until_ready()

    @remove_expired_temp_admins.before_loop
    async def before_admin_cleanup(self):
        await self.bot.wait_until_ready()
