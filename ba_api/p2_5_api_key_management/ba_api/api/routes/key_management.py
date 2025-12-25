"""API routes for key management."""
from fastapi import APIRouter, Depends, HTTPException, status
from ba_api.api.schemas.key_schemas import (
    KeyCreateRequest,
    KeyCreateResponse,
    KeyListResponse,
    KeyInfo,
    KeyRevokeResponse
)
from ba_api.api.dependencies import verify_admin
from ba_api.database.crud import (
    create_api_key,
    list_api_keys,
    revoke_api_key,
    get_api_key_by_id
)


router = APIRouter(prefix="/api/keys", tags=["Key Management"])


@router.post("", response_model=KeyCreateResponse, status_code=status.HTTP_201_CREATED)
async def create_key(
    request: KeyCreateRequest,
    admin_key: str = Depends(verify_admin)
) -> KeyCreateResponse:
    """
    Create a new API key.

    Requires admin authentication.

    Args:
        request: Key creation parameters
        admin_key: Admin API key (injected)

    Returns:
        KeyCreateResponse with the new API key
    """
    try:
        key_data = create_api_key(
            name=request.name,
            rate_limit=request.rate_limit
        )
        return KeyCreateResponse(**key_data)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to create API key: {str(e)}"
        )


@router.get("", response_model=KeyListResponse)
async def list_keys(admin_key: str = Depends(verify_admin)) -> KeyListResponse:
    """
    List all API keys.

    Requires admin authentication.

    Args:
        admin_key: Admin API key (injected)

    Returns:
        KeyListResponse with all keys
    """
    try:
        keys_data = list_api_keys()
        keys = [KeyInfo(**key) for key in keys_data]
        return KeyListResponse(keys=keys, count=len(keys))
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to list API keys: {str(e)}"
        )


@router.delete("/{key_id}", response_model=KeyRevokeResponse)
async def revoke_key(
    key_id: str,
    admin_key: str = Depends(verify_admin)
) -> KeyRevokeResponse:
    """
    Revoke an API key.

    Requires admin authentication.

    Args:
        key_id: The key_id to revoke
        admin_key: Admin API key (injected)

    Returns:
        KeyRevokeResponse with operation result
    """
    key_data = get_api_key_by_id(key_id)
    if not key_data:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"API key with id '{key_id}' not found"
        )

    success = revoke_api_key(key_id)

    if success:
        return KeyRevokeResponse(
            key_id=key_id,
            message=f"API key '{key_id}' has been revoked",
            success=True
        )
    else:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to revoke API key '{key_id}'"
        )