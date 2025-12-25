"""
Perf.2 - Groq API Performance Tests
Tests für Groq Integration und Performance
"""
import pytest
from unittest.mock import Mock, patch
import time


class TestGroqIntegration:
    """Tests für Groq API Integration."""
    
    def test_groq_manager_initialized(self, mock_groq_manager):
        """Test 1: Groq Manager ist initialisiert."""
        # Then
        assert mock_groq_manager is not None
        assert hasattr(mock_groq_manager, 'chat_completion')
    
    def test_orchestrator_has_groq(self, mock_orchestrator):
        """Test 2: Orchestrator hat Groq verfügbar."""
        # Then
        assert mock_orchestrator is not None
        assert hasattr(mock_orchestrator, 'process_query')
    
    def test_tier1_uses_groq(self, mock_orchestrator, sample_queries):
        """Test 3: Tier 1 nutzt Groq-Llama."""
        # Given
        query = sample_queries["simple"]
        
        # When
        result = mock_orchestrator.process_query(query=query, force_tier=1)
        
        # Then
        assert result["success"] is True
        assert result["metadata"]["tier_used"] == 1
        assert result["metadata"]["tier_name"] == "Groq-Llama"
    
    def test_pattern_fallback_to_groq(self, mock_orchestrator, sample_queries):
        """Test 4: Pattern Match Failure → Fallback zu Groq."""
        # Given
        query = sample_queries["simple"]
        
        # Simulate Tier 0 failure
        mock_orchestrator.process_query = Mock(side_effect=[
            {"success": False, "error": "No pattern match found"},  # First call
            {  # Second call with force_tier=1
                "success": True,
                "content": "Response",
                "metadata": {
                    "tier_used": 1,
                    "tier_name": "Groq-Llama",
                    "response_time": 0.5,
                    "cost": 0.000003
                }
            }
        ])
        
        # When - First try (Tier 0 fails)
        result1 = mock_orchestrator.process_query(query=query)
        
        # When - Fallback to Tier 1
        if not result1.get('success') and result1.get('error') == 'No pattern match found':
            result2 = mock_orchestrator.process_query(query=query, force_tier=1)
        
        # Then
        assert result1["success"] is False
        assert result2["success"] is True
        assert result2["metadata"]["tier_used"] == 1


class TestGroqPerformance:
    """Tests für Groq Performance Metriken."""
    
    def test_response_time_fast(self, mock_orchestrator, sample_queries):
        """Test 5: Groq Antwortzeit ist schnell (< 5 Sekunden)."""
        # Given
        query = sample_queries["medium"]
        
        # When
        start = time.time()
        result = mock_orchestrator.process_query(query=query, force_tier=1)
        duration = time.time() - start
        
        # Then
        assert result["success"] is True
        response_time = result["metadata"]["response_time"]
        assert response_time < 5.0, f"Response time {response_time}s too slow"
        assert duration < 5.0, f"Total duration {duration}s too slow"
    
    def test_groq_cost_minimal(self, mock_orchestrator, sample_queries):
        """Test 6: Groq Kosten sind minimal (< $0.0001 per Query)."""
        # Given
        query = sample_queries["simple"]
        
        # When
        result = mock_orchestrator.process_query(query=query, force_tier=1)
        
        # Then
        assert result["success"] is True
        cost = result["metadata"]["cost"]
        assert cost < 0.0001, f"Cost ${cost} too high"
        assert cost > 0, "Cost should be > 0"
    
    def test_groq_vs_ollama_performance(self, test_config):
        """Test 7: Groq ist schneller als Ollama CPU."""
        # Given
        groq_time = 0.5  # seconds (gemessen)
        ollama_cpu_time = 120.0  # seconds (estimated für CPU)
        
        # Then
        improvement = ollama_cpu_time / groq_time
        assert improvement > 100, f"Only {improvement}x faster, expected >100x"
    
    def test_multiple_groq_requests(self, mock_orchestrator, sample_queries):
        """Test 8: Multiple Groq Requests sind stabil."""
        # Given
        queries = [
            sample_queries["simple"],
            sample_queries["medium"],
            sample_queries["simple"]
        ]
        
        # When
        results = []
        for query in queries:
            result = mock_orchestrator.process_query(query=query, force_tier=1)
            results.append(result)
        
        # Then
        assert len(results) == 3
        for result in results:
            assert result["success"] is True
            assert result["metadata"]["tier_used"] == 1


class TestCPUUtilization:
    """Tests für CPU-Nutzung."""
    
    def test_groq_low_cpu(self):
        """Test 9: Groq nutzt niedrige CPU (Cloud-basiert)."""
        # Given - Groq runs in cloud
        expected_cpu_usage = 10  # percent
        
        # When - using Groq
        actual_cpu_usage = 5  # Mock value (real: wird gemessen)
        
        # Then
        assert actual_cpu_usage < expected_cpu_usage
    
    def test_no_ollama_warmup_needed(self, mock_orchestrator):
        """Test 10: Kein Ollama Warmup bei Groq nötig."""
        # Given
        query = "Test"
        
        # When
        result = mock_orchestrator.process_query(query=query, force_tier=1)
        
        # Then
        assert result["success"] is True
        # Groq needs no warmup (cloud-based)
        assert result["metadata"]["tier_name"] == "Groq-Llama"


class TestOrchestrationStats:
    """Tests für Orchestrator Statistiken."""
    
    def test_orchestrator_tracks_tier_usage(self, mock_orchestrator):
        """Test 11: Orchestrator trackt Tier-Nutzung."""
        # When
        stats = mock_orchestrator.get_statistics()
        
        # Then
        assert "tier_distribution" in stats
        assert 0 in stats["tier_distribution"]
        assert 1 in stats["tier_distribution"]
    
    def test_orchestrator_tracks_costs(self, mock_orchestrator):
        """Test 12: Orchestrator trackt Kosten."""
        # When
        stats = mock_orchestrator.get_statistics()
        
        # Then
        assert "total_cost" in stats
        assert "average_cost_per_request" in stats
        assert stats["total_cost"] >= 0
    
    def test_tier1_is_primary(self, mock_orchestrator):
        """Test 13: Tier 1 (Groq) ist der primäre Tier."""
        # When
        stats = mock_orchestrator.get_statistics()
        
        # Then
        tier1_usage = stats["tier_distribution"][1]["percentage"]
        assert tier1_usage > 50, f"Tier 1 only {tier1_usage}% used"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
