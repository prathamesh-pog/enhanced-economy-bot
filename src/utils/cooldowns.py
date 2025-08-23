"""Custom cooldown utilities for commands."""

import time
import asyncio
from collections import defaultdict
from typing import Dict, Optional, Set
from discord.ext import commands


class AdvancedCooldown:
    """Advanced cooldown system with per-user tracking and rate limiting."""

    def __init__(self):
        self.cooldowns: Dict[int, Dict[str, float]] = defaultdict(dict)
        self.command_counts: Dict[int, Dict[str, int]] = defaultdict(lambda: defaultdict(int))
        self.rate_limit_violations: Set[int] = set()

    def is_on_cooldown(self, user_id: int, command: str, cooldown_time: float) -> Optional[float]:
        """Check if user is on cooldown for a command."""
        now = time.time()
        last_used = self.cooldowns[user_id].get(command, 0)

        if now - last_used < cooldown_time:
            return cooldown_time - (now - last_used)

        return None

    def is_rate_limited(self, user_id: int, command: str, max_uses: int = 10, window: int = 60) -> bool:
        """Check if user has exceeded rate limits."""
        if user_id in self.rate_limit_violations:
            return True

        now = time.time()
        window_start = now - window

        # Clean old entries
        user_commands = self.cooldowns[user_id]
        for cmd, timestamp in list(user_commands.items()):
            if timestamp < window_start:
                del user_commands[cmd]
                if cmd in self.command_counts[user_id]:
                    del self.command_counts[user_id][cmd]

        # Check current usage
        recent_uses = sum(1 for timestamp in user_commands.values()
                         if timestamp >= window_start)

        if recent_uses >= max_uses:
            self.rate_limit_violations.add(user_id)
            # Auto-remove after 5 minutes
            asyncio.create_task(self._remove_rate_limit(user_id, 300))
            return True

        return False

    def update_cooldown(self, user_id: int, command: str) -> None:
        """Update the cooldown for a user and command."""
        now = time.time()
        self.cooldowns[user_id][command] = now
        self.command_counts[user_id][command] += 1

    async def _remove_rate_limit(self, user_id: int, delay: int) -> None:
        """Remove rate limit after delay."""
        await asyncio.sleep(delay)
        self.rate_limit_violations.discard(user_id)

    def get_user_stats(self, user_id: int) -> Dict[str, int]:
        """Get command usage stats for a user."""
        return dict(self.command_counts[user_id])


class SmartCooldownCheck:
    """Smart cooldown that adapts based on user behavior."""

    def __init__(self, base_cooldown: float = 5.0, max_cooldown: float = 30.0):
        self.base_cooldown = base_cooldown
        self.max_cooldown = max_cooldown
        self.violation_counts: Dict[int, int] = defaultdict(int)

    def get_cooldown(self, user_id: int) -> float:
        """Get adaptive cooldown based on user violations."""
        violations = self.violation_counts[user_id]
        multiplier = min(2 ** violations, self.max_cooldown / self.base_cooldown)
        return min(self.base_cooldown * multiplier, self.max_cooldown)

    def record_violation(self, user_id: int) -> None:
        """Record a cooldown violation."""
        self.violation_counts[user_id] += 1

    def reset_violations(self, user_id: int) -> None:
        """Reset violations for good behavior."""
        self.violation_counts[user_id] = max(0, self.violation_counts[user_id] - 1)


# Global cooldown managers
cooldown_manager = AdvancedCooldown()
smart_cooldown = SmartCooldownCheck()