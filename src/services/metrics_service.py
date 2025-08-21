"""Metrics collection and monitoring service."""

import asyncio
import time
from collections import defaultdict, deque
from datetime import datetime, timezone
from typing import Dict, Any, Optional
import logging


class MetricsService:
    """Service for collecting and managing bot metrics."""

    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.metrics: Dict[str, Any] = {
            'commands_executed': defaultdict(int),
            'errors': defaultdict(int),
            'api_calls': deque(maxlen=1000),
            'uptime_start': time.time(),
            'guilds': 0,
            'users': 0,
            'circuit_breaker_trips': 0,
            'database_operations': defaultdict(int)
        }
        self._monitoring = False
        self.monitor_task: Optional[asyncio.Task] = None

    async def start_collection(self) -> None:
        """Start metrics collection."""
        self._monitoring = True
        self.monitor_task = asyncio.create_task(self._monitoring_loop())
        self.logger.info("✅ Metrics collection started")

    async def stop_collection(self) -> None:
        """Stop metrics collection."""
        self._monitoring = False
        if self.monitor_task:
            self.monitor_task.cancel()
        self.logger.info("🛑 Metrics collection stopped")

    async def _monitoring_loop(self) -> None:
        """Background monitoring loop."""
        while self._monitoring:
            try:
                await self._cleanup_old_metrics()
                await asyncio.sleep(60)  # Cleanup every minute
            except Exception as e:
                self.logger.error(f"❌ Metrics monitoring error: {e}")
                await asyncio.sleep(60)

    async def _cleanup_old_metrics(self) -> None:
        """Clean up old metric data."""
        # Clean API calls older than 1 hour
        now = time.time()
        while self.metrics['api_calls'] and now - self.metrics['api_calls'][0] > 3600:
            self.metrics['api_calls'].popleft()

    async def record_command(self, command_name: str) -> None:
        """Record command execution."""
        self.metrics['commands_executed'][command_name] += 1

    async def increment_error_counter(self, error_type: str) -> None:
        """Increment error counter."""
        self.metrics['errors'][error_type] += 1

    async def record_api_call(self) -> None:
        """Record API call timestamp."""
        self.metrics['api_calls'].append(time.time())

    async def update_connection_metrics(self, guilds: int, users: int) -> None:
        """Update connection metrics."""
        self.metrics['guilds'] = guilds
        self.metrics['users'] = users

    async def record_circuit_breaker_trip(self) -> None:
        """Record circuit breaker trip."""
        self.metrics['circuit_breaker_trips'] += 1

    async def record_database_operation(self, operation: str) -> None:
        """Record database operation."""
        self.metrics['database_operations'][operation] += 1

    async def get_current_metrics(self) -> Dict[str, Any]:
        """Get current metrics snapshot."""
        now = time.time()
        uptime = now - self.metrics['uptime_start']

        # Calculate API rate
        api_calls_last_minute = sum(
            1 for call_time in self.metrics['api_calls']
            if now - call_time <= 60
        )

        return {
            'uptime_hours': uptime / 3600,
            'guilds': self.metrics['guilds'],
            'users': self.metrics['users'],
            'commands_total': sum(self.metrics['commands_executed'].values()),
            'errors_total': sum(self.metrics['errors'].values()),
            'api_calls_per_minute': api_calls_last_minute,
            'circuit_breaker_trips': self.metrics['circuit_breaker_trips'],
            'most_used_commands': dict(
                sorted(self.metrics['commands_executed'].items(), 
                      key=lambda x: x[1], reverse=True)[:10]
            ),
            'error_breakdown': dict(self.metrics['errors']),
            'database_operations': dict(self.metrics['database_operations'])
        }
