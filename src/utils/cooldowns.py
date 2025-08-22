"""Cooldown management utilities."""

import time
from collections import defaultdict
from typing import Dict, Tuple


class CooldownManager:
    """Manages command cooldowns."""

    def __init__(self):
        self.cooldowns: Dict[str, Dict[str, float]] = defaultdict(
            lambda: defaultdict(float))
        self.cooldown_times = {
            'daily': 86400,  # 24 hours
            'coinflip': 60,  # 1 minute
            'exchange': 10,  # 10 seconds
            'shop': 5,  # 5 seconds
            'buy': 30,  # 30 seconds
        }

    def check_cooldown(self, user_id: int,
                       command_name: str) -> Tuple[bool, float]:
        """Check if user can use command."""
        if command_name not in self.cooldown_times:
            return True, 0

        now = time.time()
        last_used = self.cooldowns[str(user_id)][command_name]
        cooldown = self.cooldown_times[command_name]

        if now - last_used < cooldown:
            remaining = cooldown - (now - last_used)
            return False, remaining

        self.cooldowns[str(user_id)][command_name] = now
        return True, 0

    def cleanup_old_cooldowns(self) -> None:
        """Clean up expired cooldowns."""
        now = time.time()
        for user_id in list(self.cooldowns.keys()):
            user_commands = self.cooldowns[user_id]
            for command in list(user_commands.keys()):
                if now - user_commands[command] > 86400:  # 24 hours
                    del user_commands[command]
            if not user_commands:
                del self.cooldowns[user_id]
