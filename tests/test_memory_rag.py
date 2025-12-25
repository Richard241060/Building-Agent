"""
Unit tests for Memory/RAG system
Tests memory storage and retrieval.
"""
import pytest
from unittest.mock import Mock, patch


@pytest.mark.unit
@pytest.mark.memory
class TestMemoryRAG:
    """Tests for Memory/RAG system."""

    def test_memory_store_initialization(self):
        """MemoryStore can be initialized."""
        from memory.store import MemoryStore

        store = MemoryStore()
        assert store is not None

    def test_store_memory(self):
        """Store memory item."""

        store = MemoryStore()
        memory_id = store.store("Test memory content", {"type": "test"})

        assert memory_id is not None

    def test_retrieve_memory(self):
        """Retrieve stored memory."""

        store = MemoryStore()
        content = "Test memory content"
        memory_id = store.store(content, {"type": "test"})

        retrieved = store.retrieve(memory_id)
        assert retrieved["content"] == content

    def test_search_memories(self):
        """Search memories by query."""

        store = MemoryStore()
        store.store("Python programming", {"topic": "coding"})
        store.store("JavaScript basics", {"topic": "coding"})
        store.store("Cooking recipes", {"topic": "food"})

        results = store.search("programming")
        assert len(results) > 0

    @patch('memory.embeddings.EmbeddingModel')
    def test_rag_retrieval(self, mock_embedding_model):
        """RAG retrieval works correctly."""
        from memory.rag import RAGRetriever

        mock_model = Mock()
        mock_embedding_model.return_value = mock_model

        retriever = RAGRetriever()
        query = "What is Python?"

        results = retriever.retrieve(query, top_k=5)
        assert isinstance(results, list)