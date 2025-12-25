"""
Tests for authentication
"""

import pytest
from fastapi import HTTPException


class TestAPIKeyAuth:
    """Test cases for API key authentication"""

    def test_initialize_with_key(self):
        """Test initialization with API key"""
        auth = APIKeyAuth()
        assert len(auth._valid_keys) > 0

    def test_add_api_key(self):
        """Test adding API key"""
        auth = APIKeyAuth()
        test_key = "test_key_123"
        auth.add_api_key(test_key)
        assert auth.validate_api_key(test_key)

    def test_remove_api_key(self):
        """Test removing API key"""
        auth = APIKeyAuth()
        test_key = "test_key_456"
        auth.add_api_key(test_key)
        assert auth.validate_api_key(test_key)

        auth.remove_api_key(test_key)
        assert not auth.validate_api_key(test_key)

    def test_validate_invalid_key(self):
        """Test validation of invalid key"""
        auth = APIKeyAuth()
        assert not auth.validate_api_key("invalid_key")

    def test_validate_none_key(self):
        """Test validation of None key"""
        auth = APIKeyAuth()
        assert not auth.validate_api_key(None)

    @pytest.mark.asyncio
    async def test_verify_api_key_missing(self):
        """Test verification with missing API key"""
        auth = APIKeyAuth()

        with pytest.raises(HTTPException) as exc_info:
            await auth.verify_api_key(None)

        assert exc_info.value.status_code == 401

    @pytest.mark.asyncio
    async def test_verify_api_key_invalid(self):
        """Test verification with invalid API key"""
        auth = APIKeyAuth()

        with pytest.raises(HTTPException) as exc_info:
            await auth.verify_api_key("invalid_key")

        assert exc_info.value.status_code == 401