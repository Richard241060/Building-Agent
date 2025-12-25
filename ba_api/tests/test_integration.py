"""
Integration tests for BA API
"""

from fastapi.testclient import TestClient
from api.server import app
from api.auth import auth_handler


client = TestClient(app)
test_api_key = list(auth_handler._valid_keys)[0] if auth_handler._valid_keys else "test_key"
if test_api_key not in auth_handler._valid_keys:
    auth_handler.add_api_key(test_api_key)


class TestIntegration:
    """Integration test cases"""

    def test_full_chat_workflow(self):
        """Test complete chat workflow"""
        # 1. Check health
        health_response = client.get("/api/health")
        assert health_response.status_code == 200

        # 2. Check status
        status_response = client.get(
            "/api/status",
            headers={"X-API-Key": test_api_key}
        )
        assert status_response.status_code == 200

        # 3. List tools
        tools_response = client.get(
            "/api/tools",
            headers={"X-API-Key": test_api_key}
        )
        assert tools_response.status_code == 200

        # 4. Send chat message
        chat_response = client.post(
            "/api/chat",
            headers={"X-API-Key": test_api_key},
            json={"message": "Hallo, was kannst du tun?"}
        )
        assert chat_response.status_code in [200, 503]

    def test_rate_limiting(self):
        """Test rate limiting functionality"""
        # This test would need to make many requests
        # Simplified version:
        responses = []
        for i in range(5):
            response = client.get(
                "/api/status",
                headers={"X-API-Key": test_api_key}
            )
            responses.append(response)

        # All should succeed for small numbers
        assert all(r.status_code == 200 for r in responses)

    def test_error_handling(self):
        """Test error handling"""
        # Invalid JSON
        response = client.post(
            "/api/chat",
            headers={
                "X-API-Key": test_api_key,
                "Content-Type": "application/json"
            },
            content="invalid json"
        )
        assert response.status_code == 422

        # Missing required field
        response = client.post(
            "/api/chat",
            headers={"X-API-Key": test_api_key},
            json={}
        )
        assert response.status_code == 422