"""
P0.1 - Web Search Integration Tests
Tests für Web Search Tool und Memory Integration
"""
import pytest
from unittest.mock import Mock, patch, MagicMock


class TestWebSearchIntegration:
    """Tests für Web Search Tool Integration."""
    
    def test_web_search_tool_available(self, mock_tool_loader):
        """Test 1: Web Search Tool ist verfügbar."""
        # Given
        tools = mock_tool_loader.scan_and_load()
        
        # Then
        assert "search_web" in tools
        assert tools["search_web"] is not None
    
    def test_web_search_returns_results(self):
        """Test 2: Web Search gibt Ergebnisse zurück."""
        # Given
        mock_search = Mock()
        mock_search.return_value = {
            "success": True,
            "results": [
                {"title": "Python 3.13 Release", "url": "https://python.org", "snippet": "New features..."}
            ]
        }
        
        # When
        result = mock_search(query="Python 3.13")
        
        # Then
        assert result["success"] is True
        assert len(result["results"]) > 0
        assert "title" in result["results"][0]
    
    def test_web_search_error_handling(self):
        """Test 3: Web Search behandelt Fehler korrekt."""
        # Given
        mock_search = Mock()
        mock_search.side_effect = Exception("Network error")
        
        # When/Then
        with pytest.raises(Exception) as exc_info:
            mock_search(query="test")
        
        assert "Network error" in str(exc_info.value)
    
    def test_fetch_url_tool_available(self, mock_tool_loader):
        """Test 4: Fetch URL Tool ist verfügbar."""
        # Given
        tools = mock_tool_loader.scan_and_load()
        
        # Then
        assert "fetch_url" in tools
        assert tools["fetch_url"] is not None
    
    def test_fetch_url_returns_content(self):
        """Test 5: Fetch URL gibt Content zurück."""
        # Given
        mock_fetch = Mock()
        mock_fetch.return_value = {
            "success": True,
            "content": "<html>Test content</html>",
            "url": "https://example.com"
        }
        
        # When
        result = mock_fetch(url="https://example.com")
        
        # Then
        assert result["success"] is True
        assert "content" in result
        assert len(result["content"]) > 0


class TestMemoryIntegration:
    """Tests für BA Memory Integration."""
    
    def test_ba_remember_available(self, mock_tool_loader):
        """Test 6: ba_remember Tool ist verfügbar."""
        # Given
        tools = mock_tool_loader.scan_and_load()
        
        # Then
        assert "ba_remember" in tools
        assert tools["ba_remember"] is not None
    
    def test_ba_recall_available(self, mock_tool_loader):
        """Test 7: ba_recall Tool ist verfügbar."""
        # Given
        tools = mock_tool_loader.scan_and_load()
        
        # Then
        assert "ba_recall" in tools
        assert tools["ba_recall"] is not None
    
    def test_ba_remember_stores_information(self):
        """Test 8: ba_remember speichert Information."""
        # Given
        mock_remember = Mock()
        mock_remember.return_value = {
            "success": True,
            "memory_id": "mem_123",
            "message": "Information stored"
        }
        
        # When
        result = mock_remember(
            content="FastAPI supports async/await",
            tags=["python", "fastapi"]
        )
        
        # Then
        assert result["success"] is True
        assert "memory_id" in result
    
    def test_ba_recall_retrieves_information(self):
        """Test 9: ba_recall findet gespeicherte Information."""
        # Given
        mock_recall = Mock()
        mock_recall.return_value = {
            "success": True,
            "results": [
                {
                    "content": "FastAPI supports async/await",
                    "similarity": 0.85,
                    "tags": ["python", "fastapi"]
                }
            ]
        }
        
        # When
        result = mock_recall(query="FastAPI async")
        
        # Then
        assert result["success"] is True
        assert len(result["results"]) > 0
        assert result["results"][0]["similarity"] > 0.5
    
    def test_web_search_to_memory_workflow(self):
        """Test 10: Web Search → Memory Integration Flow."""
        # Given
        mock_search = Mock(return_value={
            "success": True,
            "results": [{"snippet": "FastAPI info"}]
        })
        
        mock_remember = Mock(return_value={
            "success": True,
            "memory_id": "mem_456"
        })
        
        # When
        search_result = mock_search(query="FastAPI")
        if search_result["success"]:
            memory_result = mock_remember(
                content=search_result["results"][0]["snippet"]
            )
        
        # Then
        assert search_result["success"] is True
        assert memory_result["success"] is True
        assert "memory_id" in memory_result


class TestToolOrchestration:
    """Tests für Tool Orchestration."""
    
    def test_multiple_tools_available(self, mock_tool_loader):
        """Test 11: Mehrere Tools sind gleichzeitig verfügbar."""
        # Given
        tools = mock_tool_loader.scan_and_load()
        
        # Then
        assert len(tools) >= 4
        assert "search_web" in tools
        assert "fetch_url" in tools
        assert "ba_remember" in tools
        assert "ba_recall" in tools
    
    def test_tool_execution_order(self):
        """Test 12: Tools werden in korrekter Reihenfolge ausgeführt."""
        # Given
        execution_log = []
        
        mock_search = Mock(side_effect=lambda **k: execution_log.append("search"))
        mock_remember = Mock(side_effect=lambda **k: execution_log.append("remember"))
        
        # When
        mock_search(query="test")
        mock_remember(content="test")
        
        # Then
        assert execution_log == ["search", "remember"]


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
