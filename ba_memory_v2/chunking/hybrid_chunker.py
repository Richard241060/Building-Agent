"""Hybrid chunking with semantic and structure-aware splitting."""

import logging
from dataclasses import dataclass
from typing import List, Optional, Dict, Any


logger = logging.getLogger(__name__)


@dataclass
class Chunk:
    """Represents a text chunk with metadata."""

    content: str
    index: int
    tokens: int
    start_char: int
    end_char: int
    metadata: Optional[Dict[str, Any]] = None

    def to_dict(self) -> Dict[str, Any]:
        """Convert chunk to dictionary.

        Returns:
            Dictionary representation of chunk
        """
        return {
            "content": self.content,
            "index": self.index,
            "tokens": self.tokens,
            "start_char": self.start_char,
            "end_char": self.end_char,
            "metadata": self.metadata or {}
        }


class HybridChunker:
    """Hybrid text chunker combining semantic and structure-aware splitting."""

    def __init__(
        self,
        chunk_size: int = 500,
        chunk_overlap: int = 50,
        separators: Optional[List[str]] = None,
        min_chunk_size: int = 50
    ):
        """Initialize hybrid chunker.

        Args:
            chunk_size: Target size of each chunk in tokens
            chunk_overlap: Number of overlapping tokens between chunks
            separators: List of separators for splitting (priority order)
            min_chunk_size: Minimum chunk size in tokens
        """
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap
        self.min_chunk_size = min_chunk_size

        # Default separators in priority order
        self.separators = separators or [
            "\n\n",  # Paragraph breaks
            "\n",    # Line breaks
            ". ",    # Sentences
            "! ",
            "? ",
            "; ",
            ", ",
            " "      # Words
        ]

        logger.info(f"Initialized HybridChunker (size={chunk_size}, overlap={chunk_overlap})")

    def chunk(self, text: str, metadata: Optional[Dict[str, Any]] = None) -> List[Chunk]:
        """Split text into chunks with metadata.

        Args:
            text: Input text to chunk
            metadata: Optional metadata to attach to chunks

        Returns:
            List of Chunk objects

        Raises:
            ValueError: If text is empty or invalid
        """
        if not text or not text.strip():
            raise ValueError("Input text cannot be empty")

        # Estimate tokens (rough approximation: 1 token ≈ 4 characters)
        total_tokens = self._estimate_tokens(text)

        if total_tokens <= self.chunk_size:
            # Text is small enough to be a single chunk
            return [Chunk(
                content=text,
                index=0,
                tokens=total_tokens,
                start_char=0,
                end_char=len(text),
                metadata=metadata
            )]

        # Perform chunking
        chunks = self._split_text(text, metadata)

        logger.debug(f"Split text into {len(chunks)} chunks")
        return chunks

    def _split_text(self, text: str, metadata: Optional[Dict[str, Any]]) -> List[Chunk]:
        """Split text using hierarchical separators.

        Args:
            text: Text to split
            metadata: Metadata to attach to chunks

        Returns:
            List of Chunk objects
        """
        chunks = []
        current_pos = 0
        chunk_index = 0

        while current_pos < len(text):
            # Calculate chunk boundaries
            chunk_end = min(current_pos + self._tokens_to_chars(self.chunk_size), len(text))

            # Try to find a good split point using separators
            if chunk_end < len(text):
                chunk_end = self._find_split_point(text, current_pos, chunk_end)

            # Extract chunk content
            chunk_content = text[current_pos:chunk_end].strip()

            if chunk_content:
                tokens = self._estimate_tokens(chunk_content)

                # Only add chunk if it meets minimum size
                if tokens >= self.min_chunk_size or chunk_end >= len(text):
                    chunk = Chunk(
                        content=chunk_content,
                        index=chunk_index,
                        tokens=tokens,
                        start_char=current_pos,
                        end_char=chunk_end,
                        metadata=metadata
                    )
                    chunks.append(chunk)
                    chunk_index += 1

            # Move to next chunk with overlap
            overlap_chars = self._tokens_to_chars(self.chunk_overlap)
            current_pos = max(current_pos + 1, chunk_end - overlap_chars)

            # Ensure we make progress
            if current_pos >= chunk_end:
                current_pos = chunk_end

        return chunks

    def _find_split_point(self, text: str, start: int, end: int) -> int:
        """Find optimal split point using separators.

        Args:
            text: Full text
            start: Start position
            end: Target end position

        Returns:
            Optimal split position
        """
        # Look for separators in reverse priority order
        search_window = text[start:end + 50]  # Look a bit beyond target

        for separator in self.separators:
            # Find last occurrence of separator before target end
            last_pos = search_window.rfind(separator, 0, end - start)

            if last_pos > 0:
                # Found a separator, split here
                return start + last_pos + len(separator)

        # No separator found, use target end
        return end

    def _estimate_tokens(self, text: str) -> int:
        """Estimate number of tokens in text.

        Uses rough approximation: 1 token ≈ 4 characters.
        More accurate tokenization would require a tokenizer.

        Args:
            text: Text to estimate

        Returns:
            Estimated token count
        """
        # Rough estimation: average of character-based and word-based counts
        char_based = len(text) // 4
        word_based = len(text.split())

        return (char_based + word_based) // 2

    def _tokens_to_chars(self, tokens: int) -> int:
        """Convert token count to approximate character count.

        Args:
            tokens: Number of tokens

        Returns:
            Approximate character count
        """
        return tokens * 4

    def get_chunk_stats(self, chunks: List[Chunk]) -> Dict[str, Any]:
        """Get statistics about chunks.

        Args:
            chunks: List of chunks

        Returns:
            Dictionary with statistics
        """
        if not chunks:
            return {
                "total_chunks": 0,
                "avg_tokens": 0,
                "min_tokens": 0,
                "max_tokens": 0,
                "total_tokens": 0
            }

        token_counts = [chunk.tokens for chunk in chunks if chunk.tokens > 0]
        
        if not token_counts:
            return {
                "total_chunks": len(chunks),
                "avg_tokens": 0,
                "min_tokens": 0,
                "max_tokens": 0,
                "total_tokens": 0
            }

        return {
            "total_chunks": len(chunks),
            "avg_tokens": sum(token_counts) / len(token_counts),
            "min_tokens": min(token_counts),
            "max_tokens": max(token_counts),
            "total_tokens": sum(token_counts)
        }

    def __repr__(self) -> str:
        """String representation of the chunker."""
        return (f"HybridChunker(size={self.chunk_size}, "
                f"overlap={self.chunk_overlap}, "
                f"min_size={self.min_chunk_size})")