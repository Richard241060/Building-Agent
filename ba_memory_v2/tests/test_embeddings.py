"""Tests for MPNet embedder."""

import pytest
import numpy as np
from ba_memory_v2.embeddings.mpnet_embedder import MPNetEmbedder


@pytest.fixture
def embedder():
    """Create embedder instance."""
    return MPNetEmbedder()


def test_embedder_initialization(embedder):
    """Test embedder initialization."""
    assert embedder.dimensions == 768
    assert embedder.device in ["cpu", "cuda"]
    assert embedder.normalize is True


def test_single_text_embedding(embedder):
    """Test embedding single text."""
    text = "This is a test sentence."
    embedding = embedder.embed(text)

    assert isinstance(embedding, np.ndarray)
    assert embedding.shape == (768,)
    assert not np.isnan(embedding).any()


def test_batch_embedding(embedder):
    """Test embedding multiple texts."""
    texts = [
        "First test sentence.",
        "Second test sentence.",
        "Third test sentence."
    ]
    embeddings = embedder.embed(texts)

    assert isinstance(embeddings, np.ndarray)
    assert embeddings.shape == (3, 768)
    assert not np.isnan(embeddings).any()


def test_empty_text_error(embedder):
    """Test that empty text raises error."""
    with pytest.raises(ValueError):
        embedder.embed("")

    with pytest.raises(ValueError):
        embedder.embed([])


def test_embedding_normalization(embedder):
    """Test that embeddings are normalized."""
    text = "Test normalization."
    embedding = embedder.embed(text)

    # Check L2 norm is approximately 1
    norm = np.linalg.norm(embedding)
    assert abs(norm - 1.0) < 0.01


def test_embedding_consistency(embedder):
    """Test that same text produces same embedding."""
    text = "Consistency test."

    embedding1 = embedder.embed(text)
    embedding2 = embedder.embed(text)

    # Should be identical (or very close)
    assert np.allclose(embedding1, embedding2, atol=1e-6)


def test_similarity_calculation(embedder):
    """Test similarity calculation."""
    text1 = "The cat sits on the mat."
    text2 = "A cat is sitting on a mat."
    text3 = "The weather is sunny today."

    emb1 = embedder.embed(text1)
    emb2 = embedder.embed(text2)
    emb3 = embedder.embed(text3)

    # Similar texts should have higher similarity
    sim_12 = embedder.similarity(emb1, emb2)
    sim_13 = embedder.similarity(emb1, emb3)

    assert sim_12 > sim_13
    assert -1 <= sim_12 <= 1
    assert -1 <= sim_13 <= 1