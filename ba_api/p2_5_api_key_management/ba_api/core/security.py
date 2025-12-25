"""Security utilities for API key generation and validation."""
import secrets
import hashlib
from typing import Tuple


def generate_api_key() -> Tuple[str, str]:
    """
    Generate a secure API key and its key_id.

    Returns:
        Tuple of (key_id, api_key)
    """
    api_key = secrets.token_urlsafe(48)
    key_hash = hashlib.sha256(api_key.encode()).hexdigest()
    key_id = f"key_{key_hash[:8]}"
    return key_id, api_key


def hash_key(api_key: str) -> str:
    """
    Hash an API key for storage comparison.

    Args:
        api_key: The API key to hash

    Returns:
        Hexadecimal hash string
    """
    return hashlib.sha256(api_key.encode()).hexdigest()


def validate_key_format(api_key: str) -> bool:
    """
    Validate API key format.

    Args:
        api_key: The API key to validate

    Returns:
        True if valid format, False otherwise
    """
    return isinstance(api_key, str) and len(api_key) >= 64