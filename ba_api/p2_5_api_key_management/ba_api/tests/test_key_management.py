"""Tests for API key management."""
from fastapi import status


def test_create_key(client, admin_key):
    """Test creating a new API key."""
    response = client.post(
        "/api/keys",
        json={
            "name": "Test Application",
            "rate_limit": 200
        },
        headers={"X-API-Key": admin_key}
    )

    assert response.status_code == status.HTTP_201_CREATED
    data = response.json()
    assert "key_id" in data
    assert "api_key" in data
    assert data["name"] == "Test Application"
    assert data["rate_limit"] == 200
    assert len(data["api_key"]) >= 64


def test_create_key_without_admin(client):
    """Test creating key without admin authentication."""
    response = client.post(
        "/api/keys",
        json={
            "name": "Test Application",
            "rate_limit": 200
        },
        headers={"X-API-Key": "invalid_key"}
    )

    assert response.status_code == status.HTTP_403_FORBIDDEN


def test_list_keys(client, admin_key, sample_api_key):
    """Test listing all API keys."""
    response = client.get(
        "/api/keys",
        headers={"X-API-Key": admin_key}
    )

    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert "keys" in data
    assert "count" in data
    assert data["count"] >= 1
    assert isinstance(data["keys"], list)


def test_list_keys_without_admin(client, sample_api_key):
    """Test listing keys without admin authentication."""
    response = client.get(
        "/api/keys",
        headers={"X-API-Key": sample_api_key}
    )

    assert response.status_code == status.HTTP_403_FORBIDDEN


def test_revoke_key(client, admin_key):
    """Test revoking an API key."""
    # Create a key
    create_response = client.post(
        "/api/keys",
        json={"name": "Key to Revoke", "rate_limit": 100},
        headers={"X-API-Key": admin_key}
    )
    key_id = create_response.json()["key_id"]

    # Revoke the key
    revoke_response = client.delete(
        f"/api/keys/{key_id}",
        headers={"X-API-Key": admin_key}
    )

    assert revoke_response.status_code == status.HTTP_200_OK
    data = revoke_response.json()
    assert data["success"] is True
    assert data["key_id"] == key_id


def test_revoke_nonexistent_key(client, admin_key):
    """Test revoking a non-existent key."""
    response = client.delete(
        "/api/keys/key_nonexistent",
        headers={"X-API-Key": admin_key}
    )

    assert response.status_code == status.HTTP_404_NOT_FOUND


def test_key_validation(client, admin_key):
    """Test API key validation."""
    # Create a key
    create_response = client.post(
        "/api/keys",
        json={"name": "Validation Test", "rate_limit": 100},
        headers={"X-API-Key": admin_key}
    )
    api_key = create_response.json()["api_key"]

    # Use valid key
    response = client.get(
        "/api/usage",
        headers={"X-API-Key": api_key}
    )
    assert response.status_code == status.HTTP_200_OK

    # Use invalid key
    response = client.get(
        "/api/usage",
        headers={"X-API-Key": "invalid_key"}
    )
    assert response.status_code == status.HTTP_401_UNAUTHORIZED


def test_revoked_key_rejected(client, admin_key):
    """Test that revoked keys are rejected."""
    # Create a key
    create_response = client.post(
        "/api/keys",
        json={"name": "Key to Revoke", "rate_limit": 100},
        headers={"X-API-Key": admin_key}
    )
    api_key = create_response.json()["api_key"]
    key_id = create_response.json()["key_id"]

    # Verify key works
    response = client.get(
        "/api/usage",
        headers={"X-API-Key": api_key}
    )
    assert response.status_code == status.HTTP_200_OK

    # Revoke key
    client.delete(
        f"/api/keys/{key_id}",
        headers={"X-API-Key": admin_key}
    )

    # Verify key is rejected
    response = client.get(
        "/api/usage",
        headers={"X-API-Key": api_key}
    )
    assert response.status_code == status.HTTP_401_UNAUTHORIZED