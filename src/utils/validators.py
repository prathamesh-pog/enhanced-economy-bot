"""Input validation utilities."""

import re
from typing import Optional, Tuple, Union
import discord


def validate_amount(amount: int, min_val: int = 1, max_val: int = 1000000) -> Tuple[bool, Optional[str]]:
    """Validate monetary amounts."""
    if not isinstance(amount, int):
        return False, "Amount must be a valid number"
    if amount < min_val:
        return False, f"Amount must be at least {min_val:,}"
    if amount > max_val:
        return False, f"Amount cannot exceed {max_val:,}"
    return True, None


def validate_spirit_points(amount: int) -> Tuple[bool, Optional[str]]:
    """Validate spirit point amounts."""
    return validate_amount(amount, min_val=1, max_val=10000)


def validate_member_target(member: discord.Member, allow_bots: bool = False) -> Tuple[bool, Optional[str]]:
    """Validate if a member can be targeted for operations."""
    if member.bot and not allow_bots:
        return False, "Cannot target bot users"
    return True, None


def validate_nickname(nickname: str) -> Tuple[bool, Optional[str]]:
    """Validate Discord nicknames."""
    if len(nickname) > 32:
        return False, "Nickname too long (max 32 characters)"
    if len(nickname) < 1:
        return False, "Nickname cannot be empty"

    # Check for problematic characters
    problematic = ['@', '#', ':', '```', '\n', '\r']
    if any(char in nickname for char in problematic):
        return False, "Nickname contains invalid characters"

    # Check for excessive whitespace
    if nickname.strip() != nickname or '  ' in nickname:
        return False, "Nickname has invalid whitespace"

    return True, None


def validate_reason(reason: str, max_length: int = 200) -> Tuple[bool, Optional[str]]:
    """Validate reason strings for admin actions."""
    if len(reason) > max_length:
        return False, f"Reason too long (max {max_length} characters)"
    if not reason.strip():
        return False, "Reason cannot be empty"
    return True, None


def sanitize_input(text: str) -> str:
    """Sanitize user input to prevent injection."""
    if not isinstance(text, str):
        text = str(text)

    # Remove potential markdown/code injection
    text = text.replace('```', '').replace('`', '')
    text = text.replace('@everyone', '@\u200beveryone')
    text = text.replace('@here', '@\u200bhere')

    # Remove zero-width characters and other invisible chars
    text = re.sub(r'[\u200b-\u200d\ufeff]', '', text)

    return text[:500].strip()  # Limit length and trim


def validate_bet_amount(amount: int, user_balance: int) -> Tuple[bool, Optional[str]]:
    """Validate betting amounts against user balance."""
    is_valid, error = validate_amount(amount, min_val=10, max_val=100000)
    if not is_valid:
        return False, error

    if amount > user_balance:
        return False, f"Insufficient balance. You have {user_balance:,} SS"

    return True, None