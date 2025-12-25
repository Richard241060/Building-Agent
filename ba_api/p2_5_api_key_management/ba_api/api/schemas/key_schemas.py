"""Pydantic schemas for API key management."""
from pydantic import BaseModel, Field
from typing import Optional, List


class KeyCreateRequest(BaseModel):
    """Request model for creating a new API key."""
    name: str = Field(..., min_length=1, max_length=100, description="Key name/description")
    rate_limit: int = Field(default=100, ge=1, le=10000, description="Requests per hour")


class KeyInfo(BaseModel):
    """API key information (without exposing the full key)."""
    key_id: str
    name: str
    rate_limit: int
    is_active: bool
    created_at: str
    last_used_at: Optional[str] = None
    total_requests: int


class KeyCreateResponse(BaseModel):
    """Response model when creating a new API key."""
    key_id: str
    api_key: str
    name: str
    rate_limit: int
    message: str = "Store this key safely - it won't be shown again"


class KeyListResponse(BaseModel):
    """Response model for listing API keys."""
    keys: List[KeyInfo]
    count: int


class KeyRevokeResponse(BaseModel):
    """Response model for revoking an API key."""
    key_id: str
    message: str
    success: bool