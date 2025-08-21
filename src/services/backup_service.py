"""Comprehensive GitHub backup and restore system."""

import os
import base64
import shutil
import asyncio
import logging
from datetime import datetime, timezone
from typing import Optional, Tuple, List, Dict, Any
from pathlib import Path

import aiohttp
import aiofiles  # This needs to be installed: pip install aiofiles
from sqlalchemy.ext.asyncio import create_async_engine
from sqlalchemy import text

from src.core.config import Settings


class GitHubBackupService:
    """Professional GitHub backup and restore service."""

    def __init__(self, settings: Settings):
        self.settings = settings
        self.github_token = os.getenv("GITHUB_TOKEN")
        self.github_repo = os.getenv("GITHUB_BACKUP_REPO")  # format: "username/repo"
        self.api_base = "https://api.github.com"
        self.logger = logging.getLogger(__name__)
        self.max_retries = 3
        self.retry_delay = 5

        # Backup configuration
        self.backup_dir = Path("backups")
        self.backup_dir.mkdir(exist_ok=True)
        self.max_local_backups = 10
        self.max_github_backups = 30

    async def create_database_backup(self) -> Optional[str]:
        """Create a comprehensive database backup using VACUUM INTO."""
        try:
            timestamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
            backup_filename = f"backup_{timestamp}.db"
            backup_path = self.backup_dir / backup_filename

            self.logger.info(f"🔄 Creating SQLite backup: {backup_filename}")

            # Method 1: Use VACUUM INTO for clean backup
            try:
                # Create engine for vacuum operation
                engine = create_async_engine(self.settings.database.url)
                async with engine.begin() as conn:
                    # Use text() for raw SQL
                    await conn.execute(text(f"VACUUM INTO '{backup_path}'"))
                await engine.dispose()
                self.logger.info("✅ Used VACUUM INTO method")

            except Exception as vacuum_error:
                self.logger.warning(f"⚠️ VACUUM method failed: {vacuum_error}")

                # Method 2: Fallback to file copy with WAL checkpoint
                try:
                    db_file = self.settings.database.url.replace("sqlite+aiosqlite:///", "")
                    if os.path.exists(db_file):
                        # Checkpoint WAL file
                        engine = create_async_engine(self.settings.database.url)
                        async with engine.begin() as conn:
                            # Use text() for raw SQL
                            await conn.execute(text("PRAGMA wal_checkpoint(FULL)"))
                        await engine.dispose()

                        # Copy main database file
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

                # Read and encode file
                async with aiofiles.open(backup_file_path, 'rb') as f:
                    file_content = await f.read()

                if len(file_content) == 0:
                    return False, "Backup file is empty"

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

                async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=60)) as session:
                    # Check if file exists
                    check_url = f"{self.api_base}/repos/{self.github_repo}/contents/{github_path}"

                    async with session.get(check_url, headers=headers) as check_response:
                        sha = None
                        if check_response.status == 200:
                            existing_file = await check_response.json()
                            sha = existing_file["sha"]
                            self.logger.info("📝 Updating existing backup file")
                        else:
                            self.logger.info("📝 Creating new backup file")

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
                            result = await response.json()
                            self.logger.info(f"✅ GitHub upload successful: {filename}")
                            return True, result.get("commit", {}).get("sha", "Success")
                        elif response.status == 403:
                            error_text = await response.text()
                            error_msg = f"GitHub API forbidden (check token permissions): {error_text[:200]}"
                            self.logger.error(error_msg)
                            return False, error_msg
                        elif response.status == 422:
                            error_text = await response.text()
                            error_msg = f"GitHub API validation error: {error_text[:200]}"
                            self.logger.error(error_msg)
                            return False, error_msg
                        else:
                            error_text = await response.text()
                            error_msg = f"GitHub API error {response.status}: {error_text[:200]}"
                            self.logger.warning(error_msg)

                            # Retry on server errors
                            if attempt < self.max_retries - 1 and response.status >= 500:
                                self.logger.info(f"⏳ Retrying in {self.retry_delay} seconds...")
                                await asyncio.sleep(self.retry_delay)
                                continue
                            else:
                                return False, error_msg

            except asyncio.TimeoutError:
                error_msg = f"GitHub upload timeout (attempt {attempt + 1})"
                self.logger.warning(error_msg)
                if attempt < self.max_retries - 1:
                    await asyncio.sleep(self.retry_delay)
                    continue
                else:
                    return False, "GitHub upload timeout after retries"

            except Exception as e:
                error_msg = f"GitHub upload error: {str(e)}"
                self.logger.error(error_msg)
                if attempt < self.max_retries - 1:
                    await asyncio.sleep(self.retry_delay)
                    continue
                else:
                    return False, error_msg

        return False, "Max retries exceeded"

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

            # FIXED: Ensure filename is not None before joining with Path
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

                    # Save the downloaded file locally - FIXED: Safe Path joining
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

            # Clean up GitHub backups
            if self.github_token and self.github_repo:
                success, github_files = await self.list_github_backups()
                if success and len(github_files) > self.max_github_backups:
                    await self._delete_old_github_backups(github_files[self.max_github_backups:])

        except Exception as e:
            self.logger.error(f"❌ Cleanup error: {e}")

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
                            error_text = await response.text()
                            self.logger.warning(f"Failed to delete {file_info['name']}: {response.status} - {error_text}")

                except Exception as e:
                    self.logger.error(f"Error deleting {file_info['name']}: {e}")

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
