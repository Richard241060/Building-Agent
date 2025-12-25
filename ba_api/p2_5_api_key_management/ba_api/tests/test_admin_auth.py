"""Tests for admin authentication."""
from fastapi import status


def test_admin_key_required_for_create(client):
    """Test that admin key is required to create keys."""
    response = client.post(
        "/api/keys",
        json={"name": "Test", "rate_limit": 100},
        headers={"X-API-Key": "not_admin_key"}
    )

    assert response.status_code == status.HTTP_403_FORBIDDEN


def test_admin_key_required_for_list(client):
    """Test that admin key is required to list keys."""
    response = client.get(
        "/api/keys",
        headers={"X-API-Key": "not_admin_key"}
    )

    assert response.status_code == status.HTTP_403_FORBIDDEN


def test_admin_key_required_for_revoke(client):
    """Test that admin key is required to revoke keys."""
    response = client.delete(
        "/api/keys/key_test",
        headers={"X-API-Key": "not_admin_key"}
    )

    assert response.status_code == status.HTTP_403_FORBIDDEN


def test_valid_admin_key_works(client, admin_key):
    """Test that valid admin key grants access."""
    response = client.get(
        "/api/keys",
        headers={"X-API-Key": admin_key}
    )

    assert response.status_code == status.HTTP_200_OK