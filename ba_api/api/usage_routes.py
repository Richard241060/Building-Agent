"""API routes for usage tracking."""
from fastapi import APIRouter, Depends, HTTPException, status
from typing import Dict, Any


def get_dependencies():
    from api.auth import get_api_key
    return get_api_key

def get_crud():
    from database.crud import get_usage_stats
    return get_usage_stats


router = APIRouter(tags=["Usage Tracking"])


@router.get("/usage")
async def get_usage(api_key: str = Depends(get_dependencies())) -> Dict[str, Any]:
    """
    Get usage statistics for the authenticated API key.

    Returns usage stats including total requests and per-key breakdown.
    """
    try:
        get_usage_stats = get_crud()
        stats = get_usage_stats(api_key)
        
        return {
            "period": "all_time",
            "stats": stats
        }
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to retrieve usage statistics: {str(e)}"
        )
