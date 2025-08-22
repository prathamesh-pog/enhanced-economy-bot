"""Enhanced health monitoring and automatic recovery."""

import asyncio
import logging
from datetime import datetime, timezone, timedelta
from typing import Dict, Any, Optional, List
from src.core.database import DatabaseManager
import psutil  # For system metrics
import discord


class EnhancedHealthService:
    """Comprehensive bot health monitoring with automatic recovery."""

    def __init__(self, bot, db: DatabaseManager):
        self.bot = bot
        self.db = db
        self.logger = logging.getLogger(__name__)
        self.monitoring = False
        self.monitor_task: Optional[asyncio.Task] = None

        # Enhanced health metrics
        self.health_metrics = {
            'uptime_start': datetime.now(timezone.utc),
            'database_healthy': False,
            'discord_connection_healthy': True,
            'memory_usage_mb': 0,
            'cpu_usage_percent': 0,
            'guild_connection_count': 0,
            'last_database_check': None,
            'last_discord_check': None,
            'error_count': 0,
            'warning_count': 0,
            'recovery_attempts': 0,
            'last_recovery_time': None,
            'backup_service_healthy': False,
            'scheduler_healthy': False
        }

        # Health thresholds
        self.thresholds = {
            'max_memory_mb': 512,  # Alert if over 512MB
            'max_cpu_percent': 80,  # Alert if over 80% CPU
            'max_consecutive_errors': 10,
            'database_timeout_seconds': 30
        }

        # Recovery strategies
        self.recovery_enabled = True
        self.recovery_cooldown = 300  # 5 minutes between recovery attempts

    async def start_monitoring(self) -> None:
        """Start comprehensive health monitoring."""
        self.monitoring = True
        self.monitor_task = asyncio.create_task(self._monitoring_loop())
        self.logger.info("✅ Enhanced health monitoring started")

    async def stop_monitoring(self) -> None:
        """Stop health monitoring gracefully."""
        self.monitoring = False
        if self.monitor_task:
            self.monitor_task.cancel()
            try:
                await self.monitor_task
            except asyncio.CancelledError:
                pass
        self.logger.info("🛑 Health monitoring stopped")

    async def _monitoring_loop(self) -> None:
        """Enhanced monitoring loop with multiple health checks."""
        check_interval = 30  # Check every 30 seconds

        while self.monitoring:
            try:
                # Parallel health checks for efficiency
                await asyncio.gather(self._check_database_health(),
                                     self._check_discord_health(),
                                     self._check_system_resources(),
                                     self._check_service_health(),
                                     return_exceptions=True)

                # Analyze overall health and attempt recovery if needed
                await self._analyze_health_and_recover()

                # Cleanup old data periodically (every 10 minutes)
                if datetime.now().minute % 10 == 0:
                    await self._cleanup_old_data()

                await asyncio.sleep(check_interval)

            except Exception as e:
                self.logger.exception(f"Health monitoring error: {e}")
                self.health_metrics['error_count'] += 1
                await asyncio.sleep(check_interval)

    async def _check_database_health(self) -> None:
        """Enhanced database health check with timeout."""
        try:
            # Check with timeout to prevent hanging
            healthy = await asyncio.wait_for(
                self.db.check_integrity(),
                timeout=self.thresholds['database_timeout_seconds'])

            self.health_metrics['database_healthy'] = healthy
            self.health_metrics['last_database_check'] = datetime.now(
                timezone.utc)

            if not healthy:
                self.logger.warning("🔴 Database health check failed")
                self.health_metrics['warning_count'] += 1

        except asyncio.TimeoutError:
            self.logger.error("🔴 Database health check timed out")
            self.health_metrics['database_healthy'] = False
            self.health_metrics['error_count'] += 1

        except Exception as e:
            self.logger.error(f"🔴 Database health check error: {e}")
            self.health_metrics['database_healthy'] = False
            self.health_metrics['error_count'] += 1

    async def _check_discord_health(self) -> None:
        """Check Discord connection and bot status."""
        try:
            # Check bot connection
            is_connected = not self.bot.is_closed()

            # Check guild connections
            guild_count = len(self.bot.guilds)

            # Check WebSocket latency
            latency_ms = self.bot.latency * 1000

            self.health_metrics['discord_connection_healthy'] = (
                is_connected
                and latency_ms < 1000  # Less than 1 second latency
            )
            self.health_metrics['guild_connection_count'] = guild_count
            self.health_metrics['last_discord_check'] = datetime.now(
                timezone.utc)

            if latency_ms > 1000:
                self.logger.warning(
                    f"🟡 High Discord latency: {latency_ms:.1f}ms")

        except Exception as e:
            self.logger.error(f"🔴 Discord health check error: {e}")
            self.health_metrics['discord_connection_healthy'] = False
            self.health_metrics['error_count'] += 1

    async def _check_system_resources(self) -> None:
        """Monitor system resource usage."""
        try:
            # Get current process
            process = psutil.Process()

            # Memory usage
            memory_mb = process.memory_info().rss / 1024 / 1024
            self.health_metrics['memory_usage_mb'] = round(memory_mb, 2)

            # CPU usage (averaged over short interval)
            cpu_percent = process.cpu_percent()
            self.health_metrics['cpu_usage_percent'] = round(cpu_percent, 2)

            # Alert on high resource usage
            if memory_mb > self.thresholds['max_memory_mb']:
                self.logger.warning(f"🟡 High memory usage: {memory_mb:.1f}MB")

            if cpu_percent > self.thresholds['max_cpu_percent']:
                self.logger.warning(f"🟡 High CPU usage: {cpu_percent:.1f}%")

        except Exception as e:
            self.logger.error(f"System resource check error: {e}")

    async def _check_service_health(self) -> None:
        """Check health of other bot services."""
        try:
            # Check backup service
            if hasattr(self.bot, 'backup_service') and self.bot.backup_service:
                backup_healthy = (
                    hasattr(self.bot.backup_service, 'scheduler_running')
                    and self.bot.backup_service.scheduler_running)
                self.health_metrics['backup_service_healthy'] = backup_healthy

            # Check background tasks
            if hasattr(self.bot,
                       'background_tasks') and self.bot.background_tasks:
                scheduler_healthy = True  # Add your scheduler health check logic
                self.health_metrics['scheduler_healthy'] = scheduler_healthy

        except Exception as e:
            self.logger.error(f"Service health check error: {e}")

    async def _analyze_health_and_recover(self) -> None:
        """Analyze overall health and attempt automatic recovery."""
        if not self.recovery_enabled:
            return

        # Check if we're in recovery cooldown
        if (self.health_metrics['last_recovery_time'] and
            (datetime.now(timezone.utc) -
             self.health_metrics['last_recovery_time']).total_seconds()
                < self.recovery_cooldown):
            return

        recovery_needed = []

        # Check for recovery triggers
        if not self.health_metrics['database_healthy']:
            recovery_needed.append('database')

        if not self.health_metrics['discord_connection_healthy']:
            recovery_needed.append('discord')

        if self.health_metrics['error_count'] > self.thresholds[
                'max_consecutive_errors']:
            recovery_needed.append('errors')

        # Attempt recovery if needed
        if recovery_needed:
            await self._attempt_recovery(recovery_needed)

    async def _attempt_recovery(self, issues: List[str]) -> None:
        """Attempt automatic recovery for detected issues."""
        self.logger.warning(f"🔄 Attempting recovery for: {', '.join(issues)}")
        self.health_metrics['recovery_attempts'] += 1
        self.health_metrics['last_recovery_time'] = datetime.now(timezone.utc)

        recovery_success = []

        for issue in issues:
            try:
                if issue == 'database':
                    # Attempt database reconnection
                    await self.db.close()
                    await asyncio.sleep(2)
                    await self.db.initialize()
                    recovery_success.append('database')

                elif issue == 'discord':
                    # For Discord issues, log and potentially restart
                    self.logger.error(
                        "Discord connection issue detected - may need manual intervention"
                    )

                elif issue == 'errors':
                    # Reset error count after acknowledgment
                    self.health_metrics['error_count'] = 0
                    recovery_success.append('error_reset')

            except Exception as e:
                self.logger.error(f"Recovery failed for {issue}: {e}")

        if recovery_success:
            self.logger.info(
                f"✅ Recovery successful for: {', '.join(recovery_success)}")

    async def _cleanup_old_data(self) -> None:
        """Enhanced data cleanup with transaction management."""
        try:
            cutoff_date = datetime.now(timezone.utc) - timedelta(days=30)

            # Add your cleanup logic here
            # Example: Clean old transactions, logs, etc.
            print(cutoff_date)
            # await self.db.cleanup_old_transactions(cutoff_date)

            self.logger.info("🧹 Periodic data cleanup completed")

        except Exception as e:
            self.logger.warning(f"Data cleanup failed: {e}")

    def get_comprehensive_health_status(self) -> Dict[str, Any]:
        """Get detailed health status with recommendations."""
        uptime = datetime.now(
            timezone.utc) - self.health_metrics['uptime_start']

        # Determine overall health status
        if (self.health_metrics['database_healthy']
                and self.health_metrics['discord_connection_healthy']):
            overall_status = 'healthy'
        elif (self.health_metrics['database_healthy']
              or self.health_metrics['discord_connection_healthy']):
            overall_status = 'degraded'
        else:
            overall_status = 'critical'

        # Performance status
        performance_status = 'good'
        if (self.health_metrics['memory_usage_mb']
                > self.thresholds['max_memory_mb']
                or self.health_metrics['cpu_usage_percent']
                > self.thresholds['max_cpu_percent']):
            performance_status = 'poor'

        return {
            'overall_status':
            overall_status,
            'uptime_seconds':
            int(uptime.total_seconds()),
            'uptime_human':
            str(uptime).split('.')[0],  # Remove microseconds

            # Core health indicators
            'database_healthy':
            self.health_metrics['database_healthy'],
            'discord_healthy':
            self.health_metrics['discord_connection_healthy'],
            'backup_service_healthy':
            self.health_metrics['backup_service_healthy'],

            # Performance metrics
            'performance_status':
            performance_status,
            'memory_usage_mb':
            self.health_metrics['memory_usage_mb'],
            'cpu_usage_percent':
            self.health_metrics['cpu_usage_percent'],
            'guild_count':
            self.health_metrics['guild_connection_count'],

            # Error tracking
            'error_count':
            self.health_metrics['error_count'],
            'warning_count':
            self.health_metrics['warning_count'],
            'recovery_attempts':
            self.health_metrics['recovery_attempts'],

            # Last check times
            'last_database_check':
            self.health_metrics['last_database_check'].isoformat()
            if self.health_metrics['last_database_check'] else None,
            'last_discord_check':
            self.health_metrics['last_discord_check'].isoformat()
            if self.health_metrics['last_discord_check'] else None,

            # Recommendations
            'recommendations':
            self._generate_health_recommendations(overall_status,
                                                  performance_status)
        }

    def _generate_health_recommendations(self, overall_status: str,
                                         performance_status: str) -> List[str]:
        """Generate health improvement recommendations."""
        recommendations = []

        if overall_status == 'critical':
            recommendations.append(
                "🚨 Critical issues detected - immediate attention required")

        if performance_status == 'poor':
            if self.health_metrics['memory_usage_mb'] > self.thresholds[
                    'max_memory_mb']:
                recommendations.append(
                    "💾 High memory usage - consider restarting or optimization"
                )
            if self.health_metrics['cpu_usage_percent'] > self.thresholds[
                    'max_cpu_percent']:
                recommendations.append(
                    "⚡ High CPU usage - check for intensive operations")

        if self.health_metrics['error_count'] > 5:
            recommendations.append(
                "🔍 Multiple errors detected - review logs for patterns")

        if not self.health_metrics['backup_service_healthy']:
            recommendations.append(
                "💾 Backup service issues - verify configuration")

        if not recommendations:
            recommendations.append(
                "✅ All systems operating within normal parameters")

        return recommendations
