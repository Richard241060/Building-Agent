"""
API Key authentication and authorization
"""

import secrets
from typing import Optional
from fastapi import HTTPException, Security, status
from fastapi.security import APIKeyHeader
from api.config import get_settings


# API Key header scheme
api_key_header = APIKeyHeader(name="X-API-Key", auto_error=False)


class APIKeyAuth:
    """API Key authentication handler"""

    def __init__(self):
        self.settings = get_settings()
        self._valid_keys = set()
        self._initialize_keys()

    def _initialize_keys(self) -> None:
        """Initialize valid API keys"""
        if self.settings.BA_API_KEY:
            self._valid_keys.add(self.settings.BA_API_KEY)
        else:
            # Generate a default key for development
            default_key = secrets.token_urlsafe(32)
            self._valid_keys.add(default_key)
            print(f"⚠️  WARNING: No BA_API_KEY set. Using generated key: {default_key}")

    def add_api_key(self, api_key: str) -> None:
        """Add a new valid API key"""
        self._valid_keys.add(api_key)

    def remove_api_key(self, api_key: str) -> None:
        """Remove an API key"""
        self._valid_keys.discard(api_key)

    def validate_api_key(self, api_key: Optional[str]) -> bool:
        """Validate API key"""
        if not api_key:
            return False
        return api_key in self._valid_keys

    async def verify_api_key(self, api_key: Optional[str] = Security(api_key_header)) -> str:
        """
        Verify API key from request header

        Args:
            api_key: API key from X-API-Key header

        Returns:
            Validated API key

        Raises:
            HTTPException: If API key is invalid or missing
        """
        if not api_key:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Missing API Key. Please provide X-API-Key header.",
                headers={"WWW-Authenticate": "ApiKey"},
            )

        if not self.validate_api_key(api_key):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid API Key",
                headers={"WWW-Authenticate": "ApiKey"},
            )

        return api_key


# Global auth instance
auth_handler = APIKeyAuth()


async def get_api_key(api_key: str = Security(api_key_header)) -> str:
    """
    Dependency for API key validation

    Args:
        api_key: API key from header

    Returns:
        Validated API key
    """
    return await auth_handler.verify_api_key(api_key)