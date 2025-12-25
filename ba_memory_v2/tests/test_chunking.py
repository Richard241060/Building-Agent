"""Tests for hybrid chunker."""

import pytest
from ba_memory_v2.chunking.hybrid_chunker import HybridChunker, Chunk


@pytest.fixture
def chunker():
    """Create chunker instance."""
    return HybridChunker(chunk_size=100, chunk_overlap=10)


def test_chunker_initialization(chunker):
    """Test chunker initialization."""
    assert chunker.chunk_size == 100
    assert chunker.chunk_overlap == 10
    assert len(chunker.separators) > 0


def test_single_chunk_text(chunker):
    """Test text that fits in single chunk."""
    text = "This is a short text."
    chunks = chunker.chunk(text)

    assert len(chunks) == 1
    assert chunks[0].content == text
    assert chunks[0].index == 0


def test_multiple_chunks(chunker):
    """Test text that requires multiple chunks."""
    # Create text longer than chunk size
    text = " ".join(["word"] * 200)
    chunks = chunker.chunk(text)

    assert len(chunks) > 1

    # Check indices are sequential
    for i, chunk in enumerate(chunks):
        assert chunk.index == i


def test_chunk_overlap():
    """Test chunk overlap."""
    chunker = HybridChunker(chunk_size=50, chunk_overlap=10)
    text = " ".join(["word"] * 100)

    chunks = chunker.chunk(text)

    if len(chunks) > 1:
        # Check that chunks have some overlap
        for i in range(len(chunks) - 1):
            chunk1 = chunks[i]
            chunk2 = chunks[i + 1]

            # There should be some overlap in content or position
            assert chunk2.start_char < chunk1.end_char


def test_chunk_metadata():
    """Test chunk metadata."""
    chunker = HybridChunker()
    text = "Test text for metadata."
    metadata = {"source": "test", "author": "tester"}

    chunks = chunker.chunk(text, metadata=metadata)

    assert chunks[0].metadata == metadata


def test_empty_text_error(chunker):
    """Test that empty text raises error."""
    with pytest.raises(ValueError):
        chunker.chunk("")

    with pytest.raises(ValueError):
        chunker.chunk("   ")


def test_chunk_boundaries(chunker):
    """Test that chunk boundaries are valid."""
    text = "This is a test. " * 50
    chunks = chunker.chunk(text)

    for chunk in chunks:
        assert chunk.start_char >= 0
        assert chunk.end_char <= len(text)
        assert chunk.start_char < chunk.end_char
        assert chunk.content == text[chunk.start_char:chunk.end_char].strip()


def test_chunk_stats(chunker):
    """Test chunk statistics."""
    text = "Test text. " * 50
    chunks = chunker.chunk(text)

    stats = chunker.get_chunk_stats(chunks)

    assert stats["total_chunks"] == len(chunks)
    assert stats["total_tokens"] > 0
    assert stats["avg_tokens"] > 0
    assert stats["min_tokens"] > 0
    assert stats["max_tokens"] > 0


def test_chunk_to_dict():
    """Test chunk serialization."""
    chunk = Chunk(
        content="test",
        index=0,
        tokens=10,
        start_char=0,
        end_char=4,
        metadata={"key": "value"}
    )

    chunk_dict = chunk.to_dict()

    assert chunk_dict["content"] == "test"
    assert chunk_dict["index"] == 0
    assert chunk_dict["tokens"] == 10
    assert chunk_dict["metadata"]["key"] == "value"