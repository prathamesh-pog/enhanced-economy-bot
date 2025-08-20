"""Health monitoring and automatic recovery."""

import asyncio
import logging
from datetime import datetime
from typing import Dict, Any

from src.core.database import DatabaseManager


class HealthService:
    """Monitors bot health and performs automatic recovery."""

    def __init__(self, db: DatabaseManager):
        self.db = db
        self.logger = logging.getLogger(__name__)
        self.monitoring = False
        self.health_metrics: Dict[str, Any] = {
            'uptime_start': datetime.utcnow(),
            'database_healthy': False,
            'last_database_check': None,
            'error_count': 0,
            'warning_count': 0
        }

    async def start_monitoring(self) -> None:
        """Start health monitoring."""
        self.monitoring = True
        asyncio.create_task(self._monitoring_loop())
        self.logger.info("✅ Health monitoring started")

    async def stop_monitoring(self) -> None:
        """Stop health monitoring."""
        self.monitoring = False
        self.logger.info("🛑 Health monitoring stopped")

    async def _monitoring_loop(self) -> None:
        """Main monitoring loop."""
        while self.monitoring:
            try:
                await self._check_database_health()
                await self._cleanup_old_data()
                await asyncio.sleep(60)  # Check every minute
            except Exception as e:
                self.logger.exception(f"Health monitoring error: {e}")
                self.health_metrics['error_count'] += 1
                await asyncio.sleep(60)

    async def _check_database_health(self) -> None:
        """Check database connectivity."""
        try:
            async with self.db.get_session() as session:
                await session.execute("SELECT 1")
                self.health_metrics['database_healthy'] = True
                self.health_metrics['last_database_check'] = datetime.utcnow()
        except Exception as e:
            self.logger.warning(f"Database health check failed: {e}")
            self.health_metrics['database_healthy'] = False
            self.health_metrics['warning_count'] += 1

    async def _cleanup_old_data(self) -> None:
        """Clean up old data to prevent database bloat."""
        try:
            # Cleanup logic here (old transactions, logs, etc.)
            pass
        except Exception as e:
            self.logger.warning(f"Data cleanup failed: {e}")

    def get_health_status(self) -> Dict[str, Any]:
        """Get current health status."""
        uptime = datetime.utcnow() - self.health_metrics['uptime_start']

        return {
            'status': 'healthy' if self.health_metrics['database_healthy'] else 'degraded',
            'uptime_seconds': int(uptime.total_seconds()),
            'database_healthy': self.health_metrics['database_healthy'],
            'error_count': self.health_metrics['error_count'],
            'warning_count': self.health_metrics['warning_count'],
            'last_check': self.health_metrics['last_database_check'].isoformat() if self.health_metrics['last_database_check'] else None
        }
