"""Custom exceptions for the enterprise bot."""


class BotError(Exception):
    """Base exception class for bot errors."""
    pass


class BotStartupError(BotError):
    """Raised when bot fails to start properly."""
    pass


class DatabaseError(BotError):
    """Raised when database operations fail."""
    pass


class ConfigurationError(BotError):
    """Raised when configuration is invalid."""
    pass


class APIError(BotError):
    """Raised when external API calls fail."""
    pass


class CircuitBreakerError(BotError):
    """Raised when circuit breaker is open."""
    pass
