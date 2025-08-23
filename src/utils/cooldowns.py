
"""Enhanced cooldown management with rate limiting and user tracking."""

import asyncio
import time
from typing import Dict, Optional, Tuple
from datetime import datetime, timedelta, timezone


class CooldownManager:
    """Enhanced cooldown management for commands."""
    
    def __init__(self):
        self.cooldowns: Dict[str, Dict[int, float]] = {}
        self.rate_limits: Dict[str, Dict[int, list]] = {}
    
    def is_on_cooldown(self, user_id: int, command: str, cooldown_seconds: int) -> Tuple[bool, Optional[float]]:
        """Check if user is on cooldown for a command."""
        if command not in self.cooldowns:
            self.cooldowns[command] = {}
        
        current_time = time.time()
        last_used = self.cooldowns[command].get(user_id, 0)
        
        if current_time - last_used < cooldown_seconds:
            remaining = cooldown_seconds - (current_time - last_used)
            return True, remaining
        
        return False, None
    
    def set_cooldown(self, user_id: int, command: str):
        """Set cooldown for user on command."""
        if command not in self.cooldowns:
            self.cooldowns[command] = {}
        
        self.cooldowns[command][user_id] = time.time()
    
    def reset_cooldown(self, user_id: int, command: str):
        """Reset cooldown for user on command."""
        if command in self.cooldowns and user_id in self.cooldowns[command]:
            del self.cooldowns[command][user_id]
    
    def check_rate_limit(self, user_id: int, command: str, max_uses: int, time_window: int) -> bool:
        """Check if user has exceeded rate limit."""
        if command not in self.rate_limits:
            self.rate_limits[command] = {}
        
        if user_id not in self.rate_limits[command]:
            self.rate_limits[command][user_id] = []
        
        current_time = time.time()
        user_usage = self.rate_limits[command][user_id]
        
        # Remove old entries outside time window
        user_usage[:] = [usage_time for usage_time in user_usage if current_time - usage_time < time_window]
        
        if len(user_usage) >= max_uses:
            return False  # Rate limited
        
        user_usage.append(current_time)
        return True  # Not rate limited


def format_time_remaining(seconds: float) -> str:
    """Format remaining time in a human-readable format."""
    if seconds < 60:
        return f"{int(seconds)}s"
    elif seconds < 3600:
        minutes = int(seconds // 60)
        remaining_seconds = int(seconds % 60)
        return f"{minutes}m {remaining_seconds}s"
    else:
        hours = int(seconds // 3600)
        remaining_minutes = int((seconds % 3600) // 60)
        return f"{hours}h {remaining_minutes}m"


async def validate_cooldown_period(period: int) -> bool:
    """Validate if cooldown period is reasonable."""
    if period < 1:
        return False
    if period > 86400:  # 24 hours max
        return False
    return True


class EnhancedCooldownManager(CooldownManager):
    """Enhanced version with additional features."""
    
    def __init__(self):
        super().__init__()
        self.bypass_users: set = set()
        self.global_cooldowns: Dict[str, float] = {}
    
    def add_bypass_user(self, user_id: int):
        """Add user to cooldown bypass list."""
        self.bypass_users.add(user_id)
    
    def remove_bypass_user(self, user_id: int):
        """Remove user from cooldown bypass list."""
        self.bypass_users.discard(user_id)
    
    def is_on_cooldown(self, user_id: int, command: str, cooldown_seconds: int) -> Tuple[bool, Optional[float]]:
        """Enhanced cooldown check with bypass support."""
        if user_id in self.bypass_users:
            return False, None
        
        return super().is_on_cooldown(user_id, command, cooldown_seconds)
    
    def set_global_cooldown(self, command: str, cooldown_seconds: int):
        """Set global cooldown for a command."""
        self.global_cooldowns[command] = time.time() + cooldown_seconds
    
    def is_globally_on_cooldown(self, command: str) -> Tuple[bool, Optional[float]]:
        """Check if command is on global cooldown."""
        if command not in self.global_cooldowns:
            return False, None
        
        current_time = time.time()
        cooldown_end = self.global_cooldowns[command]
        
        if current_time < cooldown_end:
            remaining = cooldown_end - current_time
            return True, remaining
        
        # Clean up expired global cooldown
        del self.global_cooldowns[command]
        return False, None
