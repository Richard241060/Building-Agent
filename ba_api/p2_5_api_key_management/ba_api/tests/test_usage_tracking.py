"""Tests for usage tracking functionality."""
from fastapi import status


def test_usage_tracking(client, admin_key, sample_api_key):
    """Test that usage is tracked correctly."""
    # Make several requests
    for i in range(3):
        client.get(
            "/api/usage",
            headers={"X-API-Key": sample_api_key}
        )

    # Check usage stats
    response = client.get(
        "/api/usage",
        headers={"X-API-Key": sample_api_key}
    )

    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert "stats" in data
    assert data["stats"]["total_requests"] >= 3


def test_admin_view_all_usage(client, admin_key, sample_api_key):
    """Test that admin can view all usage statistics."""
    # Make some requests with sample key
    for i in range(2):
        client.get(
            "/api/usage",
            headers={"X-API-Key": sample_api_key}
        )

    # Admin views all usage
    response = client.get(
        "/api/usage/all",
        headers={"X-API-Key": admin_key}
    )

    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert "stats" in data
    assert data["stats"]["total_requests"] >= 2
    assert isinstance(data["stats"]["keys"], list)


def test_non_admin_cannot_view_all_usage(client, sample_api_key):
    """Test that non-admin cannot view all usage statistics."""
    response = client.get(
        "/api/usage/all",
        headers={"X-API-Key": sample_api_key}
    )

    assert response.status_code == status.HTTP_403_FORBIDDEN


def test_usage_increments(client, admin_key):
    """Test that usage counter increments correctly."""
    # Create new key
    create_response = client.post(
        "/api/keys",
        json={"name": "Counter Test", "rate_limit": 100},
        headers={"X-API-Key": admin_key}
    )
    api_key = create_response.json()["api_key"]

    # Get initial usage
    response1 = client.get(
        "/api/usage",
        headers={"X-API-Key": api_key}
    )
    count1 = response1.json()["stats"]["total_requests"]

    # Make another request
    response2 = client.get(
        "/api/usage",
        headers={"X-API-Key": api_key}
    )
    count2 = response2.json()["stats"]["total_requests"]

    # Counter should increment
    assert count2 > count1