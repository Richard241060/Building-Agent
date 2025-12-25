"""
Tests for API routes
"""

from fastapi.testclient import TestClient
from api.server import app
from api.auth import auth_handler


# Create test client
client = TestClient(app)

# Get a valid API key for testing
test_api_key = list(auth_handler._valid_keys)[0] if auth_handler._valid_keys else "test_key"
if test_api_key not in auth_handler._valid_keys:
    auth_handler.add_api_key(test_api_key)


class TestHealthEndpoint:
    """Test cases for health endpoint"""

    def test_health_check(self):
        """Test health check endpoint"""
        response = client.get("/api/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
        assert "timestamp" in data


class TestStatusEndpoint:
    """Test cases for status endpoint"""

    def test_status_without_auth(self):
        """Test status endpoint without authentication"""
        response = client.get("/api/status")
        assert response.status_code == 401

    def test_status_with_invalid_key(self):
        """Test status endpoint with invalid API key"""
        response = client.get(
            "/api/status",
            headers={"X-API-Key": "invalid_key"}
        )
        assert response.status_code == 401

    def test_status_with_valid_key(self):
        """Test status endpoint with valid API key"""
        response = client.get(
            "/api/status",
            headers={"X-API-Key": test_api_key}
        )
        assert response.status_code == 200
        data = response.json()
        assert "ba_status" in data
        assert "uptime" in data
        assert "tool_count" in data
        assert "api_version" in data


class TestToolsEndpoint:
    """Test cases for tools endpoint"""

    def test_list_tools_without_auth(self):
        """Test listing tools without authentication"""
        response = client.get("/api/tools")
        assert response.status_code == 401

    def test_list_tools_with_valid_key(self):
        """Test listing tools with valid API key"""
        response = client.get(
            "/api/tools",
            headers={"X-API-Key": test_api_key}
        )
        assert response.status_code == 200
        data = response.json()
        assert "tools" in data
        assert "count" in data
        assert isinstance(data["tools"], list)


class TestChatEndpoint:
    """Test cases for chat endpoint"""

    def test_chat_without_auth(self):
        """Test chat endpoint without authentication"""
        response = client.post(
            "/api/chat",
            json={"message": "Hello"}
        )
        assert response.status_code == 401

    def test_chat_with_empty_message(self):
        """Test chat with empty message"""
        response = client.post(
            "/api/chat",
            headers={"X-API-Key": test_api_key},
            json={"message": ""}
        )
        assert response.status_code == 422

    def test_chat_with_valid_message(self):
        """Test chat with valid message"""
        response = client.post(
            "/api/chat",
            headers={"X-API-Key": test_api_key},
            json={"message": "Was ist der Building Agent?"}
        )
        assert response.status_code in [200, 503]  # 503 if BA not available

        if response.status_code == 200:
            data = response.json()
            assert "response" in data
            assert "timestamp" in data

    def test_chat_with_history(self):
        """Test chat with conversation history"""
        response = client.post(
            "/api/chat",
            headers={"X-API-Key": test_api_key},
            json={
                "message": "Kannst du mehr erklären?",
                "history": [
                    {"role": "user", "content": "Hallo"},
                    {"role": "assistant", "content": "Hallo! Wie kann ich helfen?"}
                ]
            }
        )
        assert response.status_code in [200, 503]


class TestToolExecutionEndpoint:
    """Test cases for tool execution endpoint"""

    def test_execute_tool_without_auth(self):
        """Test tool execution without authentication"""
        response = client.post(
            "/api/tools/test_tool",
            json={"parameters": {}}
        )
        assert response.status_code == 401

    def test_execute_nonexistent_tool(self):
        """Test executing non-existent tool"""
        response = client.post(
            "/api/tools/nonexistent_tool",
            headers={"X-API-Key": test_api_key},
            json={"parameters": {}}
        )
        # Should be 404 or 503 if BA not available
        assert response.status_code in [404, 503]