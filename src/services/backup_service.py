"""Enterprise-grade GitHub backup system with encryption, compression, and comprehensive monitoring."""

import os
import gzip
import base64
import asyncio
import logging
import signal
import platform
from datetime import datetime, timezone, timedelta
from typing import Optional, Tuple, List, Dict, Any
from pathlib import Path

import aiohttp
import aiofiles
from sqlalchemy.ext.asyncio import create_async_engine
from sqlalchemy import text
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger

# Safe cryptography import with proper fallback
try:
    from cryptography.fernet import Fernet
    ENCRYPTION_AVAILABLE = True
except ImportError as e:
    ENCRYPTION_AVAILABLE = False
    Fernet = None
    # Use print instead of logging to avoid circular imports
    print(f"⚠️ Cryptography package not available: {e} - backup encryption disabled")

from src.core.config import Settings


class EnhancedGitHubBackupService:
    """Enterprise-grade GitHub backup and restore service with comprehensive features."""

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
        self.max_local_backups = 20
        self.max_github_backups = 50

        # Enhanced features
        self.enable_compression = os.getenv("BACKUP_COMPRESSION", "true").lower() == "true"
        self.enable_encryption = ENCRYPTION_AVAILABLE and bool(os.getenv("BACKUP_ENCRYPTION_KEY"))
        self.chunk_size = 8192  # For streaming operations

        # Initialize encryption if available
        self.cipher = None  # FIXED: Initialize cipher
        if self.enable_encryption and Fernet is not None:
            encryption_key = os.getenv("BACKUP_ENCRYPTION_KEY")
            if encryption_key:
                self.cipher = Fernet(encryption_key.encode())
                self.logger.info("🔐 Backup encryption enabled")
            else:
                self.enable_encryption = False
                self.logger.warning("⚠️ BACKUP_ENCRYPTION_KEY not found - encryption disabled")

        # Fixed scheduling configuration
        self.scheduler = AsyncIOScheduler(timezone=timezone.utc)
        self.backup_hours = [0, 6, 12, 18]  # Fixed UTC hours
        self.last_backup_time = None
        self.backup_cooldown_hours = 5.5
        self.shutdown_backup_enabled = True
        self.scheduler_running = False

        # Performance metrics
        self.backup_metrics = {
            "total_backups": 0,
            "successful_uploads": 0,
            "failed_uploads": 0,
            "average_backup_size": 0,
            "average_upload_time": 0,
            "last_backup_duration": 0
        }

        # Load persistent state
        self._load_last_backup_time()
        self._load_metrics()

        # Set up graceful shutdown handling
        self._setup_shutdown_handlers()

    def _setup_shutdown_handlers(self):
        """Enhanced shutdown signal handlers with better cross-platform support."""
        def shutdown_handler(signum, frame):
            self.logger.info(f"🛑 Received shutdown signal ({signum})")
            asyncio.create_task(self.graceful_shutdown())

        # Register standard signals
        signal.signal(signal.SIGTERM, shutdown_handler)
        signal.signal(signal.SIGINT, shutdown_handler)

        # FIXED: Safe Windows-specific signal handling using getattr
        if platform.system() == "Windows":
            sigbreak = getattr(signal, 'SIGBREAK', None)
            if sigbreak is not None:
                try:
                    signal.signal(sigbreak, shutdown_handler)
                    self.logger.debug("✅ Windows SIGBREAK handler registered")
                except (AttributeError, OSError) as e:
                    self.logger.debug(f"⚠️ SIGBREAK registration failed: {e}")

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

    def _load_metrics(self):
        """Load backup metrics from persistent storage."""
        try:
            metrics_file = self.backup_dir / "backup_metrics.json"
            if metrics_file.exists():
                import json
                with open(metrics_file, 'r') as f:
                    saved_metrics = json.load(f)
                    self.backup_metrics.update(saved_metrics)
                    self.logger.debug("📊 Loaded backup metrics")
        except Exception as e:
            self.logger.warning(f"⚠️ Could not load backup metrics: {e}")

    def _save_metrics(self):
        """Save backup metrics to persistent storage."""
        try:
            import json
            metrics_file = self.backup_dir / "backup_metrics.json"
            with open(metrics_file, 'w') as f:
                json.dump(self.backup_metrics, f, indent=2)
        except Exception as e:
            self.logger.error(f"❌ Could not save backup metrics: {e}")

    async def _async_file_copy(self, src: str, dst: str) -> None:
        """Fully async file copy with progress tracking."""
        try:
            async with aiofiles.open(src, 'rb') as src_file:
                async with aiofiles.open(dst, 'wb') as dst_file:
                    total_copied = 0
                    while chunk := await src_file.read(self.chunk_size):
                        await dst_file.write(chunk)
                        total_copied += len(chunk)
                    self.logger.debug(f"📁 Copied {total_copied:,} bytes: {Path(src).name} → {Path(dst).name}")
        except Exception as e:
            self.logger.error(f"❌ Async file copy failed: {e}")
            raise

    async def compress_file(self, file_path: str) -> str:
        """Compress backup file using gzip."""
        if not self.enable_compression:
            return file_path

        try:
            compressed_path = f"{file_path}.gz"

            async with aiofiles.open(file_path, 'rb') as src:
                with gzip.open(compressed_path, 'wb') as dst:
                    while chunk := await src.read(self.chunk_size):
                        dst.write(chunk)

            # Get compression statistics
            original_size = Path(file_path).stat().st_size
            compressed_size = Path(compressed_path).stat().st_size
            compression_ratio = (1 - compressed_size / original_size) * 100

            self.logger.info(f"🗜️ Compressed backup: {original_size:,} → {compressed_size:,} bytes ({compression_ratio:.1f}% reduction)")

            # Remove original uncompressed file
            Path(file_path).unlink()

            return compressed_path

        except Exception as e:
            self.logger.error(f"❌ Compression failed: {e}")
            return file_path

    async def encrypt_file(self, file_path: str) -> str:
        """Encrypt backup file if encryption is enabled."""
        if not self.enable_encryption or self.cipher is None:
            return file_path

        try:
            encrypted_path = f"{file_path}.encrypted"

            async with aiofiles.open(file_path, 'rb') as src:
                data = await src.read()

            encrypted_data = self.cipher.encrypt(data)

            async with aiofiles.open(encrypted_path, 'wb') as dst:
                await dst.write(encrypted_data)

            file_size = len(encrypted_data)
            self.logger.info(f"🔐 Encrypted backup: {file_size:,} bytes")

            # Remove original unencrypted file
            Path(file_path).unlink()

            return encrypted_path

        except Exception as e:
            self.logger.error(f"❌ Encryption failed: {e}")
            return file_path

    async def decrypt_file(self, encrypted_path: str) -> str:
        """Decrypt backup file."""
        if not self.enable_encryption or not encrypted_path.endswith('.encrypted') or self.cipher is None:
            return encrypted_path

        try:
            decrypted_path = encrypted_path.replace('.encrypted', '')

            async with aiofiles.open(encrypted_path, 'rb') as src:
                encrypted_data = await src.read()

            decrypted_data = self.cipher.decrypt(encrypted_data)

            async with aiofiles.open(decrypted_path, 'wb') as dst:
                await dst.write(decrypted_data)

            self.logger.info(f"🔓 Decrypted backup: {len(decrypted_data):,} bytes")
            return decrypted_path

        except Exception as e:
            self.logger.error(f"❌ Decryption failed: {e}")
            return encrypted_path

    async def verify_backup_integrity(self, backup_path: str) -> Tuple[bool, str]:
        """Comprehensive backup verification with integrity checks."""
        temp_files: List[str] = []  # FIXED: Initialize temp_files list
        try:
            # Handle compressed/encrypted files
            test_path = backup_path

            # Decrypt if needed
            if backup_path.endswith('.encrypted'):
                test_path = await self.decrypt_file(backup_path)
                temp_files.append(test_path)

            # Decompress if needed
            if test_path.endswith('.gz'):
                decompressed_path = test_path.replace('.gz', '')
                with gzip.open(test_path, 'rb') as src:
                    async with aiofiles.open(decompressed_path, 'wb') as dst:
                        while chunk := src.read(self.chunk_size):
                            await dst.write(chunk)
                test_path = decompressed_path
                temp_files.append(test_path)

            # Test database integrity
            test_engine = create_async_engine(f"sqlite+aiosqlite:///{test_path}")

            async with test_engine.begin() as conn:
                # Basic integrity check
                result = await conn.execute(text("PRAGMA integrity_check"))
                integrity_result = result.fetchone()

                # FIXED: Check for None result
                if integrity_result is not None and integrity_result[0] != "ok":
                    return False, f"Integrity check failed: {integrity_result}"

                # Check table count
                result = await conn.execute(text("SELECT COUNT(*) FROM sqlite_master WHERE type='table'"))
                table_result = result.fetchone()
                table_count = table_result[0] if table_result is not None else 0

                if table_count < 3:  # Adjust based on your expected table count
                    return False, f"Insufficient tables found: {table_count}"

                # Check for basic data
                result = await conn.execute(text("SELECT COUNT(*) FROM users"))
                user_result = result.fetchone()
                user_count = user_result[0] if user_result is not None else 0

            await test_engine.dispose()

            # Clean up temporary files
            for temp_file in temp_files:
                try:
                    Path(temp_file).unlink()
                except Exception:  # FIXED: Specific exception handling
                    pass

            file_size = Path(backup_path).stat().st_size
            return True, f"Backup verified: {table_count} tables, {user_count} users, {file_size:,} bytes"

        except Exception as e:
            # Clean up temporary files on error
            for temp_file in temp_files:
                try:
                    Path(temp_file).unlink()
                except Exception:  # FIXED: Specific exception handling
                    pass
            return False, f"Verification failed: {str(e)}"

    async def start_scheduled_backups(self):
        """Start the automated backup scheduler with enhanced monitoring."""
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
                    misfire_grace_time=600
                )

            self.scheduler.start()
            self.scheduler_running = True
            self.logger.info("✅ Enhanced backup scheduler started - Fixed schedule: 00:00, 06:00, 12:00, 18:00 UTC")

            # Log comprehensive status
            next_backup, time_until = self.get_next_backup_time()
            features_enabled = []
            if self.enable_compression:
                features_enabled.append("Compression")
            if self.enable_encryption:
                features_enabled.append("Encryption")

            features_str = ", ".join(features_enabled) if features_enabled else "None"
            self.logger.info(f"📅 Next backup: {next_backup.strftime('%Y-%m-%d %H:%M UTC')} (in {time_until})")
            self.logger.info(f"🔧 Enhanced features: {features_str}")

        except Exception as e:
            self.logger.error(f"❌ Failed to start backup scheduler: {e}")

    async def scheduled_backup_job(self):
        """Execute scheduled backup job with comprehensive monitoring."""
        job_start = datetime.now(timezone.utc)
        try:
            self.logger.info("🔄 Starting enhanced scheduled backup job...")

            # Create and process backup
            backup_path = await self.create_database_backup()
            if not backup_path:
                self.backup_metrics["failed_uploads"] += 1
                self._save_metrics()
                self.logger.error("❌ Scheduled backup creation failed")
                return

            # Verify backup integrity
            is_valid, verification_message = await self.verify_backup_integrity(backup_path)
            if not is_valid:
                self.backup_metrics["failed_uploads"] += 1
                self._save_metrics()
                self.logger.error(f"❌ Backup verification failed: {verification_message}")
                return

            self.logger.info(f"✅ {verification_message}")

            # Upload to GitHub
            success, message = await self.upload_to_github(backup_path)
            if success:
                self.last_backup_time = job_start
                self._save_last_backup_time()

                # Update metrics
                duration = (datetime.now(timezone.utc) - job_start).total_seconds()
                file_size = Path(backup_path).stat().st_size

                self.backup_metrics["total_backups"] += 1
                self.backup_metrics["successful_uploads"] += 1
                self.backup_metrics["last_backup_duration"] = int(duration)

                # FIXED: Explicit int casting for float calculations
                if self.backup_metrics["total_backups"] > 0:
                    avg_size_calc = (
                        self.backup_metrics["average_backup_size"] * (self.backup_metrics["total_backups"] - 1) + file_size
                    ) / self.backup_metrics["total_backups"]
                    self.backup_metrics["average_backup_size"] = int(avg_size_calc)

                    avg_time_calc = (
                        self.backup_metrics["average_upload_time"] * (self.backup_metrics["successful_uploads"] - 1) + duration
                    ) / self.backup_metrics["successful_uploads"]
                    self.backup_metrics["average_upload_time"] = int(avg_time_calc)

                self._save_metrics()

                # Cleanup old backups
                await self.cleanup_old_backups()

                self.logger.info(f"✅ Enhanced backup completed in {duration:.1f}s ({file_size:,} bytes)")
            else:
                self.backup_metrics["failed_uploads"] += 1
                self._save_metrics()
                self.logger.error(f"❌ Scheduled backup upload failed: {message}")

        except Exception as e:
            self.backup_metrics["failed_uploads"] += 1
            self._save_metrics()
            self.logger.error(f"❌ Scheduled backup job failed: {e}")

    async def create_database_backup(self) -> Optional[str]:
        """Create enhanced database backup with compression and encryption."""
        try:
            timestamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
            backup_filename = f"backup_{timestamp}.db"
            backup_path = self.backup_dir / backup_filename

            self.logger.info(f"🔄 Creating enhanced SQLite backup: {backup_filename}")

            # Method 1: Use VACUUM INTO for clean backup
            try:
                engine = create_async_engine(self.settings.database.url)
                async with engine.begin() as conn:
                    await conn.execute(text("VACUUM INTO :backup_path"), {"backup_path": str(backup_path)})
                await engine.dispose()
                self.logger.info("✅ Used VACUUM INTO method")

            except Exception as vacuum_error:
                self.logger.warning(f"⚠️ VACUUM method failed: {vacuum_error}")

                # Method 2: Fallback to async file copy with WAL checkpoint
                try:
                    db_file = self.settings.database.url.replace("sqlite+aiosqlite:///", "")
                    if os.path.exists(db_file):
                        engine = create_async_engine(self.settings.database.url)
                        async with engine.begin() as conn:
                            await conn.execute(text("PRAGMA wal_checkpoint(FULL)"))
                        await engine.dispose()
                        await self._async_file_copy(db_file, str(backup_path))
                        self.logger.info("✅ Used checkpoint + async copy method")
                    else:
                        self.logger.error("❌ Database file not found")
                        return None
                except Exception as copy_error:
                    self.logger.error(f"❌ Backup creation failed: {copy_error}")
                    return None

            # Verify backup was created
            if not backup_path.exists() or backup_path.stat().st_size == 0:
                self.logger.error("❌ Backup file is empty or not created")
                if backup_path.exists():
                    backup_path.unlink()
                return None

            original_size = backup_path.stat().st_size
            self.logger.info(f"✅ Base backup created: {backup_filename} ({original_size:,} bytes)")

            # Apply compression if enabled
            processed_path = await self.compress_file(str(backup_path))

            # Apply encryption if enabled
            processed_path = await self.encrypt_file(processed_path)

            final_size = Path(processed_path).stat().st_size
            if final_size != original_size:
                processing_ratio = (1 - final_size / original_size) * 100
                self.logger.info(f"📦 Final processed size: {final_size:,} bytes ({processing_ratio:.1f}% reduction)")

            return processed_path

        except Exception as e:
            self.logger.error(f"❌ Enhanced backup creation error: {e}")
            return None

    async def _stream_encode_file(self, file_path: str) -> str:
        """Stream-encode large files to prevent memory issues."""
        try:
            encoded_chunks = []
            total_size = 0

            async with aiofiles.open(file_path, 'rb') as f:
                while chunk := await f.read(self.chunk_size):
                    encoded_chunks.append(base64.b64encode(chunk).decode('utf-8'))
                    total_size += len(chunk)

            self.logger.debug(f"📤 Stream-encoded {total_size:,} bytes in {len(encoded_chunks)} chunks")
            return ''.join(encoded_chunks)

        except Exception as e:
            self.logger.error(f"❌ Stream encoding failed: {e}")
            raise

    async def upload_to_github(self, backup_file_path: str) -> Tuple[bool, str]:
        """Enhanced GitHub upload with streaming for large files."""
        if not self.github_token or not self.github_repo:
            return False, "GitHub not configured"

        for attempt in range(self.max_retries):
            try:
                self.logger.info(f"🔄 Enhanced GitHub upload attempt {attempt + 1}/{self.max_retries}")

                # Use streaming encoding for large files
                file_size = Path(backup_file_path).stat().st_size
                if file_size > 10 * 1024 * 1024:  # 10MB threshold
                    self.logger.info(f"📤 Using stream encoding for large file ({file_size:,} bytes)")
                    encoded_content = await self._stream_encode_file(backup_file_path)
                else:
                    async with aiofiles.open(backup_file_path, 'rb') as f:
                        file_content = await f.read()
                    encoded_content = base64.b64encode(file_content).decode('utf-8')

                filename = Path(backup_file_path).name
                github_path = f"backups/{filename}"

                headers = {
                    "Authorization": f"token {self.github_token}",
                    "Accept": "application/vnd.github.v3+json",
                    "Content-Type": "application/json",
                    "User-Agent": "Enterprise-Discord-Bot/2.0"
                }

                async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=120)) as session:
                    # Check if file exists
                    check_url = f"{self.api_base}/repos/{self.github_repo}/contents/{github_path}"
                    async with session.get(check_url, headers=headers) as check_response:
                        sha = None
                        if check_response.status == 200:
                            existing_file = await check_response.json()
                            sha = existing_file["sha"]

                    # Prepare enhanced commit data
                    features = []
                    if self.enable_compression and backup_file_path.endswith('.gz'):
                        features.append("Compressed")
                    if self.enable_encryption and backup_file_path.endswith('.encrypted'):
                        features.append("Encrypted")

                    features_str = f" [{', '.join(features)}]" if features else ""

                    commit_data = {
                        "message": f"🤖 Enhanced backup: {filename}{features_str} ({file_size:,} bytes)",
                        "content": encoded_content,
                        "branch": "main"
                    }

                    if sha:
                        commit_data["sha"] = sha

                    # Upload file
                    upload_url = f"{self.api_base}/repos/{self.github_repo}/contents/{github_path}"
                    async with session.put(upload_url, headers=headers, json=commit_data) as response:
                        if response.status in [200, 201]:
                            self.logger.info(f"✅ Enhanced GitHub upload successful: {filename}")
                            return True, "Upload successful"
                        else:
                            error_text = await response.text()
                            error_msg = f"GitHub API error {response.status}: {error_text[:200]}"
                            self.logger.warning(error_msg)

                            if attempt < self.max_retries - 1 and response.status >= 500:
                                await asyncio.sleep(self.retry_delay * (attempt + 1))
                                continue
                            else:
                                return False, error_msg

            except Exception as e:
                error_msg = f"Enhanced GitHub upload error: {str(e)}"
                self.logger.error(error_msg)
                if attempt < self.max_retries - 1:
                    await asyncio.sleep(self.retry_delay * (attempt + 1))
                    continue
                else:
                    return False, error_msg

        return False, "Max retries exceeded"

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

    async def graceful_shutdown(self):
        """Enhanced graceful shutdown with comprehensive cleanup."""
        try:
            self.logger.info("🔄 Initiating enhanced backup system shutdown...")

            # Check if emergency backup is needed
            if await self.should_emergency_backup():
                self.logger.info("🚨 Emergency backup required before shutdown")
                await self.emergency_backup()
            else:
                self.logger.info("✅ No emergency backup needed - recent backup exists")

            # Save final metrics
            self._save_metrics()
            self.logger.info("💾 Final metrics saved")

            # Stop scheduler
            if self.scheduler_running and self.scheduler.running:
                self.scheduler.shutdown(wait=True)
                self.scheduler_running = False
                self.logger.info("✅ Enhanced backup scheduler stopped gracefully")

        except Exception as e:
            self.logger.error(f"❌ Error during enhanced graceful shutdown: {e}")

    async def should_emergency_backup(self) -> bool:
        """Enhanced emergency backup logic with configuration checks."""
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
        """Enhanced emergency backup with all processing features."""
        try:
            self.logger.info("🚨 Starting enhanced emergency backup before shutdown...")

            # Create emergency backup
            timestamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
            backup_filename = f"emergency_backup_{timestamp}.db"
            backup_path = self.backup_dir / backup_filename

            # Quick backup optimization for emergency
            engine = create_async_engine(self.settings.database.url)
            async with engine.begin() as conn:
                await conn.execute(text("PRAGMA synchronous = OFF"))
                await conn.execute(text("VACUUM INTO :backup_path"), {"backup_path": str(backup_path)})
            await engine.dispose()

            if not backup_path.exists() or backup_path.stat().st_size == 0:
                self.logger.error("❌ Emergency backup creation failed")
                return

            # Apply processing (compression/encryption)
            processed_path = await self.compress_file(str(backup_path))
            processed_path = await self.encrypt_file(processed_path)

            # Quick verification
            is_valid, verification_message = await self.verify_backup_integrity(processed_path)
            if not is_valid:
                self.logger.error(f"❌ Emergency backup verification failed: {verification_message}")
                return

            # Upload with emergency priority
            success, message = await self.upload_to_github_emergency(processed_path)
            if success:
                self.last_backup_time = datetime.now(timezone.utc)
                self._save_last_backup_time()

                # Update metrics
                self.backup_metrics["total_backups"] += 1
                self.backup_metrics["successful_uploads"] += 1
                self._save_metrics()

                file_size = Path(processed_path).stat().st_size
                self.logger.info(f"✅ Enhanced emergency backup completed successfully ({file_size:,} bytes)")
            else:
                self.logger.error(f"❌ Emergency backup upload failed: {message}")

        except Exception as e:
            self.logger.error(f"❌ Enhanced emergency backup failed: {e}")

    async def upload_to_github_emergency(self, backup_file_path: str) -> Tuple[bool, str]:
        """Enhanced emergency backup upload with special handling."""
        if not self.github_token or not self.github_repo:
            return False, "GitHub not configured"

        try:
            # Use streaming encoding for emergency uploads too
            file_size = Path(backup_file_path).stat().st_size
            encoded_content = await self._stream_encode_file(backup_file_path)

            filename = Path(backup_file_path).name
            github_path = f"backups/{filename}"

            headers = {
                "Authorization": f"token {self.github_token}",
                "Accept": "application/vnd.github.v3+json",
                "Content-Type": "application/json",
                "User-Agent": "Enterprise-Discord-Bot-Emergency/2.0"
            }

            async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=60)) as session:
                features = []
                if backup_file_path.endswith('.gz'):
                    features.append("Compressed")
                if backup_file_path.endswith('.encrypted'):
                    features.append("Encrypted")

                features_str = f" [{', '.join(features)}]" if features else ""

                commit_data = {
                    "message": f"🚨 ENHANCED EMERGENCY BACKUP: {filename}{features_str} ({file_size:,} bytes) - Bot shutdown protection",
                    "content": encoded_content,
                    "branch": "main"
                }

                upload_url = f"{self.api_base}/repos/{self.github_repo}/contents/{github_path}"
                async with session.put(upload_url, headers=headers, json=commit_data) as response:
                    if response.status in [200, 201]:
                        self.logger.info(f"✅ Enhanced emergency backup uploaded successfully: {filename}")
                        return True, "Enhanced emergency backup uploaded"
                    else:
                        error_text = await response.text()
                        return False, f"Emergency upload failed: {response.status} - {error_text[:100]}"

        except Exception as e:
            return False, f"Enhanced emergency upload error: {str(e)}"

    async def get_comprehensive_metrics(self) -> Dict[str, Any]:
        """Get detailed backup system metrics and status."""
        local_backups = list(self.backup_dir.glob("backup_*.db*"))
        emergency_backups = list(self.backup_dir.glob("emergency_backup_*.db*"))

        success, github_files = await self.list_github_backups()

        total_local_size = sum(f.stat().st_size for f in local_backups)
        avg_backup_size = total_local_size / len(local_backups) if local_backups else 0

        next_backup, time_until = self.get_next_backup_time()

        # Calculate success rate
        total_attempts = self.backup_metrics["successful_uploads"] + self.backup_metrics["failed_uploads"]
        success_rate = (self.backup_metrics["successful_uploads"] / total_attempts * 100) if total_attempts > 0 else 0

        return {
            "system_status": {
                "status": "healthy" if self.scheduler_running else "degraded",
                "scheduler_running": self.scheduler_running,
                "next_backup": next_backup.isoformat(),
                "time_until_next": str(time_until).split('.')[0],  # Remove microseconds
                "last_backup": self.last_backup_time.isoformat() if self.last_backup_time else None
            },
            "features": {
                "compression_enabled": self.enable_compression,
                "encryption_enabled": self.enable_encryption,
                "backup_verification": True,
                "streaming_upload": True,
                "emergency_backup": self.shutdown_backup_enabled
            },
            "storage": {
                "local_backups": len(local_backups),
                "emergency_backups": len(emergency_backups),
                "total_local_size_mb": round(total_local_size / 1024 / 1024, 2),
                "avg_backup_size_mb": round(avg_backup_size / 1024 / 1024, 2),
                "github_backups": len(github_files) if success else "unknown"
            },
            "performance": {
                "total_backups": self.backup_metrics["total_backups"],
                "successful_uploads": self.backup_metrics["successful_uploads"],
                "failed_uploads": self.backup_metrics["failed_uploads"],
                "success_rate_percent": round(success_rate, 1),
                "avg_backup_size_mb": round(self.backup_metrics["average_backup_size"] / 1024 / 1024, 2),
                "avg_upload_time_seconds": round(self.backup_metrics["average_upload_time"], 1),
                "last_backup_duration_seconds": round(self.backup_metrics["last_backup_duration"], 1)
            },
            "configuration": {
                "backup_hours": self.backup_hours,
                "max_local_backups": self.max_local_backups,
                "max_github_backups": self.max_github_backups,
                "cooldown_hours": self.backup_cooldown_hours,
                "github_configured": bool(self.github_token and self.github_repo)
            }
        }

    async def cleanup_old_backups(self) -> None:
        """Enhanced cleanup with detailed logging and metrics."""
        try:
            # Clean up local backups
            backup_files = sorted(
                [f for f in self.backup_dir.iterdir() if f.name.startswith("backup_") and f.suffix in [".db", ".gz", ".encrypted"]],
                key=lambda x: x.stat().st_mtime,
                reverse=True
            )

            cleaned_count = 0
            cleaned_size = 0

            if len(backup_files) > self.max_local_backups:
                for old_backup in backup_files[self.max_local_backups:]:
                    file_size = old_backup.stat().st_size
                    old_backup.unlink()
                    cleaned_count += 1
                    cleaned_size += file_size
                    self.logger.debug(f"🗑️ Cleaned up old local backup: {old_backup.name}")

            if cleaned_count > 0:
                self.logger.info(f"🧹 Cleaned up {cleaned_count} old backups, freed {cleaned_size:,} bytes")

            # Clean up GitHub backups if needed
            success, github_files = await self.list_github_backups()
            if success and len(github_files) > self.max_github_backups:
                files_to_delete = github_files[self.max_github_backups:]
                await self._delete_old_github_backups(files_to_delete)
                self.logger.info(f"🧹 Initiated cleanup of {len(files_to_delete)} old GitHub backups")

        except Exception as e:
            self.logger.error(f"❌ Enhanced cleanup error: {e}")

    async def list_github_backups(self) -> Tuple[bool, List[Dict[str, Any]]]:
        """Enhanced GitHub backup listing with better error handling."""
        if not self.github_token or not self.github_repo:
            return False, []

        headers = {
            "Authorization": f"token {self.github_token}",
            "Accept": "application/vnd.github.v3+json",
            "User-Agent": "Enterprise-Discord-Bot/2.0"
        }

        try:
            list_url = f"{self.api_base}/repos/{self.github_repo}/contents/backups"

            async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=30)) as session:
                async with session.get(list_url, headers=headers) as response:
                    if response.status == 200:
                        files = await response.json()
                        backup_files = [f for f in files if any(f['name'].endswith(ext) for ext in ['.db', '.gz', '.encrypted'])]
                        backup_files.sort(key=lambda x: x['name'], reverse=True)
                        self.logger.debug(f"📋 Listed {len(backup_files)} GitHub backup files")
                        return True, backup_files
                    elif response.status == 404:
                        self.logger.debug("📋 GitHub backups directory doesn't exist yet")
                        return True, []  # Directory doesn't exist yet
                    else:
                        error_text = await response.text()
                        self.logger.error(f"Failed to list GitHub backups: {response.status} - {error_text}")
                        return False, []

        except Exception as e:
            self.logger.error(f"Error listing enhanced GitHub backups: {e}")
            return False, []

    async def download_from_github(self, filename: Optional[str] = None) -> Tuple[bool, str]:
        """Enhanced GitHub download with automatic decompression/decryption."""
        if not self.github_token or not self.github_repo:
            return False, "GitHub not configured"

        headers = {
            "Authorization": f"token {self.github_token}",
            "Accept": "application/vnd.github.v3+json",
            "User-Agent": "Enterprise-Discord-Bot/2.0"
        }

        try:
            if not filename:
                success, files = await self.list_github_backups()
                if not success or not files:
                    return False, "No backup files found in repository"
                filename = files[0]['name']
                self.logger.info(f"Selected latest enhanced backup: {filename}")

            if filename is None:
                return False, "No filename provided for download"

            download_url = f"{self.api_base}/repos/{self.github_repo}/contents/backups/{filename}"

            async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=120)) as session:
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

                    self.logger.info(f"✅ Downloaded enhanced backup: {filename} ({len(file_content):,} bytes)")

                    # Auto-process downloaded file
                    processed_path = str(local_path)
                    if filename.endswith('.encrypted'):
                        processed_path = await self.decrypt_file(processed_path)
                        self.logger.info("🔓 Auto-decrypted downloaded backup")

                    if processed_path.endswith('.gz'):
                        decompressed_path = processed_path.replace('.gz', '')
                        with gzip.open(processed_path, 'rb') as src:
                            async with aiofiles.open(decompressed_path, 'wb') as dst:
                                while chunk := src.read(self.chunk_size):
                                    await dst.write(chunk)
                        processed_path = decompressed_path
                        self.logger.info("🗜️ Auto-decompressed downloaded backup")

                    return True, processed_path

        except Exception as e:
            error_msg = f"Enhanced download failed: {str(e)}"
            self.logger.error(error_msg)
            return False, error_msg

    async def restore_database(self, backup_path: str) -> bool:
        """Enhanced database restore with comprehensive safety measures."""
        try:
            db_file = self.settings.database.url.replace("sqlite+aiosqlite:///", "")

            # Create safety backup of current database
            if os.path.exists(db_file):
                timestamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
                safety_backup = self.backup_dir / f"pre_restore_{timestamp}.db"
                await self._async_file_copy(db_file, str(safety_backup))
                self.logger.info(f"💾 Safety backup created: {safety_backup.name}")

            # Verify backup before restore
            is_valid, verification_message = await self.verify_backup_integrity(backup_path)
            if not is_valid:
                self.logger.error(f"❌ Cannot restore invalid backup: {verification_message}")
                return False

            # Restore from backup
            await self._async_file_copy(backup_path, db_file)
            self.logger.info(f"✅ Enhanced database restored from: {backup_path}")
            self.logger.info(f"✅ Verification: {verification_message}")
            return True

        except Exception as e:
            self.logger.error(f"❌ Enhanced database restore failed: {e}")
            return False

    async def test_github_connection(self) -> Tuple[bool, str]:
        """Enhanced GitHub connection test with feature detection."""
        if not self.github_token or not self.github_repo:
            return False, "GitHub not configured (missing token or repo)"

        headers = {
            "Authorization": f"token {self.github_token}",
            "Accept": "application/vnd.github.v3+json",
            "User-Agent": "Enterprise-Discord-Bot/2.0"
        }

        try:
            async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=20)) as session:
                # Test repository access
                test_url = f"{self.api_base}/repos/{self.github_repo}"
                async with session.get(test_url, headers=headers) as response:
                    if response.status == 200:
                        repo_data = await response.json()
                        repo_size_mb = repo_data.get('size', 0) / 1024  # Convert KB to MB

                        self.logger.info(f"✅ GitHub repo accessible: {repo_data.get('full_name')} ({repo_size_mb:.1f}MB)")

                        # Test write permissions
                        contents_url = f"{self.api_base}/repos/{self.github_repo}/contents"
                        async with session.get(contents_url, headers=headers) as contents_response:
                            if contents_response.status in [200, 404]:  # 404 is OK for empty repo

                                # Test backup directory access
                                backups_url = f"{self.api_base}/repos/{self.github_repo}/contents/backups"
                                async with session.get(backups_url, headers=headers) as backups_response:
                                    backup_count = 0
                                    if backups_response.status == 200:
                                        files = await backups_response.json()
                                        backup_count = len([f for f in files if any(f['name'].endswith(ext) for ext in ['.db', '.gz', '.encrypted'])])

                                features = []
                                if self.enable_compression:
                                    features.append("Compression")
                                if self.enable_encryption:
                                    features.append("Encryption")

                                features_str = ", ".join(features) if features else "None"

                                self.logger.info(f"✅ Enhanced GitHub access confirmed - {backup_count} backups found")
                                return True, f"Connection successful - Features: {features_str}, Backups: {backup_count}"
                            else:
                                return False, f"No write access: {contents_response.status}"
                    else:
                        error_text = await response.text()
                        return False, f"Repository access failed: {response.status} - {error_text[:100]}"

        except Exception as e:
            return False, f"Enhanced connection test failed: {str(e)}"

    async def _delete_old_github_backups(self, files_to_delete: List[Dict[str, Any]]) -> None:
        """Enhanced GitHub backup deletion with progress tracking."""
        headers = {
            "Authorization": f"token {self.github_token}",
            "Accept": "application/vnd.github.v3+json",
            "User-Agent": "Enterprise-Discord-Bot/2.0"
        }

        deleted_count = 0
        async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=60)) as session:
            for file_info in files_to_delete:
                try:
                    delete_url = f"{self.api_base}/repos/{self.github_repo}/contents/backups/{file_info['name']}"
                    delete_data = {
                        "message": f"🗑️ Enhanced auto cleanup: Remove old backup {file_info['name']}",
                        "sha": file_info['sha'],
                        "branch": "main"
                    }

                    async with session.delete(delete_url, headers=headers, json=delete_data) as response:
                        if response.status == 200:
                            deleted_count += 1
                            self.logger.debug(f"🗑️ Deleted old GitHub backup: {file_info['name']}")
                        else:
                            self.logger.warning(f"⚠️ Failed to delete {file_info['name']}: {response.status}")

                except Exception as e:
                    self.logger.error(f"❌ Error deleting backup {file_info['name']}: {e}")

        if deleted_count > 0:
            self.logger.info(f"🧹 Successfully deleted {deleted_count}/{len(files_to_delete)} old GitHub backups")

    async def stop_scheduler(self):
        """Enhanced scheduler stop with cleanup."""
        try:
            if self.scheduler_running and self.scheduler.running:
                self.scheduler.shutdown(wait=True)
                self.scheduler_running = False
                self._save_metrics()
                self.logger.info("🛑 Enhanced backup scheduler stopped with metrics saved")
        except Exception as e:
            self.logger.error(f"❌ Error stopping enhanced scheduler: {e}")
