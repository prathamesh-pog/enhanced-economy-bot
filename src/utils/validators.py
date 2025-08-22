"""Input validation utilities."""

from typing import Optional, Union, Tuple


def validate_amount(amount_str: str,
                    max_amount: Optional[int] = None) -> Optional[int]:
    """Validate and convert amount string to integer."""
    if not isinstance(amount_str, str):
        return None

    amount_str = amount_str.strip().lower()

    if amount_str == "all":
        return max_amount if max_amount is not None else 0

    try:
        amount = int(amount_str.replace(',', ''))
        if amount <= 0:
            return None
        if max_amount is not None and amount > max_amount:
            return None
        return amount
    except ValueError:
        return None


def validate_discord_input(
        text: str,
        max_length: int = 2000,
        allow_mentions: bool = False) -> Tuple[bool, Optional[str]]:
    """Validate Discord input for safety."""
    if not isinstance(text, str):
        return False, "Input must be text"

    if len(text) > max_length:
        return False, f"Text too long (max {max_length} characters)"

    if not allow_mentions and ("@" in text or "<@" in text):
        return False, "Mentions not allowed"

    # Check for potentially harmful content
    harmful_patterns = [
        "discord.gg/",
        "discordapp.com/invite/",  # Invite links
        "http://",
        "https://",  # URLs (if not allowed)
    ]

    if not allow_mentions:  # If we're being strict about mentions, also check URLs
        text_lower = text.lower()
        if any(pattern in text_lower for pattern in harmful_patterns):
            return False, "URLs or invites not allowed"

    return True, None
