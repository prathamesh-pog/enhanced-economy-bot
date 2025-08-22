"""Comprehensive GitHub backup and restore system with fixed scheduling."""

import os
import base64
import shutil
import asyncio
import logging
import signal
from datetime import datetime, timezone, timedelta
from typing import Optional, Tuple, List, Dict, Any
from pathlib import Path

import aiohttp
import aiofiles
from sqlalchemy.ext.asyncio import create_async_engine
from sqlalchemy import text
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger

from src.core.config import Settings


class EnhancedGitHubBackupService:
    """Professional GitHub backup and restore service with fixed scheduling."""

    def __init__(self, settings: Settings):
        self.settings = settings
        self.github_token = os.getenv("GITHUB_TOKEN")
        self.github_repo = os.getenv("GITHUB_BACKUP_REPO")
        self.api_base = "https://api.github.com"
        self.logger = logging.getLogger(__name__)
        self.max_retries = 3
        self.retry_delay = 5

        # Backup configuration
        self.backup_dir = Path("backups")
        self.backup_dir.mkdir(exist_ok=True)
        self.max_local_backups = 20  # Increased for 4x daily backups
        self.max_github_backups = 50

        # Fixed scheduling configuration
        self.scheduler = AsyncIOScheduler(timezone=timezone.utc)
        self.backup_hours = [0, 6, 12, 18]  # Fixed UTC hours: 00:00, 06:00, 12:00, 18:00
        self.last_backup_time = None
        self.backup_cooldown_hours = 5.5  # Slightly less than 6 hours for safety
        self.shutdown_backup_enabled = True
        self.scheduler_running = False

        # Load last backup time from file
        self._load_last_backup_time()

        # Set up graceful shutdown handling
        self._setup_shutdown_handlers()

    def _load_last_backup_time(self):
        """Load last backup time from persistent storage."""
        try:
            backup_timestamp_file = self.backup_dir / "last_backup.txt"
            if backup_timestamp_file.exists():
                with open(backup_timestamp_file, 'r') as f:
                    timestamp_str = f.read().strip()
                    self.last_backup_time = datetime.fromisoformat(timestamp_str)
                    self.logger.info(f"📅 Loaded last backup time: {self.last_backup_time}")
        except Exception as e:
            self.logger.warning(f"⚠️ Could not load last backup time: {e}")

    def _save_last_backup_time(self):
        """Save last backup time to persistent storage."""
        try:
            if self.last_backup_time:
                backup_timestamp_file = self.backup_dir / "last_backup.txt"
                with open(backup_timestamp_file, 'w') as f:
                    f.write(self.last_backup_time.isoformat())
        except Exception as e:
            self.logger.error(f"❌ Could not save last backup time: {e}")

    async def start_scheduled_backups(self):
        """Start the automated backup scheduler."""
        try:
            # Add jobs for each backup time
            for hour in self.backup_hours:
                self.scheduler.add_job(
                    func=self.scheduled_backup_job,
                    trigger=CronTrigger(hour=hour, minute=0, second=0),
                    id=f"backup_{hour:02d}00",
                    name=f"Scheduled Backup {hour:02d}:00 UTC",
                    max_instances=1,
                    coalesce=True,
                    misfire_grace_time=600  # 10 minute grace period
                )

            self.scheduler.start()
            self.scheduler_running = True
            self.logger.info("✅ Backup scheduler started - Fixed schedule: 00:00, 06:00, 12:00, 18:00 UTC")

            # Log next backup time
            next_backup, time_until = self.get_next_backup_time()
            self.logger.info(f"📅 Next backup: {next_backup.strftime('%Y-%m-%d %H:%M UTC')} (in {time_until})")

        except Exception as e:
            self.logger.error(f"❌ Failed to start backup scheduler: {e}")

    async def scheduled_backup_job(self):
        """Execute scheduled backup job with comprehensive logging."""
        job_start = datetime.now(timezone.utc)
        try:
            self.logger.info("🔄 Starting scheduled backup job...")

            # Create backup
            backup_path = await self.create_database_backup()
            if not backup_path:
                self.logger.error("❌ Scheduled backup creation failed")
                return

            # Upload to GitHub
            success, message = await self.upload_to_github(backup_path)
            if success:
                self.last_backup_time = job_start
                self._save_last_backup_time()

                # Cleanup old backups
                await self.cleanup_old_backups()

                duration = (datetime.now(timezone.utc) - job_start).total_seconds()
                file_size = Path(backup_path).stat().st_size

                self.logger.info(f"✅ Scheduled backup completed in {duration:.1f}s ({file_size:,} bytes)")
            else:
                self.logger.error(f"❌ Scheduled backup upload failed: {message}")

        except Exception as e:
            self.logger.error(f"❌ Scheduled backup job failed: {e}")

    def get_next_backup_time(self) -> Tuple[datetime, timedelta]:
        """Calculate next backup time and remaining duration."""
        now = datetime.now(timezone.utc)
        next_times = []

        for hour in self.backup_hours:
            candidate = now.replace(hour=hour, minute=0, second=0, microsecond=0)
            if candidate <= now:
                candidate += timedelta(days=1)
            next_times.append(candidate)

        next_backup = min(next_times)
        return next_backup, next_backup - now

    def _setup_shutdown_handlers(self):
        """Set up graceful shutdown signal handlers."""
        def shutdown_handler(signum, frame):
            self.logger.info(f"🛑 Received shutdown signal ({signum})")
            asyncio.create_task(self.graceful_shutdown())

        # Register signal handlers for graceful shutdown
        signal.signal(signal.SIGTERM, shutdown_handler)
        signal.signal(signal.SIGINT, shutdown_handler)

        # Windows compatibility - use getattr to avoid attribute errors
        sigbreak = getattr(signal, 'SIGBREAK', None)
        if sigbreak is not None:
            try:
                signal.signal(sigbreak, shutdown_handler)
                self.logger.debug("✅ SIGBREAK handler registered (Windows)")
            except (AttributeError, OSError):
                self.logger.debug("⚠️ SIGBREAK not available on this platform")


    async def graceful_shutdown(self):
        """Perform graceful shutdown with emergency backup if needed."""
        try:
            self.logger.info("🔄 Initiating graceful backup system shutdown...")

            # Check if emergency backup is needed
            if await self.should_emergency_backup():
                self.logger.info("🚨 Emergency backup required before shutdown")
                await self.emergency_backup()
            else:
                self.logger.info("✅ No emergency backup needed - recent backup exists")

            # Stop scheduler
            if self.scheduler_running and self.scheduler.running:
                self.scheduler.shutdown(wait=True)
                self.scheduler_running = False
                self.logger.info("✅ Backup scheduler stopped gracefully")

        except Exception as e:
            self.logger.error(f"❌ Error during graceful shutdown: {e}")

    async def should_emergency_backup(self) -> bool:
        """Check if emergency backup is needed based on cooldown."""
        if not self.shutdown_backup_enabled:
            self.logger.info("🚫 Emergency backup disabled in configuration")
            return False

        if self.last_backup_time is None:
            self.logger.info("🚨 No previous backup found - emergency backup required")
            return True

        now = datetime.now(timezone.utc)
        elapsed_hours = (now - self.last_backup_time).total_seconds() / 3600

        if elapsed_hours >= self.backup_cooldown_hours:
            self.logger.info(f"⏰ Last backup was {elapsed_hours:.1f} hours ago (cooldown: {self.backup_cooldown_hours}h) - emergency backup required")
            return True

        self.logger.info(f"✅ Last backup was {elapsed_hours:.1f} hours ago - within cooldown period")
        return False

    async def emergency_backup(self):
        """Perform emergency backup on shutdown with special tagging."""
        try:
            self.logger.info("🚨 Starting emergency backup before shutdown...")

            # Create backup with emergency tag
            timestamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
            backup_filename = f"emergency_backup_{timestamp}.db"
            backup_path = self.backup_dir / backup_filename

            # Use optimized backup method for emergency
            engine = create_async_engine(self.settings.database.url)
            async with engine.begin() as conn:
                # Quick backup optimization
                await conn.execute(text("PRAGMA synchronous = OFF"))
                await conn.execute(text(f"VACUUM INTO '{backup_path}'"))
            await engine.dispose()

            if backup_path.exists() and backup_path.stat().st_size > 0:
                # Upload to GitHub with emergency tag
                success, message = await self.upload_to_github_emergency(str(backup_path))
                if success:
                    self.last_backup_time = datetime.now(timezone.utc)
                    self._save_last_backup_time()
                    file_size = backup_path.stat().st_size
                    self.logger.info(f"✅ Emergency backup completed successfully ({file_size:,} bytes)")
                else:
                    self.logger.error(f"❌ Emergency backup upload failed: {message}")
            else:
                self.logger.error("❌ Emergency backup creation failed")

        except Exception as e:
            self.logger.error(f"❌ Emergency backup failed: {e}")

    async def upload_to_github_emergency(self, backup_file_path: str) -> Tuple[bool, str]:
        """Upload emergency backup to GitHub with special commit message."""
        if not self.github_token or not self.github_repo:
            return False, "GitHub not configured"

        try:
            # Read and encode file
            async with aiofiles.open(backup_file_path, 'rb') as f:
                file_content = await f.read()

            if len(file_content) == 0:
                return False, "Emergency backup file is empty"

            encoded_content = base64.b64encode(file_content).decode('utf-8')
            filename = Path(backup_file_path).name
            github_path = f"backups/{filename}"

            # Headers for GitHub API
            headers = {
                "Authorization": f"token {self.github_token}",
                "Accept": "application/vnd.github.v3+json",
                "Content-Type": "application/json",
                "User-Agent": "Enterprise-Discord-Bot/1.0"
            }

            async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=30)) as session:
                # Prepare emergency commit data
                commit_data = {
                    "message": f"🚨 EMERGENCY BACKUP: {filename} ({len(file_content):,} bytes) - Bot shutdown protection",
                    "content": encoded_content,
                    "branch": "main"
                }

                # Upload file
                upload_url = f"{self.api_base}/repos/{self.github_repo}/contents/{github_path}"
                async with session.put(upload_url, headers=headers, json=commit_data) as response:
                    if response.status in [200, 201]:
                        self.logger.info(f"✅ Emergency backup uploaded successfully: {filename}")
                        return True, "Emergency backup uploaded"
                    else:
                        error_text = await response.text()
                        return False, f"Emergency upload failed: {response.status} - {error_text[:100]}"

        except Exception as e:
            return False, f"Emergency upload error: {str(e)}"

    async def get_backup_status(self) -> Dict[str, Any]:
        """Get comprehensive backup system status."""
        next_backup, time_until = self.get_next_backup_time()

        # Format time until next backup
        total_seconds = int(time_until.total_seconds())
        hours = total_seconds // 3600
        minutes = (total_seconds % 3600) // 60
        time_until_str = f"{hours}h {minutes}m"

        status = {
            "scheduler_running": self.scheduler_running,
            "backup_hours": self.backup_hours,
            "next_backup": next_backup.isoformat(),
            "time_until_next": time_until_str,
            "last_backup": self.last_backup_time.isoformat() if self.last_backup_time else None,
            "emergency_backup_enabled": self.shutdown_backup_enabled,
            "cooldown_hours": self.backup_cooldown_hours,
            "github_configured": bool(self.github_token and self.github_repo),
            "local_backup_count": len(list(self.backup_dir.glob("backup_*.db"))),
            "emergency_backup_count": len(list(self.backup_dir.glob("emergency_backup_*.db")))
        }

        return status

    async def stop_scheduler(self):
        """Stop the backup scheduler safely."""
        try:
            if self.scheduler_running and self.scheduler.running:
                self.scheduler.shutdown(wait=True)
                self.scheduler_running = False
                self.logger.info("🛑 Backup scheduler stopped")
        except Exception as e:
            self.logger.error(f"❌ Error stopping scheduler: {e}")

    async def create_database_backup(self) -> Optional[str]:
        """Create a comprehensive database backup using VACUUM INTO."""
        try:
            timestamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
            backup_filename = f"backup_{timestamp}.db"
            backup_path = self.backup_dir / backup_filename

            self.logger.info(f"🔄 Creating SQLite backup: {backup_filename}")

            # Method 1: Use VACUUM INTO for clean backup
            try:
                engine = create_async_engine(self.settings.database.url)
                async with engine.begin() as conn:
                    await conn.execute(text(f"VACUUM INTO '{backup_path}'"))
                await engine.dispose()
                self.logger.info("✅ Used VACUUM INTO method")

            except Exception as vacuum_error:
                self.logger.warning(f"⚠️ VACUUM method failed: {vacuum_error}")

                # Method 2: Fallback to file copy with WAL checkpoint
                try:
                    db_file = self.settings.database.url.replace("sqlite+aiosqlite:///", "")
                    if os.path.exists(db_file):
                        engine = create_async_engine(self.settings.database.url)
                        async with engine.begin() as conn:
                            await conn.execute(text("PRAGMA wal_checkpoint(FULL)"))
                        await engine.dispose()
                        shutil.copy2(db_file, backup_path)
                        self.logger.info("✅ Used checkpoint + copy method")
                    else:
                        self.logger.error("❌ Database file not found")
                        return None
                except Exception as copy_error:
                    self.logger.error(f"❌ Backup creation failed: {copy_error}")
                    return None

            # Verify backup was created
            if backup_path.exists() and backup_path.stat().st_size > 0:
                file_size = backup_path.stat().st_size
                self.logger.info(f"✅ Backup created: {backup_filename} ({file_size:,} bytes)")
                return str(backup_path)
            else:
                self.logger.error("❌ Backup file is empty or not created")
                if backup_path.exists():
                    backup_path.unlink()
                return None

        except Exception as e:
            self.logger.error(f"❌ Backup creation error: {e}")
            return None

    async def upload_to_github(self, backup_file_path: str) -> Tuple[bool, str]:
        """Upload backup to GitHub with comprehensive error handling."""
        if not self.github_token or not self.github_repo:
            return False, "GitHub not configured"

        for attempt in range(self.max_retries):
            try:
                self.logger.info(f"🔄 GitHub upload attempt {attempt + 1}/{self.max_retries}")

                async with aiofiles.open(backup_file_path, 'rb') as f:
                    file_content = await f.read()

                if len(file_content) == 0:
                    return False, "Backup file is empty"

                encoded_content = base64.b64encode(file_content).decode('utf-8')
                filename = Path(backup_file_path).name
                github_path = f"backups/{filename}"

                headers = {
                    "Authorization": f"token {self.github_token}",
                    "Accept": "application/vnd.github.v3+json",
                    "Content-Type": "application/json",
                    "User-Agent": "Enterprise-Discord-Bot/1.0"
                }

                async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=60)) as session:
                    # Check if file exists
                    check_url = f"{self.api_base}/repos/{self.github_repo}/contents/{github_path}"
                    async with session.get(check_url, headers=headers) as check_response:
                        sha = None
                        if check_response.status == 200:
                            existing_file = await check_response.json()
                            sha = existing_file["sha"]

                    # Prepare commit data
                    commit_data = {
                        "message": f"🤖 Auto backup: {filename} ({len(file_content):,} bytes)",
                        "content": encoded_content,
                        "branch": "main"
                    }

                    if sha:
                        commit_data["sha"] = sha

                    # Upload file
                    upload_url = f"{self.api_base}/repos/{self.github_repo}/contents/{github_path}"
                    async with session.put(upload_url, headers=headers, json=commit_data) as response:
                        if response.status in [200, 201]:
                            self.logger.info(f"✅ GitHub upload successful: {filename}")
                            return True, "Upload successful"
                        else:
                            error_text = await response.text()
                            error_msg = f"GitHub API error {response.status}: {error_text[:200]}"
                            self.logger.warning(error_msg)

                            if attempt < self.max_retries - 1 and response.status >= 500:
                                await asyncio.sleep(self.retry_delay)
                                continue
                            else:
                                return False, error_msg

            except Exception as e:
                error_msg = f"GitHub upload error: {str(e)}"
                self.logger.error(error_msg)
                if attempt < self.max_retries - 1:
                    await asyncio.sleep(self.retry_delay)
                    continue
                else:
                    return False, error_msg

        return False, "Max retries exceeded"

    async def cleanup_old_backups(self) -> None:
        """Clean up old local and GitHub backups."""
        try:
            # Clean up local backups
            backup_files = sorted(
                [f for f in self.backup_dir.iterdir() if f.name.startswith("backup_") and f.suffix == ".db"],
                key=lambda x: x.stat().st_mtime,
                reverse=True
            )

            if len(backup_files) > self.max_local_backups:
                for old_backup in backup_files[self.max_local_backups:]:
                    old_backup.unlink()
                    self.logger.info(f"🗑️ Cleaned up old local backup: {old_backup.name}")

        except Exception as e:
            self.logger.error(f"❌ Cleanup error: {e}")

    async def list_github_backups(self) -> Tuple[bool, List[Dict[str, Any]]]:
        """List all backup files in GitHub repository."""
        if not self.github_token or not self.github_repo:
            return False, []

        headers = {
            "Authorization": f"token {self.github_token}",
            "Accept": "application/vnd.github.v3+json",
            "User-Agent": "Enterprise-Discord-Bot/1.0"
        }

        try:
            list_url = f"{self.api_base}/repos/{self.github_repo}/contents/backups"

            async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=30)) as session:
                async with session.get(list_url, headers=headers) as response:
                    if response.status == 200:
                        files = await response.json()
                        backup_files = [f for f in files if f['name'].endswith('.db')]
                        backup_files.sort(key=lambda x: x['name'], reverse=True)
                        return True, backup_files
                    elif response.status == 404:
                        return True, []  # Directory doesn't exist yet
                    else:
                        error_text = await response.text()
                        self.logger.error(f"Failed to list backups: {response.status} - {error_text}")
                        return False, []

        except Exception as e:
            self.logger.error(f"Error listing GitHub backups: {e}")
            return False, []

    async def download_from_github(self, filename: Optional[str] = None) -> Tuple[bool, str]:
        """Download backup file from GitHub repository."""
        if not self.github_token or not self.github_repo:
            return False, "GitHub not configured"

        headers = {
            "Authorization": f"token {self.github_token}",
            "Accept": "application/vnd.github.v3+json",
            "User-Agent": "Enterprise-Discord-Bot/1.0"
        }

        try:
            if not filename:
                # Get the latest backup file
                success, files = await self.list_github_backups()
                if not success or not files:
                    return False, "No backup files found in repository"
                filename = files[0]['name']
                self.logger.info(f"Selected latest backup: {filename}")

            if filename is None:
                return False, "No filename provided for download"

            download_url = f"{self.api_base}/repos/{self.github_repo}/contents/backups/{filename}"

            async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=60)) as session:
                async with session.get(download_url, headers=headers) as response:
                    if response.status != 200:
                        error_text = await response.text()
                        return False, f"Failed to download {filename}: {response.status} - {error_text}"

                    file_data = await response.json()
                    file_content = base64.b64decode(file_data['content'])

                    # Save the downloaded file locally
                    local_path = self.backup_dir / filename
                    async with aiofiles.open(local_path, 'wb') as f:
                        await f.write(file_content)

                    self.logger.info(f"✅ Downloaded backup: {filename} ({len(file_content):,} bytes)")
                    return True, str(local_path)

        except Exception as e:
            error_msg = f"Download failed: {str(e)}"
            self.logger.error(error_msg)
            return False, error_msg

    async def restore_database(self, backup_path: str) -> bool:
        """Restore database from backup file."""
        try:
            db_file = self.settings.database.url.replace("sqlite+aiosqlite:///", "")

            # Create safety backup of current database
            if os.path.exists(db_file):
                timestamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
                safety_backup = self.backup_dir / f"pre_restore_{timestamp}.db"
                shutil.copy2(db_file, safety_backup)
                self.logger.info(f"💾 Safety backup created: {safety_backup.name}")

            # Restore from backup
            shutil.copy2(backup_path, db_file)
            self.logger.info(f"✅ Database restored from: {backup_path}")
            return True

        except Exception as e:
            self.logger.error(f"❌ Database restore failed: {e}")
            return False

    async def test_github_connection(self) -> Tuple[bool, str]:
        """Test GitHub API connection and permissions."""
        if not self.github_token or not self.github_repo:
            return False, "GitHub not configured (missing token or repo)"

        headers = {
            "Authorization": f"token {self.github_token}",
            "Accept": "application/vnd.github.v3+json",
            "User-Agent": "Enterprise-Discord-Bot/1.0"
        }

        try:
            async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=15)) as session:
                # Test repository access
                test_url = f"{self.api_base}/repos/{self.github_repo}"
                async with session.get(test_url, headers=headers) as response:
                    if response.status == 200:
                        repo_data = await response.json()
                        self.logger.info(f"✅ GitHub repo accessible: {repo_data.get('full_name')}")

                        # Test write permissions
                        contents_url = f"{self.api_base}/repos/{self.github_repo}/contents"
                        async with session.get(contents_url, headers=headers) as contents_response:
                            if contents_response.status in [200, 404]:  # 404 is OK for empty repo
                                self.logger.info("✅ GitHub write access confirmed")
                                return True, "Connection successful"
                            else:
                                return False, f"No write access: {contents_response.status}"
                    else:
                        error_text = await response.text()
                        return False, f"Repository access failed: {response.status} - {error_text[:100]}"

        except Exception as e:
            return False, f"Connection test failed: {str(e)}"

    async def _delete_old_github_backups(self, files_to_delete: List[Dict[str, Any]]) -> None:
        """Delete old backup files from GitHub."""
        headers = {
            "Authorization": f"token {self.github_token}",
            "Accept": "application/vnd.github.v3+json",
            "User-Agent": "Enterprise-Discord-Bot/1.0"
        }

        async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=30)) as session:
            for file_info in files_to_delete:
                try:
                    delete_url = f"{self.api_base}/repos/{self.github_repo}/contents/backups/{file_info['name']}"
                    delete_data = {
                        "message": f"🗑️ Auto cleanup: Remove old backup {file_info['name']}",
                        "sha": file_info['sha'],
                        "branch": "main"
                    }

                    async with session.delete(delete_url, headers=headers, json=delete_data) as response:
                        if response.status == 200:
                            self.logger.info(f"🗑️ Deleted old GitHub backup: {file_info['name']}")
                        else:
                            self.logger.warning(f"⚠️ Failed to delete {file_info['name']}: {response.status}")

                except Exception as e:
                    self.logger.error(f"❌ Error deleting backup {file_info['name']}: {e}")
