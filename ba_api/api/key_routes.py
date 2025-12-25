"""API routes for key management."""
from fastapi import APIRouter, Depends, HTTPException, status
from typing import Dict, Any

# Lazy imports to avoid circular dependencies
def get_dependencies():
    from api.dependencies import verify_admin
    return verify_admin

def get_crud():
    from database.crud import create_api_key, list_api_keys, revoke_api_key, get_api_key_by_id
    return create_api_key, list_api_keys, revoke_api_key, get_api_key_by_id

def get_schemas():
    from pydantic import BaseModel, Field
    
    class KeyCreateRequest(BaseModel):
        name: str = Field(..., description="Name/description for the key")
        rate_limit: int = Field(default=100, description="Requests per hour limit")
    
    class KeyInfo(BaseModel):
        key_id: str
        name: str
        rate_limit: int
        is_active: bool
        created_at: str
        last_used_at: str | None = None
        total_requests: int
    
    class KeyCreateResponse(BaseModel):
        key_id: str
        api_key: str
        name: str
        rate_limit: int
        created_at: str
    
    class KeyListResponse(BaseModel):
        keys: list[KeyInfo]
        count: int
    
    class KeyRevokeResponse(BaseModel):
        key_id: str
        message: str
        success: bool
    
    return KeyCreateRequest, KeyInfo, KeyCreateResponse, KeyListResponse, KeyRevokeResponse


router = APIRouter(tags=["Key Management"])


@router.post("/keys", status_code=status.HTTP_201_CREATED)
async def create_key(request: Dict[str, Any], admin_key: str = Depends(get_dependencies())) -> Dict[str, Any]:
    """
    Create a new API key.

    Requires admin authentication.
    """
    try:
        create_api_key, _, _, _ = get_crud()
        key_data = create_api_key(
            name=request.get("name", "Unnamed Key"),
            rate_limit=request.get("rate_limit", 100)
        )
        return key_data
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to create API key: {str(e)}"
        )


@router.get("/keys")
async def list_keys(admin_key: str = Depends(get_dependencies())) -> Dict[str, Any]:
    """
    List all API keys.

    Requires admin authentication.
    """
    try:
        _, list_api_keys, _, _ = get_crud()
        keys_data = list_api_keys()
        return {"keys": keys_data, "count": len(keys_data)}
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to list API keys: {str(e)}"
        )


@router.delete("/keys/{key_id}")
async def revoke_key(key_id: str, admin_key: str = Depends(get_dependencies())) -> Dict[str, Any]:
    """
    Revoke an API key.

    Requires admin authentication.
    """
    _, _, revoke_api_key, get_api_key_by_id = get_crud()
    
    key_data = get_api_key_by_id(key_id)
    if not key_data:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"API key with id '{key_id}' not found"
        )

    success = revoke_api_key(key_id)

    if success:
        return {
            "key_id": key_id,
            "message": f"API key '{key_id}' has been revoked",
            "success": True
        }
    else:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to revoke API key '{key_id}'"
        )
