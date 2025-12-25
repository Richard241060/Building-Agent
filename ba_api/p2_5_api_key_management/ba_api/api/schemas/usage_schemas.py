"""Pydantic schemas for usage tracking."""
from pydantic import BaseModel
from typing import List, Dict, Any


class UsageStats(BaseModel):
    """Usage statistics data."""
    total_requests: int
    keys: List[Dict[str, Any]]


class UsageResponse(BaseModel):
    """Response model for usage statistics."""
    stats: UsageStats
    period: str = "all_time"