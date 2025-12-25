"""
Integration tests for Ollama
Tests Ollama model integration.
"""
import pytest
from unittest.mock import Mock, patch


@pytest.mark.integration
@pytest.mark.slow
class TestOllamaIntegration:
    """Tests for Ollama integration."""

    @patch('ollama.Client')
    def test_ollama_client_initialization(self, mock_client):
        """Ollama client can be initialized."""
        from integrations.ollama import OllamaClient

        client = OllamaClient()
        assert client is not None

    @patch('ollama.Client')
    def test_generate_response(self, mock_client_class):
        """Generate response from Ollama."""

        mock_client = Mock()
        mock_client_class.return_value = mock_client
        mock_client.generate.return_value = {"response": "Generated text"}

        client = OllamaClient()
        response = client.generate("Test prompt")

        assert response == "Generated text"

    @patch('ollama.Client')
    def test_list_available_models(self, mock_client_class):
        """List available Ollama models."""

        mock_client = Mock()
        mock_client_class.return_value = mock_client
        mock_client.list.return_value = {"models": ["llama2", "mistral"]}

        client = OllamaClient()
        models = client.list_models()

        assert "llama2" in models
        assert "mistral" in models