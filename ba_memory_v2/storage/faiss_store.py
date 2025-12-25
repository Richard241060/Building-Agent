"""FAISS-based vector storage for embeddings."""

import logging
import pickle
from pathlib import Path
from typing import List, Tuple, Optional
import numpy as np
import faiss


logger = logging.getLogger(__name__)


class FAISSStore:
    """FAISS-based vector store for similarity search."""

    def __init__(self, dimensions: int = 768, index_path: Optional[Path] = None):
        """Initialize FAISS store.

        Args:
            dimensions: Dimensionality of vectors
            index_path: Path to save/load index
        """
        self.dimensions = dimensions
        self.index_path = index_path

        # Use IndexFlatIP for cosine similarity with normalized vectors
        self.index = faiss.IndexFlatIP(dimensions)

        # Track IDs separately (FAISS doesn't store them by default)
        self.id_map: List[str] = []

        logger.info(f"Initialized FAISS store with {dimensions} dimensions")

    def add(self, vectors: np.ndarray, ids: List[str]) -> None:
        """Add vectors to the index.

        Args:
            vectors: Array of vectors to add (shape: n_vectors × dimensions)
            ids: List of IDs corresponding to vectors

        Raises:
            ValueError: If vectors and ids have different lengths
            ValueError: If vector dimensions don't match
        """
        # Ensure vectors are 2D FIRST (before length check)
        if vectors.ndim == 1:
            vectors = vectors.reshape(1, -1)

        if len(vectors) != len(ids):
            raise ValueError(f"Number of vectors ({len(vectors)}) must match number of IDs ({len(ids)})")

        if vectors.shape[1] != self.dimensions:
            raise ValueError(f"Vector dimensions ({vectors.shape[1]}) don't match index dimensions ({self.dimensions})")

        # Ensure float32 type (required by FAISS)
        vectors = vectors.astype(np.float32)

        # Normalize vectors for cosine similarity
        faiss.normalize_L2(vectors)

        # Add to index
        self.index.add(vectors)

        # Store IDs
        self.id_map.extend(ids)

        logger.debug(f"Added {len(vectors)} vectors to index")

    def search(self, query_vector: np.ndarray, top_k: int = 5) -> List[Tuple[str, float]]:
        """Search for similar vectors.

        Args:
            query_vector: Query vector (shape: dimensions)
            top_k: Number of results to return

        Returns:
            List of (id, score) tuples sorted by similarity

        Raises:
            ValueError: If query vector dimensions don't match
            RuntimeError: If index is empty
        """
        if self.index.ntotal == 0:
            raise RuntimeError("Index is empty, cannot search")

        # Ensure query is 2D
        if query_vector.ndim == 1:
            query_vector = query_vector.reshape(1, -1)

        if query_vector.shape[1] != self.dimensions:
            raise ValueError(f"Query dimensions ({query_vector.shape[1]}) don't match index dimensions ({self.dimensions})")

        # Ensure float32 and normalize
        query_vector = query_vector.astype(np.float32)
        faiss.normalize_L2(query_vector)

        # Limit top_k to index size
        k = min(top_k, self.index.ntotal)

        # Search
        scores, indices = self.index.search(query_vector, k)

        # Flatten results (assuming single query)
        scores = scores[0]
        indices = indices[0]

        # Map indices to IDs and return with scores
        results = []
        for idx, score in zip(indices, scores):
            if idx >= 0 and idx < len(self.id_map):  # Valid index
                results.append((self.id_map[idx], float(score)))

        logger.debug(f"Search returned {len(results)} results")
        return results

    def search_batch(self, query_vectors: np.ndarray, top_k: int = 5) -> List[List[Tuple[str, float]]]:
        """Search for similar vectors in batch.

        Args:
            query_vectors: Array of query vectors (shape: n_queries × dimensions)
            top_k: Number of results per query

        Returns:
            List of result lists, one per query
        """
        if self.index.ntotal == 0:
            raise RuntimeError("Index is empty, cannot search")

        # Ensure 2D
        if query_vectors.ndim == 1:
            query_vectors = query_vectors.reshape(1, -1)

        # Ensure float32 and normalize
        query_vectors = query_vectors.astype(np.float32)
        faiss.normalize_L2(query_vectors)

        # Limit top_k to index size
        k = min(top_k, self.index.ntotal)

        # Search
        scores, indices = self.index.search(query_vectors, k)

        # Build results for each query
        all_results = []
        for query_scores, query_indices in zip(scores, indices):
            results = []
            for idx, score in zip(query_indices, query_scores):
                if idx >= 0 and idx < len(self.id_map):
                    results.append((self.id_map[idx], float(score)))
            all_results.append(results)

        return all_results

    def save(self, path: Optional[Path] = None) -> None:
        """Save index to disk.

        Args:
            path: Path to save index (uses default if None)

        Raises:
            RuntimeError: If save fails
        """
        save_path = path or self.index_path

        if save_path is None:
            raise ValueError("No save path specified")

        save_path = Path(save_path)
        save_path.parent.mkdir(parents=True, exist_ok=True)

        try:
            # Save FAISS index
            index_file = str(save_path)
            faiss.write_index(self.index, index_file)

            # Save ID mapping
            id_map_file = str(save_path) + ".ids"
            with open(id_map_file, 'wb') as f:
                pickle.dump(self.id_map, f)

            logger.info(f"Saved index to {save_path}")

        except Exception as e:
            logger.error(f"Failed to save index: {e}")
            raise RuntimeError(f"Failed to save index: {e}")

    def load(self, path: Optional[Path] = None) -> None:
        """Load index from disk.

        Args:
            path: Path to load index from (uses default if None)

        Raises:
            FileNotFoundError: If index file doesn't exist
            RuntimeError: If load fails
        """
        load_path = path or self.index_path

        if load_path is None:
            raise ValueError("No load path specified")

        load_path = Path(load_path)

        if not load_path.exists():
            raise FileNotFoundError(f"Index file not found: {load_path}")

        try:
            # Load FAISS index
            self.index = faiss.read_index(str(load_path))

            # Load ID mapping
            id_map_file = str(load_path) + ".ids"
            with open(id_map_file, 'rb') as f:
                self.id_map = pickle.load(f)

            logger.info(f"Loaded index from {load_path} ({self.index.ntotal} vectors)")

        except Exception as e:
            logger.error(f"Failed to load index: {e}")
            raise RuntimeError(f"Failed to load index: {e}")

    def get_size(self) -> int:
        """Get number of vectors in index.

        Returns:
            Number of vectors
        """
        return self.index.ntotal

    def clear(self) -> None:
        """Clear the index."""
        self.index.reset()
        self.id_map.clear()
        logger.info("Cleared index")

    def __len__(self) -> int:
        """Get number of vectors in index."""
        return self.index.ntotal

    def __repr__(self) -> str:
        """String representation of the store."""
        return f"FAISSStore(dimensions={self.dimensions}, size={len(self)})"