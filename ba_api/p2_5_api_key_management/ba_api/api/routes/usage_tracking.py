"""API routes for usage tracking."""
from fastapi import APIRouter, Depends
from ba_api.api.schemas.usage_schemas import UsageResponse, UsageStats
from ba_api.api.dependencies import get_current_api_key, verify_admin
from ba_api.database.crud import get_usage_stats


router = APIRouter(prefix="/api/usage", tags=["Usage Tracking"])


@router.get("", response_model=UsageResponse)
async def get_usage(api_key: str = Depends(get_current_api_key)) -> UsageResponse:
    """
    Get usage statistics for the authenticated API key.

    Args:
        api_key: API key from authentication (injected)

    Returns:
        UsageResponse with statistics for this key
    """
    stats_data = get_usage_stats(api_key)
    stats = UsageStats(**stats_data)
    return UsageResponse(stats=stats, period="all_time")


@router.get("/all", response_model=UsageResponse)
async def get_all_usage(admin_key: str = Depends(verify_admin)) -> UsageResponse:
    """
    Get usage statistics for all API keys.

    Requires admin authentication.

    Args:
        admin_key: Admin API key (injected)

    Returns:
        UsageResponse with statistics for all keys
    """
    stats_data = get_usage_stats()
    stats = UsageStats(**stats_data)
    return UsageResponse(stats=stats, period="all_time")