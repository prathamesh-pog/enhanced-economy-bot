"""Complete Enhanced Metrics service with Discord rate limit compliance."""

import asyncio
import time
from collections import defaultdict, deque
from datetime import datetime, timezone
from typing import Dict, Any, Optional, NamedTuple, Tuple
import logging
import psutil


class RateLimitInfo(NamedTuple):
    """Rate limit information from Discord API responses."""
    remaining: int
    reset_after: float
    limit: int
    scope: str  # global, user, shared


class EnhancedMetricsService:
    """Complete service for Discord API rate limit compliance and comprehensive monitoring."""

    def __init__(self):
        self.logger = logging.getLogger(__name__)

        # Per-second API call tracking for Discord's 50/sec limit
        self.api_calls_per_second = deque(maxlen=60)  # Track last 60 seconds

        # Rate limit tracking
        self.rate_limit_info: Dict[str, RateLimitInfo] = {}
        self.rate_limit_violations = 0
        self.last_rate_limit_time: Optional[float] = None

        # Route-specific tracking
        self.route_calls = defaultdict(lambda: deque(maxlen=100))
        self.route_rate_limits = {}

        # Traditional metrics
        self.metrics = {
            'commands_executed': defaultdict(int),
            'errors': defaultdict(int),
            'uptime_start': time.time(),
            'guilds': 0,
            'users': 0,
            'circuit_breaker_trips': 0,
            'database_operations': defaultdict(int)
        }

        # Performance metrics
        self.performance_metrics = {
            'memory_usage_mb': deque(maxlen=60),  # Last 60 readings
            'cpu_usage_percent': deque(maxlen=60),
            'response_times': deque(maxlen=1000),  # Command response times
            'concurrent_commands': 0,
            'peak_concurrent_commands': 0
        }

        # Error tracking with categorization
        self.error_tracking = {
            'by_type': defaultdict(int),
            'by_command': defaultdict(int),
            'recent_errors': deque(maxlen=100),  # Store recent error details
            'error_rate_per_minute': deque(maxlen=60)
        }

        # WebSocket metrics
        self.websocket_metrics = {
            'heartbeat_latency': deque(maxlen=60),
            'reconnections': 0,
            'last_reconnect': None,
            'messages_sent': 0,
            'messages_received': 0
        }

        # User interaction metrics
        self.interaction_metrics = {
            'unique_users_today': set(),
            'unique_users_hour': set(),
            'commands_per_guild': defaultdict(int),
            'popular_commands_today': defaultdict(int)
        }

        # Monitoring and cleanup
        self._monitoring = False
        self.monitor_task: Optional[asyncio.Task] = None
        self.cleanup_task: Optional[asyncio.Task] = None

    async def start_collection(self) -> None:
        """Start comprehensive metrics collection."""
        self._monitoring = True
        self.monitor_task = asyncio.create_task(self._monitoring_loop())
        self.cleanup_task = asyncio.create_task(self._cleanup_loop())
        self.logger.info("✅ Enhanced metrics collection started")

    async def stop_collection(self) -> None:
        """Stop metrics collection."""
        self._monitoring = False

        if self.monitor_task:
            self.monitor_task.cancel()
            try:
                await self.monitor_task
            except asyncio.CancelledError:
                pass

        if self.cleanup_task:
            self.cleanup_task.cancel()
            try:
                await self.cleanup_task
            except asyncio.CancelledError:
                pass

        self.logger.info("🛑 Enhanced metrics collection stopped")

    async def _monitoring_loop(self) -> None:
        """Background monitoring loop for system metrics."""
        while self._monitoring:
            try:
                await self._collect_performance_metrics()
                await self._collect_websocket_metrics()
                await asyncio.sleep(10)  # Collect every 10 seconds
            except Exception as e:
                self.logger.error(f"❌ Metrics monitoring error: {e}")
                await asyncio.sleep(10)

    async def _cleanup_loop(self) -> None:
        """Periodic cleanup of old metrics data."""
        while self._monitoring:
            try:
                await self._cleanup_old_metrics()
                await asyncio.sleep(300)  # Cleanup every 5 minutes
            except Exception as e:
                self.logger.error(f"❌ Metrics cleanup error: {e}")
                await asyncio.sleep(300)

    async def _collect_performance_metrics(self) -> None:
        """Collect system performance metrics."""
        try:
            process = psutil.Process()

            # Memory usage
            memory_mb = process.memory_info().rss / 1024 / 1024
            self.performance_metrics['memory_usage_mb'].append(memory_mb)

            # CPU usage
            cpu_percent = process.cpu_percent()
            self.performance_metrics['cpu_usage_percent'].append(cpu_percent)

        except Exception as e:
            self.logger.warning(f"Performance metrics collection failed: {e}")

    async def _collect_websocket_metrics(self) -> None:
        """Collect WebSocket connection metrics (implement based on your bot)."""
        # This would be implemented based on your specific bot instance
        # For now, it's a placeholder
        pass

    async def _cleanup_old_metrics(self) -> None:
        """Clean up old metric data to prevent memory bloat."""
        now = time.time()

        # Clean API calls older than 1 hour
        while (self.api_calls_per_second
               and now - self.api_calls_per_second[0] > 3600):
            self.api_calls_per_second.popleft()

        # Clean old route calls
        for route_calls in self.route_calls.values():
            while route_calls and now - list(route_calls)[0] > 3600:
                route_calls.popleft()

        # Reset daily metrics if it's a new day
        current_day = datetime.now(timezone.utc).date()
        if not hasattr(
                self,
                '_last_reset_day') or self._last_reset_day != current_day:
            self.interaction_metrics['unique_users_today'].clear()
            self.interaction_metrics['popular_commands_today'].clear()
            self._last_reset_day = current_day

        # Reset hourly metrics
        current_hour = datetime.now(timezone.utc).hour
        if not hasattr(
                self,
                '_last_reset_hour') or self._last_reset_hour != current_hour:
            self.interaction_metrics['unique_users_hour'].clear()
            self._last_reset_hour = current_hour

    # EXISTING METHODS (Rate Limit Management)
    async def record_api_call(
            self,
            route: Optional[str] = None,
            rate_limit_headers: Optional[Dict[str, str]] = None) -> None:
        """Record API call with rate limit header tracking."""
        now = time.time()

        # Record per-second tracking
        self.api_calls_per_second.append(now)

        # Track route-specific calls
        if route:
            self.route_calls[route].append(now)

        # Process rate limit headers from Discord API response
        if rate_limit_headers:
            await self._process_rate_limit_headers(route or 'global',
                                                   rate_limit_headers)

    async def _process_rate_limit_headers(self, route: str,
                                          headers: Dict[str, str]) -> None:
        """Process Discord API rate limit headers."""
        try:
            remaining = int(headers.get('x-ratelimit-remaining', 0))
            reset_after = float(headers.get('x-ratelimit-reset-after', 0))
            limit = int(headers.get('x-ratelimit-limit', 50))
            scope = headers.get('x-ratelimit-scope', 'unknown')

            self.rate_limit_info[route] = RateLimitInfo(
                remaining=remaining,
                reset_after=reset_after,
                limit=limit,
                scope=scope)

            # Log warning if approaching limit
            if remaining < limit * 0.1:  # Less than 10% remaining
                self.logger.warning(
                    f"⚠️ Rate limit warning for {route}: {remaining}/{limit} remaining"
                )

        except (ValueError, TypeError) as e:
            self.logger.error(f"❌ Error processing rate limit headers: {e}")

    async def record_rate_limit_hit(self, route: str,
                                    retry_after: float) -> None:
        """Record when a rate limit is hit (HTTP 429)."""
        self.rate_limit_violations += 1
        self.last_rate_limit_time = time.time()

        self.logger.warning(
            f"🚨 Rate limit hit on {route}: retry after {retry_after}s")

    def get_current_requests_per_second(self) -> float:
        """Get current requests per second for Discord's 50/sec limit."""
        now = time.time()
        recent_calls = sum(1 for call_time in self.api_calls_per_second
                           if now - call_time <= 1.0)
        return float(recent_calls)

    def can_make_request(self,
                         route: Optional[str] = None) -> Tuple[bool, str]:
        """Check if it's safe to make an API request."""
        now = time.time()

        # Check global rate limit (50/sec)
        current_rps = self.get_current_requests_per_second()
        if current_rps >= 45:  # Stay under limit with buffer
            return False, f"Global rate limit: {current_rps}/50 requests per second"

        # Check route-specific rate limits
        if route and route in self.rate_limit_info:
            rate_info = self.rate_limit_info[route]
            if rate_info.remaining <= 0:
                return False, f"Route rate limit: {route} has 0 remaining requests"

        # Check if we recently hit a rate limit
        if self.last_rate_limit_time and (now - self.last_rate_limit_time) < 5:
            return False, "Recent rate limit hit, cooling down"

        return True, "OK to proceed"

    # NEW ENHANCED METHODS
    async def record_command_execution(
            self,
            command_name: str,
            user_id: int,
            guild_id: Optional[int] = None,
            response_time: Optional[float] = None) -> None:
        """Record comprehensive command execution data."""
        # Existing command recording
        self.metrics['commands_executed'][command_name] += 1

        # User interaction tracking
        self.interaction_metrics['unique_users_today'].add(user_id)
        self.interaction_metrics['unique_users_hour'].add(user_id)
        self.interaction_metrics['popular_commands_today'][command_name] += 1

        # Guild-specific tracking
        if guild_id:
            self.interaction_metrics['commands_per_guild'][guild_id] += 1

        # Response time tracking
        if response_time:
            self.performance_metrics['response_times'].append(response_time)

    async def record_command_start(self) -> None:
        """Record when a command starts executing."""
        self.performance_metrics['concurrent_commands'] += 1
        self.performance_metrics['peak_concurrent_commands'] = max(
            self.performance_metrics['peak_concurrent_commands'],
            self.performance_metrics['concurrent_commands'])

    async def record_command_end(self) -> None:
        """Record when a command finishes executing."""
        self.performance_metrics['concurrent_commands'] = max(
            0, self.performance_metrics['concurrent_commands'] - 1)

    async def record_error(self,
                           error_type: str,
                           command_name: Optional[str] = None,
                           error_details: Optional[str] = None) -> None:
        """Record detailed error information."""
        now = time.time()

        # Traditional error counting
        self.metrics['errors'][error_type] += 1

        # Enhanced error tracking
        self.error_tracking['by_type'][error_type] += 1
        if command_name:
            self.error_tracking['by_command'][command_name] += 1

        # Store recent error details
        error_record = {
            'timestamp': now,
            'type': error_type,
            'command': command_name,
            'details': error_details
        }
        self.error_tracking['recent_errors'].append(error_record)

        # Error rate tracking
        current_minute = int(now // 60)
        if (not hasattr(self, '_last_error_minute')
                or self._last_error_minute != current_minute):
            self.error_tracking['error_rate_per_minute'].append(0)
            self._last_error_minute = current_minute

        if self.error_tracking['error_rate_per_minute']:
            self.error_tracking['error_rate_per_minute'][-1] += 1

    async def update_connection_metrics(
            self,
            guilds: int,
            users: int,
            heartbeat_latency: Optional[float] = None) -> None:
        """Update connection and WebSocket metrics."""
        self.metrics['guilds'] = guilds
        self.metrics['users'] = users

        if heartbeat_latency is not None:
            self.websocket_metrics['heartbeat_latency'].append(
                heartbeat_latency)

    async def record_websocket_event(self, event_type: str) -> None:
        """Record WebSocket events."""
        if event_type == 'reconnect':
            self.websocket_metrics['reconnections'] += 1
            self.websocket_metrics['last_reconnect'] = time.time()
        elif event_type == 'message_sent':
            self.websocket_metrics['messages_sent'] += 1
        elif event_type == 'message_received':
            self.websocket_metrics['messages_received'] += 1

    async def get_complete_metrics(self) -> Dict[str, Any]:
        """Get comprehensive metrics including all tracked data."""
        now = time.time()
        uptime = now - self.metrics['uptime_start']

        # Rate limit metrics
        current_rps = self.get_current_requests_per_second()
        recent_calls = sum(1 for call_time in self.api_calls_per_second
                           if now - call_time <= 60)

        # Performance calculations
        avg_memory = (sum(self.performance_metrics['memory_usage_mb']) /
                      len(self.performance_metrics['memory_usage_mb'])
                      if self.performance_metrics['memory_usage_mb'] else 0)

        avg_cpu = (sum(self.performance_metrics['cpu_usage_percent']) /
                   len(self.performance_metrics['cpu_usage_percent'])
                   if self.performance_metrics['cpu_usage_percent'] else 0)

        avg_response_time = (sum(self.performance_metrics['response_times']) /
                             len(self.performance_metrics['response_times']) if
                             self.performance_metrics['response_times'] else 0)

        return {
            # Basic metrics
            'uptime_hours':
            uptime / 3600,
            'uptime_days':
            uptime / 86400,
            'guilds':
            self.metrics['guilds'],
            'users':
            self.metrics['users'],

            # Command metrics
            'commands_total':
            sum(self.metrics['commands_executed'].values()),
            'unique_users_today':
            len(self.interaction_metrics['unique_users_today']),
            'unique_users_hour':
            len(self.interaction_metrics['unique_users_hour']),
            'most_popular_commands':
            dict(
                sorted(
                    self.interaction_metrics['popular_commands_today'].items(),
                    key=lambda x: x[1],
                    reverse=True)[:10]),

            # Performance metrics
            'average_memory_mb':
            round(avg_memory, 2),
            'average_cpu_percent':
            round(avg_cpu, 2),
            'average_response_time_ms':
            round(avg_response_time * 1000, 2),
            'concurrent_commands':
            self.performance_metrics['concurrent_commands'],
            'peak_concurrent_commands':
            self.performance_metrics['peak_concurrent_commands'],

            # Error metrics
            'errors_total':
            sum(self.metrics['errors'].values()),
            'error_rate_last_hour':
            sum(list(self.error_tracking['error_rate_per_minute'])[-60:]),
            'most_common_errors':
            dict(
                sorted(self.error_tracking['by_type'].items(),
                       key=lambda x: x[1],
                       reverse=True)[:5]),

            # Rate limit metrics
            'current_requests_per_second':
            current_rps,
            'current_requests_per_minute':
            recent_calls,
            'rate_limit_violations':
            self.rate_limit_violations,
            'can_make_request':
            self.can_make_request(),
            'requests_under_global_limit':
            current_rps < 45,

            # WebSocket metrics
            'websocket_reconnections':
            self.websocket_metrics['reconnections'],
            'average_heartbeat_latency':
            (sum(self.websocket_metrics['heartbeat_latency']) /
             len(self.websocket_metrics['heartbeat_latency'])
             if self.websocket_metrics['heartbeat_latency'] else 0),

            # Health indicators
            'healthy_rate_limit_status':
            self.rate_limit_violations == 0,
            'healthy_error_rate':
            sum(list(self.error_tracking['error_rate_per_minute'])[-10:]) < 10,
            'healthy_response_time':
            avg_response_time < 2.0  # Less than 2 seconds average
        }

    # Keep your existing methods
    async def record_command(self, command_name: str) -> None:
        """Legacy method for backward compatibility."""
        await self.record_command_execution(command_name, 0)  # Default user_id

    async def record_database_operation(self, operation: str) -> None:
        """Record database operation."""
        self.metrics['database_operations'][operation] += 1
