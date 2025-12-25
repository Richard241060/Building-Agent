"""Pytest configuration and fixtures."""
import pytest
import os
import tempfile
from fastapi.testclient import TestClient
from ba_api.main import app
from ba_api.database.models import init_db
from ba_api.database.connection import db_manager
from ba_api.core.config import settings


@pytest.fixture(scope="function")
def temp_db():
    """Create a temporary database for testing."""
    temp_file = tempfile.NamedTemporaryFile(delete=False, suffix=".db")
    temp_db_path = temp_file.name
    temp_file.close()

    # Override database path
    original_db_path = db_manager.db_path
    db_manager.db_path = temp_db_path

    # Initialize database
    init_db()

    yield temp_db_path

    # Cleanup
    db_manager.db_path = original_db_path
    if os.path.exists(temp_db_path):
        os.unlink(temp_db_path)


@pytest.fixture(scope="function")
def client(temp_db):
    """Create test client with temporary database."""
    return TestClient(app)


@pytest.fixture
def admin_key():
    """Return admin API key."""
    return settings.BA_ADMIN_KEY


@pytest.fixture
def sample_api_key(client, admin_key):
    """Create a sample API key for testing."""
    response = client.post(
        "/api/keys",
        json={"name": "Test Key", "rate_limit": 100},
        headers={"X-API-Key": admin_key}
    )
    assert response.status_code == 201
    return response.json()["api_key"]