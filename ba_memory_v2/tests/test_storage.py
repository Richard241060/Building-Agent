"""Tests for storage components."""

import pytest
import tempfile
import shutil
from pathlib import Path
import numpy as np
from ba_memory_v2.storage.faiss_store import FAISSStore
from ba_memory_v2.storage.sqlite_store import SQLiteStore


@pytest.fixture
def temp_dir():
    """Create temporary directory."""
    temp_path = Path(tempfile.mkdtemp())
    yield temp_path
    shutil.rmtree(temp_path)


@pytest.fixture
def faiss_store():
    """Create FAISS store instance."""
    return FAISSStore(dimensions=768)


@pytest.fixture
def sqlite_store(temp_dir):
    """Create SQLite store instance."""
    db_path = temp_dir / "test.db"
    store = SQLiteStore(db_path=db_path)
    yield store
    # Close connection before cleanup
    store.close()


class TestFAISSStore:
    """Tests for FAISS store."""

    def test_initialization(self, faiss_store):
        """Test FAISS store initialization."""
        assert faiss_store.dimensions == 768
        assert len(faiss_store) == 0

    def test_add_single_vector(self, faiss_store):
        """Test adding single vector."""
        vector = np.random.randn(768).astype(np.float32)
        faiss_store.add(vector, ["id1"])

        assert len(faiss_store) == 1

    def test_add_multiple_vectors(self, faiss_store):
        """Test adding multiple vectors."""
        vectors = np.random.randn(5, 768).astype(np.float32)
        ids = [f"id{i}" for i in range(5)]
        faiss_store.add(vectors, ids)

        assert len(faiss_store) == 5

    def test_search(self, faiss_store):
        """Test vector search."""
        # Add some vectors
        vectors = np.random.randn(10, 768).astype(np.float32)
        ids = [f"id{i}" for i in range(10)]
        faiss_store.add(vectors, ids)

        # Search
        query = vectors[0]
        results = faiss_store.search(query, top_k=3)

        assert len(results) == 3
        assert results[0][0] == "id0"  # Should find itself
        assert all(isinstance(score, float) for _, score in results)

    def test_save_load(self, faiss_store, temp_dir):
        """Test saving and loading index."""
        # Add vectors
        vectors = np.random.randn(5, 768).astype(np.float32)
        ids = [f"id{i}" for i in range(5)]
        faiss_store.add(vectors, ids)

        # Save
        save_path = temp_dir / "test.index"
        faiss_store.save(save_path)

        # Load into new store
        new_store = FAISSStore(dimensions=768, index_path=save_path)
        new_store.load()

        assert len(new_store) == 5

    def test_dimension_mismatch_error(self, faiss_store):
        """Test that dimension mismatch raises error."""
        wrong_vector = np.random.randn(512).astype(np.float32)

        with pytest.raises(ValueError):
            faiss_store.add(wrong_vector, ["id1"])

    def test_search_empty_index_error(self, faiss_store):
        """Test that searching empty index raises error."""
        query = np.random.randn(768).astype(np.float32)

        with pytest.raises(RuntimeError):
            faiss_store.search(query)


class TestSQLiteStore:
    """Tests for SQLite store."""

    def test_initialization(self, sqlite_store):
        """Test SQLite store initialization."""
        stats = sqlite_store.get_stats()
        assert stats["documents"] == 0
        assert stats["chunks"] == 0

    def test_add_document(self, sqlite_store):
        """Test adding document."""
        sqlite_store.add_document(
            doc_id="doc1",
            collection="test",
            content="Test content",
            title="Test Title",
            metadata={"key": "value"}
        )

        doc = sqlite_store.get_document("doc1")
        assert doc is not None
        assert doc["title"] == "Test Title"
        assert doc["content"] == "Test content"
        assert doc["metadata"]["key"] == "value"

    def test_update_document(self, sqlite_store):
        """Test updating document."""
        sqlite_store.add_document(
            doc_id="doc1",
            collection="test",
            content="Original content"
        )

        updated = sqlite_store.update_document(
            doc_id="doc1",
            title="New Title",
            metadata={"updated": True}
        )

        assert updated is True

        doc = sqlite_store.get_document("doc1")
        assert doc["title"] == "New Title"
        assert doc["metadata"]["updated"] is True

    def test_delete_document(self, sqlite_store):
        """Test deleting document."""
        sqlite_store.add_document(
            doc_id="doc1",
            collection="test",
            content="Test content"
        )

        deleted = sqlite_store.delete_document("doc1")
        assert deleted is True

        doc = sqlite_store.get_document("doc1")
        assert doc is None

    def test_add_chunk(self, sqlite_store):
        """Test adding chunk."""
        # Add parent document first
        sqlite_store.add_document(
            doc_id="doc1",
            collection="test",
            content="Test content"
        )

        sqlite_store.add_chunk(
            chunk_id="chunk1",
            document_id="doc1",
            chunk_index=0,
            content="Chunk content",
            tokens=10,
            start_char=0,
            end_char=13
        )

        chunk = sqlite_store.get_chunk("chunk1")
        assert chunk is not None
        assert chunk["content"] == "Chunk content"
        assert chunk["tokens"] == 10

    def test_get_document_chunks(self, sqlite_store):
        """Test getting all chunks for a document."""
        sqlite_store.add_document(
            doc_id="doc1",
            collection="test",
            content="Test content"
        )

        for i in range(3):
            sqlite_store.add_chunk(
                chunk_id=f"chunk{i}",
                document_id="doc1",
                chunk_index=i,
                content=f"Chunk {i}",
                tokens=5,
                start_char=i * 5,
                end_char=(i + 1) * 5
            )

        chunks = sqlite_store.get_document_chunks("doc1")
        assert len(chunks) == 3
        assert chunks[0]["chunk_index"] == 0

    def test_list_documents(self, sqlite_store):
        """Test listing documents."""
        for i in range(5):
            sqlite_store.add_document(
                doc_id=f"doc{i}",
                collection="test",
                content=f"Content {i}"
            )

        docs = sqlite_store.list_documents(limit=3)
        assert len(docs) == 3

    def test_filter_by_collection(self, sqlite_store):
        """Test filtering documents by collection."""
        sqlite_store.add_document(
            doc_id="doc1",
            collection="col1",
            content="Content 1"
        )
        sqlite_store.add_document(
            doc_id="doc2",
            collection="col2",
            content="Content 2"
        )

        docs = sqlite_store.list_documents(collection="col1")
        assert len(docs) == 1
        assert docs[0]["collection"] == "col1"

    def test_get_stats(self, sqlite_store):
        """Test getting statistics."""
        sqlite_store.add_document(
            doc_id="doc1",
            collection="test",
            content="Test"
        )

        stats = sqlite_store.get_stats()
        assert stats["documents"] == 1
        assert "test" in stats["collections"]