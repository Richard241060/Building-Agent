"""MPNet embedding generator using sentence-transformers."""

import logging
from typing import List, Union, Optional
import numpy as np
import torch
from sentence_transformers import SentenceTransformer


logger = logging.getLogger(__name__)


class MPNetEmbedder:
    """MPNet-based text embedder for generating 768-dimensional embeddings."""

    def __init__(
        self,
        model_name: str = "sentence-transformers/all-mpnet-base-v2",
        device: Optional[str] = None,
        normalize: bool = True,
        batch_size: int = 32
    ):
        """Initialize MPNet embedder.

        Args:
            model_name: Name of the sentence-transformers model
            device: Device to use ('cuda', 'cpu', or None for auto-detect)
            normalize: Whether to L2 normalize embeddings
            batch_size: Batch size for processing multiple texts
        """
        self.model_name = model_name
        self.normalize = normalize
        self.batch_size = batch_size

        # Determine device
        if device is None:
            self.device = "cuda" if torch.cuda.is_available() else "cpu"
        else:
            self.device = device

        logger.info(f"Initializing MPNet embedder on device: {self.device}")

        try:
            self.model = SentenceTransformer(model_name, device=self.device)
            self.dimensions = self.model.get_sentence_embedding_dimension()
            logger.info(f"Model loaded successfully. Embedding dimensions: {self.dimensions}")
        except Exception as e:
            logger.error(f"Failed to load model {model_name}: {e}")
            raise

    def embed(self, texts: Union[str, List[str]]) -> np.ndarray:
        """Generate embeddings for input text(s).

        Args:
            texts: Single text string or list of text strings

        Returns:
            NumPy array of embeddings with shape (n_texts, dimensions)

        Raises:
            ValueError: If texts is empty or invalid
            RuntimeError: If embedding generation fails
        """
        if not texts:
            raise ValueError("Input texts cannot be empty")

        # Convert single string to list
        is_single = isinstance(texts, str)
        if is_single:
            texts = [texts]

        try:
            # Generate embeddings
            embeddings = self.model.encode(
                texts,
                batch_size=self.batch_size,
                show_progress_bar=False,
                convert_to_numpy=True,
                normalize_embeddings=self.normalize
            )

            # Ensure 2D array
            if embeddings.ndim == 1:
                embeddings = embeddings.reshape(1, -1)

            logger.debug(f"Generated embeddings for {len(texts)} text(s)")

            # Return single embedding if input was single string
            if is_single:
                return embeddings[0]

            return embeddings

        except Exception as e:
            logger.error(f"Failed to generate embeddings: {e}")
            raise RuntimeError(f"Embedding generation failed: {e}")

    def embed_batch(self, texts: List[str], batch_size: Optional[int] = None) -> np.ndarray:
        """Generate embeddings for a batch of texts with custom batch size.

        Args:
            texts: List of text strings
            batch_size: Custom batch size (uses default if None)

        Returns:
            NumPy array of embeddings with shape (n_texts, dimensions)
        """
        if batch_size is None:
            batch_size = self.batch_size

        return self.embed(texts)

    def get_dimensions(self) -> int:
        """Get embedding dimensions.

        Returns:
            Number of dimensions in embeddings
        """
        return self.dimensions

    def normalize_embeddings(self, embeddings: np.ndarray) -> np.ndarray:
        """Apply L2 normalization to embeddings.

        Args:
            embeddings: Array of embeddings to normalize

        Returns:
            L2 normalized embeddings
        """
        norms = np.linalg.norm(embeddings, axis=1, keepdims=True)
        # Avoid division by zero
        norms = np.where(norms == 0, 1, norms)
        return embeddings / norms

    def similarity(self, embedding1: np.ndarray, embedding2: np.ndarray) -> float:
        """Calculate cosine similarity between two embeddings.

        Args:
            embedding1: First embedding vector
            embedding2: Second embedding vector

        Returns:
            Cosine similarity score between -1 and 1
        """
        # Ensure embeddings are 1D
        if embedding1.ndim > 1:
            embedding1 = embedding1.flatten()
        if embedding2.ndim > 1:
            embedding2 = embedding2.flatten()

        # Normalize if needed
        if not self.normalize:
            embedding1 = self.normalize_embeddings(embedding1.reshape(1, -1))[0]
            embedding2 = self.normalize_embeddings(embedding2.reshape(1, -1))[0]

        return float(np.dot(embedding1, embedding2))

    def __repr__(self) -> str:
        """String representation of the embedder."""
        return (f"MPNetEmbedder(model={self.model_name}, "
                f"device={self.device}, dimensions={self.dimensions})")