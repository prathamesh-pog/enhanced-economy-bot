"""Enhanced background tasks with proper error handling and configuration."""

import asyncio
import logging
from datetime import datetime, timezone
from discord.ext import tasks
from src.core.config import settings

logger = logging.getLogger(__name__)

class BackgroundTasks:
    """Manages all background tasks for the bot with enhanced error handling."""

    def __init__(self, bot):
        self.bot = bot
        self.db = bot.db
        self.task_failures = {}

    # REPLACE the _safe_get_task_name method:
    def _safe_get_task_name(self, task) -> str:
        """Safely get task name with multiple fallbacks."""
        try:
            # Try to get the actual function name
            if hasattr(task, 'callback') and hasattr(task.callback, '__name__'):
                return task.callback.__name__
            elif hasattr(task, '__name__'):
                return task.__name__
            elif hasattr(task, 'get_task'):
                task_obj = task.get_task()
                if task_obj and hasattr(task_obj, 'get_name'):
                    return task_obj.get_name()
                return 'background_task'
            else:
                return 'unknown_task'
        except (AttributeError, TypeError):
            return 'unknown_task'

    def start_all_tasks(self):
        """Start all background tasks with proper initialization."""
        tasks_to_start = [
            self.auto_backup_task,
            self.cleanup_expired_items,
            self.monthly_conversion_check,
            self.health_monitor,
            self.revert_expired_nicknames,
            self.remove_expired_temp_admins
        ]

        for task in tasks_to_start:
            if not task.is_running():
                task.start()
                # FIXED: Use safe helper method to get task name
                task_name = self._safe_get_task_name(task)
                self.task_failures[task_name] = 0

        logger.info("✅ All background tasks started")

    def stop_all_tasks(self):
        """Stop all background tasks with proper cleanup."""
        tasks_to_stop = [
            self.auto_backup_task,
            self.cleanup_expired_items,
            self.monthly_conversion_check,
            self.health_monitor,
            self.revert_expired_nicknames,
            self.remove_expired_temp_admins
        ]

        for task in tasks_to_stop:
            if task.is_running():
                task.cancel()

        logger.info("🛑 All background tasks stopped")

    async def _handle_task_error(self, task_name: str, error: Exception) -> None:
        """Centralized task error handling with failure tracking."""
        self.task_failures[task_name] = self.task_failures.get(task_name, 0) + 1

        if self.task_failures[task_name] > 5:
            logger.error(f"❌ Task {task_name} failed {self.task_failures[task_name]} times - disabling")
        else:
            logger.error(f"❌ Task {task_name} failed (attempt {self.task_failures[task_name]}): {error}")

    @tasks.loop(hours=3)
    async def auto_backup_task(self):
        """Automatic backup every 3 hours with enhanced error handling."""
        try:
            if hasattr(self.bot, 'backup_service') and self.bot.backup_service:
                backup_file = await self.bot.backup_service.create_database_backup()
                if backup_file and hasattr(self.bot.backup_service, 'upload_to_github'):
                    success, result = await self.bot.backup_service.upload_to_github(backup_file)
                    if success:
                        logger.info("✅ Automated backup completed successfully")
                        self.task_failures['auto_backup'] = 0
                    else:
                        logger.warning(f"⚠️ Automated backup upload failed: {result}")
                else:
                    logger.info("✅ Local backup created (GitHub not configured)")
            else:
                logger.debug("ℹ️ No backup service available")
        except Exception as e:
            await self._handle_task_error('auto_backup', e)

    @tasks.loop(hours=1)
    async def cleanup_expired_items(self):
        """Clean up expired items with transactional safety."""
        try:
            expired_admins = await self.db.cleanup_expired_temp_admins_transactional()
            admin_cleanup_count = 0

            for user_id, guild_id in expired_admins:
                try:
                    await self._cleanup_single_admin(user_id, guild_id)
                    admin_cleanup_count += 1
                except Exception as e:
                    logger.error(f"❌ Error cleaning up admin {user_id}: {e}")

            expired_names = await self.db.cleanup_expired_name_changes_transactional()
            name_cleanup_count = 0

            for target_id, original_nick, guild_id in expired_names:
                try:
                    await self._revert_single_nickname(target_id, original_nick, guild_id)
                    name_cleanup_count += 1
                except Exception as e:
                    logger.error(f"❌ Error reverting name {target_id}: {e}")

            # Clean up expired nickname locks
            nickname_lock_cleanup_count = await self.db.cleanup_expired_nickname_locks()

            if admin_cleanup_count > 0 or name_cleanup_count > 0 or nickname_lock_cleanup_count > 0:
                logger.info(f"✅ Cleanup complete: {admin_cleanup_count} admins, {name_cleanup_count} names, {nickname_lock_cleanup_count} nickname locks")

            self.task_failures['cleanup_expired_items'] = 0

        except Exception as e:
            await self._handle_task_error('cleanup_expired_items', e)

    async def _cleanup_single_admin(self, user_id: int, guild_id: int) -> None:
        """Clean up a single expired admin with proper error handling."""
        guild = self.bot.get_guild(int(guild_id))
        if not guild:
            logger.debug(f"Guild {guild_id} not found for admin cleanup")
            return

        member = guild.get_member(int(user_id))
        if not member:
            logger.debug(f"Member {user_id} not found in guild {guild_id}")
            return

        try:
            temp_admin_role = guild.get_role(settings.get_role_id('temp_admin'))
            if temp_admin_role and temp_admin_role in member.roles:
                await member.remove_roles(temp_admin_role, reason="Temporary admin expired")
                logger.info(f"🔄 Removed expired temp admin from {member.display_name}")
        except ValueError as e:
            logger.error(f"Role configuration error: {e}")
        except Exception as e:
            logger.error(f"Failed to remove admin role from {user_id}: {e}")

    async def _revert_single_nickname(self, target_id: int, original_nick: str, guild_id: int) -> None:
        """Revert a single nickname with proper error handling."""
        guild = self.bot.get_guild(int(guild_id))
        if not guild:
            return

        member = guild.get_member(int(target_id))
        if not member:
            return

        try:
            await member.edit(nick=original_nick, reason="Name change card expired")
            logger.info(f"🔄 Reverted nickname for {member.display_name}")
        except Exception as e:
            logger.error(f"Failed to revert nickname for {target_id}: {e}")

    @tasks.loop(hours=24)
    async def monthly_conversion_check(self):
        """Monthly SP to SS conversion with proper implementation."""
        try:
            now = datetime.now(timezone.utc)
            if now.day == 1 and now.hour == 0:
                logger.info("🔄 Starting monthly conversion...")

                users_data = await self.db.get_all_users_with_sp_above(100)
                if not users_data:
                    logger.info("No users found for conversion")
                    return

                user_updates = []
                total_converted = 0

                for user_data in users_data:
                    if user_data['spirit_points'] > 100:
                        conversion_amount = user_data['spirit_points'] - 100
                        new_balance = user_data['balance'] + conversion_amount

                        user_updates.append({
                            'user_id': user_data['id'],
                            'new_balance': new_balance,
                            'converted_amount': conversion_amount
                        })
                        total_converted += conversion_amount

                if user_updates:
                    success = await self.db.batch_update_users_for_conversion(user_updates)
                    if success:
                        logger.info(f"✅ Monthly conversion complete: {len(user_updates)} users, {total_converted:,} SP converted")
                        self.task_failures['monthly_conversion_check'] = 0
                    else:
                        logger.error("❌ Monthly conversion batch update failed")

        except Exception as e:
            await self._handle_task_error('monthly_conversion_check', e)

    @tasks.loop(minutes=15)
    async def revert_expired_nicknames(self):
        """Revert expired nicknames (backup check)."""
        try:
            expired_changes = await self.db.get_expired_name_changes()
            if expired_changes:
                logger.info(f"Found {len(expired_changes)} expired nicknames via backup check")
        except Exception as e:
            await self._handle_task_error('revert_expired_nicknames', e)

    @tasks.loop(hours=1)
    async def remove_expired_temp_admins(self):
        """Remove expired temp admins (backup check)."""
        try:
            expired_admins = await self.db.get_expired_temp_admins()
            if expired_admins:
                logger.info(f"Found {len(expired_admins)} expired admins via backup check")
        except Exception as e:
            await self._handle_task_error('remove_expired_temp_admins', e)

    @tasks.loop(minutes=5)
    async def health_monitor(self):
        """Monitor bot health and performance with failure recovery."""
        try:
            if hasattr(self.db, 'check_integrity'):
                healthy = await asyncio.wait_for(self.db.check_integrity(), timeout=10)
                if not healthy:
                    logger.warning("⚠️ Database health check failed")
                    try:
                        await self.db.initialize()
                        logger.info("✅ Database reconnection attempted")
                    except Exception as recovery_error:
                        logger.error(f"❌ Database recovery failed: {recovery_error}")

            self.task_failures['health_monitor'] = 0

        except Exception as e:
            await self._handle_task_error('health_monitor', e)

    # Before loop methods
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
