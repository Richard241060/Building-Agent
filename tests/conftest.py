"""
Pytest configuration and fixtures for BA1.0 tests.
"""
import pytest
import sys
from pathlib import Path
from unittest.mock import Mock, MagicMock
from typing import Dict, Any

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))


@pytest.fixture
def mock_ollama_client():
    """Mock Ollama client for testing."""
    mock = Mock()
    mock.base_url = "http://localhost:11434"
    mock.chat_endpoint = "http://localhost:11434/api/chat"
    
    # Mock successful response
    def mock_send_chat_request(model, messages, stream=True):
        yield "Test response from Ollama"
    
    mock.send_chat_request = Mock(side_effect=mock_send_chat_request)
    mock.validate_connection = Mock(return_value=(True, "[OK] Connected to Ollama"))
    
    return mock


@pytest.fixture
def mock_groq_manager():
    """Mock Groq API manager for testing."""
    mock = Mock()
    
    # Mock successful chat completion
    mock.chat_completion = Mock(return_value={
        "success": True,
        "content": "Test response from Groq",
        "model": "llama-3.1-8b-instant",
        "response_time": 0.5,
        "cost": 0.000003
    })
    
    mock.get_usage_stats = Mock(return_value={
        "total_requests": 10,
        "total_tokens": 5000,
        "total_cost": 0.00005
    })
    
    return mock


@pytest.fixture
def mock_orchestrator(mock_groq_manager):
    """Mock AI Orchestrator for testing."""
    mock = Mock()
    
    # Mock successful query processing
    def mock_process_query(query, context="", force_tier=None):
        tier = force_tier if force_tier is not None else 1
        return {
            "success": True,
            "content": f"Response for: {query}",
            "metadata": {
                "tier_used": tier,
                "tier_name": "Groq-Llama" if tier == 1 else "Pattern",
                "model_used": "llama-3.1-8b-instant",
                "response_time": 0.5,
                "complexity_score": 0.3,
                "cost": 0.000003,
                "fallback_attempted": False,
                "warnings": [],
                "performance_mode": "balanced"
            }
        }
    
    mock.process_query = Mock(side_effect=mock_process_query)
    mock.get_statistics = Mock(return_value={
        "total_requests": 10,
        "tier_distribution": {
            0: {"count": 2, "percentage": 20.0, "name": "Pattern"},
            1: {"count": 8, "percentage": 80.0, "name": "Groq-Llama"}
        },
        "fallback_rate": 0.0,
        "error_rate": 0.0,
        "total_cost": 0.00003,
        "average_cost_per_request": 0.000003
    })
    
    return mock


@pytest.fixture
def mock_model_manager(mock_orchestrator):
    """Mock Model Manager with Orchestrator."""
    mock = Mock()
    mock.orchestrator = mock_orchestrator
    mock.current_model = "llama3.1:8b"
    mock.CHAT_MODEL = "llama3.1:8b"
    mock.BUILD_MODEL = "qwen2.5:32b"
    
    mock.get_ram_usage = Mock(return_value={
        'system_total': 24.0,
        'system_used': 12.0,
        'system_percent': 50.0,
        'ollama_used': 2.0
    })
    
    return mock


@pytest.fixture
def mock_tool_loader():
    """Mock tool loader for testing."""
    mock = Mock()
    
    # Mock loaded tools
    mock_tools = {
        "search_web": Mock(name="search_web"),
        "fetch_url": Mock(name="fetch_url"),
        "ba_remember": Mock(name="ba_remember"),
        "ba_recall": Mock(name="ba_recall")
    }
    
    mock.scan_and_load = Mock(return_value=mock_tools)
    
    return mock


@pytest.fixture
def test_config():
    """Test configuration values."""
    return {
        "ollama_base_url": "http://localhost:11434",
        "groq_api_key": "test_groq_key",
        "anthropic_api_key": "test_anthropic_key",
        "test_timeout": 30,
        "expected_response_time": 5.0  # seconds
    }


@pytest.fixture
def sample_messages():
    """Sample chat messages for testing."""
    return [
        {"role": "system", "content": "You are a helpful assistant."},
        {"role": "user", "content": "Hello BA"},
        {"role": "assistant", "content": "Hello! How can I help you?"}
    ]


@pytest.fixture
def sample_queries():
    """Sample queries for different complexity levels."""
    return {
        "simple": "Hallo BA",
        "medium": "Erkläre mir async vs sync in Python",
        "complex": "Erstelle eine FastAPI App mit PostgreSQL und Docker",
        "web_search": "Suche nach Python 3.13 Features",
        "tool_call": "Liste das Verzeichnis E:\\Projects"
    }
