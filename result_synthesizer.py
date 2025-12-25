"""
Result synthesis and ranking for multi-hop retrieval.
"""
from typing import List, Dict, Any, Optional, Set, Tuple


import hashlib
from collections import defaultdict


class ResultSynthesizer:
    """
    Synthesizes results from multiple retrieval hops.

    Features:
    - Deduplication using content similarity
    - Reciprocal Rank Fusion (RRF) for ranking
    - Provenance tracking (which hop found each result)

    Attributes:
        deduplication_threshold: Similarity threshold for deduplication (0.0-1.0)
        ranking_strategy: Strategy for ranking ('rrf', 'distance', 'hybrid')
        k_value: Constant for RRF formula (default: 60)
    """

    def __init__(
        self,
        deduplication_threshold: float = 0.95,
        ranking_strategy: str = "rrf",
        k_value: int = 60
    ):
        """
        Initialize result synthesizer.

        Args:
            deduplication_threshold: Threshold for duplicate detection (0.0-1.0)
            ranking_strategy: Ranking strategy ('rrf', 'distance', 'hybrid')
            k_value: Constant k for RRF formula (typically 60)
        """
        if not 0.0 <= deduplication_threshold <= 1.0:
            raise ValueError("deduplication_threshold must be between 0.0 and 1.0")

        if ranking_strategy not in ["rrf", "distance", "hybrid"]:
            raise ValueError(f"Invalid ranking strategy: {ranking_strategy}")

        self.deduplication_threshold = deduplication_threshold
        self.ranking_strategy = ranking_strategy
        self.k_value = k_value

    def synthesize(
        self,
        hop_results: List[Any],
        original_query: str
    ) -> List[Dict[str, Any]]:
        """
        Merge and rank results from all hops.

        Algorithm:
        1. Collect all documents from all hops
        2. Deduplicate using similarity threshold
        3. Rank using selected strategy (RRF, distance, or hybrid)
        4. Add provenance metadata

        Args:
            hop_results: List of HopResult objects
            original_query: Initial user query

        Returns:
            Ranked list of unique documents with provenance

        Example:
            >>> from multi_hop_engine import HopResult
            >>> hop1 = HopResult(1, "query", [{"text": "doc1"}], [0.5], {}, 0.8)
            >>> hop2 = HopResult(2, "query", [{"text": "doc2"}], [0.3], {}, 0.9)
            >>> synthesizer = ResultSynthesizer()
            >>> results = synthesizer.synthesize([hop1, hop2], "query")
        """
        if not hop_results:
            return []

        # Collect all documents with metadata
        all_documents = []
        hop_rankings = defaultdict(list)

        for hop_result in hop_results:
            hop_num = hop_result.hop_number

            for rank, (doc, distance) in enumerate(
                zip(hop_result.documents, hop_result.distances)
            ):
                # Add hop metadata
                doc_with_meta = doc.copy() if isinstance(doc, dict) else {"content": doc}
                doc_with_meta["_hop_found"] = hop_num
                doc_with_meta["_hop_rank"] = rank
                doc_with_meta["_distance"] = distance
                doc_with_meta["_hop_query"] = hop_result.query

                all_documents.append(doc_with_meta)

                # Track rankings for RRF
                doc_id = self._get_document_id(doc_with_meta)
                hop_rankings[doc_id].append((hop_num, rank, distance))

        if not all_documents:
            return []

        # Deduplicate documents
        unique_documents = self._deduplicate(all_documents)

        # Rank documents
        if self.ranking_strategy == "rrf":
            ranked_documents = self._rank_rrf(unique_documents, hop_rankings)
        elif self.ranking_strategy == "distance":
            ranked_documents = self._rank_distance(unique_documents)
        else:  # hybrid
            ranked_documents = self._rank_hybrid(unique_documents, hop_rankings)

        # Add final ranking metadata
        for rank, doc in enumerate(ranked_documents):
            doc["_final_rank"] = rank
            doc["_total_hops"] = len(hop_results)

        return ranked_documents

    def _deduplicate(
        self,
        documents: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """
        Remove near-duplicate documents.

        Args:
            documents: List of documents to deduplicate

        Returns:
            List of unique documents
        """
        if not documents:
            return []

        unique_docs = []
        seen_hashes = set()
        seen_contents = []

        for doc in documents:
            # Get document content
            content = self._get_document_content(doc)

            # Create content hash for exact duplicates
            content_hash = self._hash_content(content)

            if content_hash in seen_hashes:
                continue

            # Check similarity with existing documents
            is_duplicate = False
            for existing_content in seen_contents:
                similarity = self._calculate_similarity(content, existing_content)
                if similarity >= self.deduplication_threshold:
                    is_duplicate = True
                    break

            if not is_duplicate:
                unique_docs.append(doc)
                seen_hashes.add(content_hash)
                seen_contents.append(content)

        return unique_docs

    def _rank_rrf(
        self,
        documents: List[Dict[str, Any]],
        hop_rankings: Dict[str, List[Tuple[int, int, float]]]
    ) -> List[Dict[str, Any]]:
        """
        Rank using Reciprocal Rank Fusion.

        RRF Formula: RRF(d) = Σ(1 / (k + rank_i(d)))
        where k is typically 60 and rank_i is the rank in hop i

        Args:
            documents: List of documents to rank
            hop_rankings: Dictionary mapping doc_id to list of (hop, rank, distance)

        Returns:
            Ranked list of documents
        """
        doc_scores = {}

        for doc in documents:
            doc_id = self._get_document_id(doc)
            rankings = hop_rankings.get(doc_id, [])

            # Calculate RRF score
            rrf_score = 0.0
            for hop_num, rank, distance in rankings:
                rrf_score += 1.0 / (self.k_value + rank + 1)

            doc_scores[doc_id] = rrf_score
            doc["_rrf_score"] = rrf_score

        # Sort by RRF score (higher is better)
        sorted_docs = sorted(
            documents,
            key=lambda d: doc_scores[self._get_document_id(d)],
            reverse=True
        )

        return sorted_docs

    def _rank_distance(
        self,
        documents: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """
        Rank by minimum distance (best distance across all hops).

        Args:
            documents: List of documents to rank

        Returns:
            Ranked list of documents
        """
        for doc in documents:
            # Use minimum distance as score
            doc["_distance_score"] = doc.get("_distance", float("inf"))

        # Sort by distance (lower is better)
        sorted_docs = sorted(
            documents,
            key=lambda d: d.get("_distance_score", float("inf"))
        )

        return sorted_docs

    def _rank_hybrid(
        self,
        documents: List[Dict[str, Any]],
        hop_rankings: Dict[str, List[Tuple[int, int, float]]]
    ) -> List[Dict[str, Any]]:
        """
        Rank using hybrid approach (RRF + distance).

        Args:
            documents: List of documents to rank
            hop_rankings: Dictionary mapping doc_id to rankings

        Returns:
            Ranked list of documents
        """
        # Calculate RRF scores
        rrf_ranked = self._rank_rrf(documents, hop_rankings)

        # Calculate distance scores
        distance_ranked = self._rank_distance(documents)

        # Create ranking maps
        rrf_ranks = {self._get_document_id(d): i for i, d in enumerate(rrf_ranked)}
        distance_ranks = {
            self._get_document_id(d): i for i, d in enumerate(distance_ranked)
        }

        # Combine scores (normalize and average)
        hybrid_scores = {}
        for doc in documents:
            doc_id = self._get_document_id(doc)

            rrf_rank = rrf_ranks.get(doc_id, len(documents))
            distance_rank = distance_ranks.get(doc_id, len(documents))

            # Normalize ranks to 0-1 range
            norm_rrf = 1.0 - (rrf_rank / len(documents))
            norm_distance = 1.0 - (distance_rank / len(documents))

            # Average the scores
            hybrid_score = (norm_rrf + norm_distance) / 2.0
            hybrid_scores[doc_id] = hybrid_score
            doc["_hybrid_score"] = hybrid_score

        # Sort by hybrid score
        sorted_docs = sorted(
            documents,
            key=lambda d: hybrid_scores[self._get_document_id(d)],
            reverse=True
        )

        return sorted_docs

    def _get_document_id(self, doc: Dict[str, Any]) -> str:
        """
        Get unique identifier for document.

        Args:
            doc: Document dictionary

        Returns:
            Unique document ID
        """
        # Check for explicit ID field
        if "id" in doc:
            return str(doc["id"])
        if "doc_id" in doc:
            return str(doc["doc_id"])

        # Generate ID from content
        content = self._get_document_content(doc)
        return self._hash_content(content)

    def _get_document_content(self, doc: Dict[str, Any]) -> str:
        """
        Extract text content from document.

        Args:
            doc: Document dictionary

        Returns:
            Text content
        """
        for key in ["text", "content", "document", "page_content"]:
            if key in doc:
                return str(doc[key])

        # Fallback: concatenate all string values
        return " ".join(
            str(v) for v in doc.values()
            if isinstance(v, str) and not v.startswith("_")
        )

    def _hash_content(self, content: str) -> str:
        """
        Create hash of content for deduplication.

        Args:
            content: Text content

        Returns:
            Content hash
        """
        return hashlib.md5(content.encode("utf-8")).hexdigest()

    def _calculate_similarity(self, text1: str, text2: str) -> float:
        """
        Calculate similarity between two texts.

        Uses simple token-based Jaccard similarity.

        Args:
            text1: First text
            text2: Second text

        Returns:
            Similarity score (0.0-1.0)
        """
        # Tokenize
        tokens1 = set(text1.lower().split())
        tokens2 = set(text2.lower().split())

        if not tokens1 or not tokens2:
            return 0.0

        # Jaccard similarity
        intersection = tokens1.intersection(tokens2)
        union = tokens1.union(tokens2)

        return len(intersection) / len(union) if union else 0.0