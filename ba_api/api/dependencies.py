"""FastAPI dependencies for authentication and authorization."""
from fastapi import Security, HTTPException, status
from fastapi.security import APIKeyHeader
from typing import Optional
from core.config import settings


api_key_header = APIKeyHeader(name="X-API-Key", auto_error=True)


async def get_current_api_key(api_key: str = Security(api_key_header)) -> str:
    """
    Validate API key and check rate limits.

    Args:
        api_key: API key from request header

    Returns:
        Valid API key

    Raises:
        HTTPException: If key is invalid, inactive, or rate limited
    """
    try:
        from database.crud import get_api_key as db_get_api_key, update_usage
        from services.rate_limiter import rate_limiter
    except ImportError:
        # Fallback if P2.5 not available
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Key management system not available"
        )
    
    key_data = db_get_api_key(api_key)

    if not key_data:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid API key"
        )

    if not key_data["is_active"]:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="API key has been revoked"
        )

    # Check rate limit
    if not rate_limiter.check_rate_limit(api_key, key_data["rate_limit"]):
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=f"Rate limit exceeded. Limit: {key_data['rate_limit']} requests/hour"
        )

    # Update usage statistics
    update_usage(api_key)

    return api_key


async def verify_admin(api_key: str = Security(api_key_header)) -> str:
    """
    Verify admin API key.

    Args:
        api_key: API key from request header

    Returns:
        Valid admin API key

    Raises:
        HTTPException: If key is not the admin key
    """
    if not settings.BA_ADMIN_KEY:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Admin key not configured"
        )
    
    if api_key != settings.BA_ADMIN_KEY:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin access required"
        )
    return api_key


async def get_optional_api_key(api_key: Optional[str] = Security(api_key_header)) -> Optional[str]:
    """
    Get API key if provided (optional authentication).

    Args:
        api_key: Optional API key from request header

    Returns:
        API key or None
    """
    return api_key
