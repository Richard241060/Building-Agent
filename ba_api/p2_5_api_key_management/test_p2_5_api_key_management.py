Hier ist ein Vorschlag für pytest-Tests für das API-Schlüssel-Management in der Datei `ba_api/tests/test_key_management.py`:

```python
import pytest
from fastapi import status
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from ba_api.database.models import APIKey
from ba_api.api.schemas.key_schemas import APIKeyCreate, APIKeyResponse
from ba_api.core.security import create_access_token
from ba_api.database import crud

@pytest.mark.asyncio
async def test_create_api_key(
    async_client: AsyncClient, 
    async_session: AsyncSession, 
    admin_access_token: str
):
    """Test successful API key creation."""
    key_data = APIKeyCreate(
        name="Test Key",
        description="A test API key"
    )
    
    headers = {"Authorization": f"Bearer {admin_access_token}"}
    response = await async_client.post("/api/keys", 
                                       json=key_data.dict(), 
                                       headers=headers)
    
    assert response.status_code == status.HTTP_201_CREATED
    
    response_data = APIKeyResponse(**response.json())
    assert response_data.name == key_data.name
    assert response_data.description == key_data.description
    assert response_data.key is not None

@pytest.mark.asyncio
async def test_create_api_key_unauthorized(
    async_client: AsyncClient
):
    """Test API key creation without authorization."""
    key_data = APIKeyCreate(
        name="Unauthorized Key",
        description="Should not be created"
    )
    
    response = await async_client.post("/api/keys", json=key_data.dict())
    
    assert response.status_code == status.HTTP_401_UNAUTHORIZED

@pytest.mark.asyncio
async def test_get_api_keys(
    async_client: AsyncClient, 
    async_session: AsyncSession, 
    admin_access_token: str
):
    """Test retrieving all API keys."""
    headers = {"Authorization": f"Bearer {admin_access_token}"}
    response = await async_client.get("/api/keys", headers=headers)
    
    assert response.status_code == status.HTTP_200_OK
    
    keys = response.json()
    assert isinstance(keys, list)

@pytest.mark.asyncio
async def test_delete_api_key(
    async_client: AsyncClient, 
    async_session: AsyncSession, 
    admin_access_token: str
):
    """Test deleting an existing API key."""
    # First, create a key to delete
    key_data = APIKeyCreate(
        name="Key to Delete", 
        description="Will be deleted"
    )
    
    create_headers = {"Authorization": f"Bearer {admin_access_token}"}
    create_response = await async_client.post("/api/keys", 
                                              json=key_data.dict(), 
                                              headers=create_headers)
    
    created_key = APIKeyResponse(**create_response.json())
    
    # Now delete the key
    delete_response = await async_client.delete(
        f"/api/keys/{created_key.id}", 
        headers=create_headers
    )
    
    assert delete_response.status_code == status.HTTP_204_NO_CONTENT

@pytest.mark.asyncio
async def test_revoke_api_key(
    async_client: AsyncClient, 
    async_session: AsyncSession, 
    admin_access_token: str
):
    """Test revoking an existing API key."""
    # First, create a key to revoke
    key_data = APIKeyCreate(
        name="Key to Revoke", 
        description="Will be revoked"
    )
    
    create_headers = {"Authorization": f"Bearer {admin_access_token}"}
    create_response = await async_client.post("/api/keys", 
                                              json=key_data.dict(), 
                                              headers=create_headers)
    
    created_key = APIKeyResponse(**create_response.json())
    
    # Now revoke the key
    revoke_response = await async_client.patch(
        f"/api/keys/{created_key.id}/revoke", 
        headers=create_headers
    )
    
    assert revoke_response.status_code == status.HTTP_200_OK
    
    revoked_key = APIKeyResponse(**revoke_response.json())
    assert revoked_key.is_active == False

@pytest.mark.asyncio
async def test_regenerate_api_key(
    async_client: AsyncClient, 
    async_session: AsyncSession, 
    admin_access_token: str
):
    """Test regenerating an existing API key."""
    # First, create a key to regenerate
    key_data = APIKeyCreate(
        name="Key to Regenerate", 
        description="Will be regenerated"
    )
    
    create_headers = {"Authorization": f"Bearer {admin_access_token}"}
    create_response = await async_client.post("/api/keys", 
                                              json=key_data.dict(), 
                                              headers=create_headers)
    
    created_key = APIKeyResponse(**create_response.json())
    original_key_value = created_key.key
    
    # Now regenerate the key
    regenerate_response = await async_client.patch(
        f"/api/keys/{created_key.id}/regenerate", 
        headers=create_headers
    )
    
    assert regenerate_response.status_code == status.HTTP_200_OK
    
    regenerated_key = APIKeyResponse(**regenerate_response.json())
    assert regenerated_key.id == created_key.id
    assert regenerated_key.key != original_key_value
```

Diese Testdatei deckt verschiedene Szenarien für das API-Schlüssel-Management ab:

1. Erfolgreiches Erstellen eines API-Schlüssels
2. Versuch der Erstellung ohne Autorisierung
3. Abrufen aller API-Schlüssel
4. Löschen eines API-Schlüssels
5. Widerrufen eines API-Schlüssels
6. Regenerieren eines API-Schlüssels

Wichtige Voraussetzungen für diese Tests:

- Ein konfigurierter `AsyncClient`
- Eine `AsyncSession`
- Ein Admin-Zugriffstoken
- Entsprechende Route-Implementierungen in `key_management.py`
- Schemavalidierung und CRUD-Funktionen

Hinweis: Die genaue Implementierung hängt von Ihren spezifischen Projekt-Konfigurationen ab. Möglicherweise müssen Sie die Tests an Ihre exakte Projektstruktur und -implementierung anpassen.