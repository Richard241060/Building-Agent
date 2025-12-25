"""Tests for rate limiting functionality."""
from fastapi import status


def test_rate_limit_per_key(client, admin_key):
    """Test that rate limits are enforced per key."""
    # Create key with low rate limit
    create_response = client.post(
        "/api/keys",
        json={"name": "Limited Key", "rate_limit": 5},
        headers={"X-API-Key": admin_key}
    )
    api_key = create_response.json()["api_key"]

    # Make requests up to limit
    for i in range(5):
        response = client.get(
            "/api/usage",
            headers={"X-API-Key": api_key}
        )
        assert response.status_code == status.HTTP_200_OK

    # Next request should be rate limited
    response = client.get(
        "/api/usage",
        headers={"X-API-Key": api_key}
    )
    assert response.status_code == status.HTTP_429_TOO_MANY_REQUESTS


def test_different_keys_different_limits(client, admin_key):
    """Test that different keys have independent rate limits."""
    # Create two keys with different limits
    key1_response = client.post(
        "/api/keys",
        json={"name": "Key 1", "rate_limit": 3},
        headers={"X-API-Key": admin_key}
    )
    key1 = key1_response.json()["api_key"]

    key2_response = client.post(
        "/api/keys",
        json={"name": "Key 2", "rate_limit": 5},
        headers={"X-API-Key": admin_key}
    )
    key2 = key2_response.json()["api_key"]

    # Exhaust key1 limit
    for i in range(3):
        response = client.get(
            "/api/usage",
            headers={"X-API-Key": key1}
        )
        assert response.status_code == status.HTTP_200_OK

    # Key1 should be rate limited
    response = client.get(
        "/api/usage",
        headers={"X-API-Key": key1}
    )
    assert response.status_code == status.HTTP_429_TOO_MANY_REQUESTS

    # Key2 should still work
    response = client.get(
        "/api/usage",
        headers={"X-API-Key": key2}
    )
    assert response.status_code == status.HTTP_200_OK