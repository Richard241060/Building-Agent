"""Custom exceptions for BA API."""


class BAAPIException(Exception):
    """Base exception for BA API."""
    pass


class APIKeyError(BAAPIException):
    """Exception for API key related errors."""
    pass


class RateLimitError(BAAPIException):
    """Exception for rate limit errors."""
    pass


class DatabaseError(BAAPIException):
    """Exception for database errors."""
    pass


class AuthenticationError(BAAPIException):
    """Exception for authentication errors."""
    pass


class AuthorizationError(BAAPIException):
    """Exception for authorization errors."""
    pass