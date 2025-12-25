"""
Core multi-hop retrieval engine.
"""

import time
from dataclasses import dataclass, field
from typing import List, Dict, Any, Optional
import logging

from config import MultiHopConfig
from query_expander import QueryExpander
from result_synthesizer import ResultSynthesizer


# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@dataclass
class HopResult:
    """
    Result from a single retrieval hop.

    Attributes:
        hop_number: Hop number (1-indexed)
        query: Query used for this hop
        documents: Retrieved documents
        distances: Distance/similarity scores for documents
        metadata: Additional metadata about the hop
        confidence: Confidence score for this hop (0.0-1.0)
    """
    hop_number: int
    query: str
    documents: List[Dict[str, Any]]
    distances: List[float]
    metadata: Dict[str, Any]
    confidence: float

    def __post_init__(self):
        """Validate hop result data."""
        if self.hop_number < 1:
            raise ValueError("hop_number must be at least 1")

        if not 0.0 <= self.confidence <= 1.0:
            raise ValueError("confidence must be between 0.0 and 1.0")

        if len(self.documents) != len(self.distances):
            raise ValueError("documents and distances must have same length")


@dataclass
class MultiHopResult:
    """
    Final result from multi-hop retrieval.

    Attributes:
        documents: Final ranked list of documents
        total_hops: Total number of hops executed
        hop_history: History of all hop results
        final_confidence: Final confidence score
        execution_time: Total execution time in seconds
        metadata: Additional metadata
    """
    documents: List[Dict[str, Any]]
    total_hops: int
    hop_history: List[HopResult]
    final_confidence: float
    execution_time: float
    metadata: Dict[str, Any] = field(default_factory=dict)

    def __post_init__(self):
        """Validate multi-hop result."""
        if self.total_hops < 1:
            raise ValueError("total_hops must be at least 1")

        if not 0.0 <= self.final_confidence <= 1.0:
            raise ValueError("final_confidence must be between 0.0 and 1.0")

        if self.execution_time < 0:
            raise ValueError("execution_time cannot be negative")


class MultiHopEngine:
    """
    Orchestrates multi-hop retrieval with configurable depth.

    The engine executes iterative retrieval steps, expanding queries
    based on previously retrieved results to improve recall rate.

    Attributes:
        memory_collection: ChromaDB collection for queries
        config: Configuration for multi-hop retrieval
        query_expander: Query expansion component
        result_synthesizer: Result synthesis component
    """

    def __init__(
        self,
        memory_collection: Any,
        config: Optional[MultiHopConfig] = None,
        query_expander: Optional[QueryExpander] = None,
        result_synthesizer: Optional[ResultSynthesizer] = None
    ):
        """
        Initialize multi-hop engine.

        Args:
            memory_collection: ChromaDB collection or similar
            config: Multi-hop configuration (uses default if None)
            query_expander: Custom query expander (creates default if None)
            result_synthesizer: Custom result synthesizer (creates default if None)
        """
        self.memory_collection = memory_collection
        self.config = config or MultiHopConfig()

        # Initialize components
        self.query_expander = query_expander or QueryExpander(
            expansion_strategy=self.config.expansion_strategy,
            max_expansion_terms=self.config.max_expansion_terms
        )

        self.result_synthesizer = result_synthesizer or ResultSynthesizer(
            deduplication_threshold=self.config.deduplication_threshold,
            ranking_strategy=self.config.ranking_strategy
        )

        # Result cache
        self._cache: Dict[str, MultiHopResult] = {}

    def retrieve(
        self,
        query: str,
        metadata_filter: Optional[Dict[str, Any]] = None
    ) -> MultiHopResult:
        """
        Execute multi-hop retrieval.

        Algorithm:
        1. Execute initial query → get hop_1_results
        2. Extract key terms from hop_1_results
        3. Expand query with key terms → get hop_2_results
        4. Refine based on both result sets → get hop_3_results
        5. Synthesize all results into ranked list

        Args:
            query: Initial user query
            metadata_filter: Optional metadata filtering

        Returns:
            MultiHopResult with merged results and provenance

        Example:
            >>> engine = MultiHopEngine(collection)
            >>> result = engine.retrieve("Geheimwort")
            >>> print(f"Found {len(result.documents)} docs in {result.total_hops} hops")
            >>> print(f"Confidence: {result.final_confidence:.2f}")
        """
        start_time = time.time()

        # Check cache
        cache_key = self._get_cache_key(query, metadata_filter)
        if self.config.enable_caching and cache_key in self._cache:
            logger.info(f"Retrieved from cache: {query}")
            return self._cache[cache_key]

        logger.info(f"Starting multi-hop retrieval for query: '{query}'")

        # Execute hops
        hop_results: List[HopResult] = []
        current_query = query
        previous_results: List[Dict[str, Any]] = []

        for hop_num in range(1, self.config.max_hops + 1):
            logger.info(f"Executing hop {hop_num}/{self.config.max_hops}")

            # Execute hop
            hop_result = self._execute_hop(
                query=current_query,
                hop_number=hop_num,
                previous_results=previous_results,
                metadata_filter=metadata_filter
            )

            hop_results.append(hop_result)

            # Check if we should continue
            if not self._should_continue(hop_results):
                logger.info(
                    f"Stopping early at hop {hop_num} "
                    f"(confidence: {hop_result.confidence:.2f})"
                )
                break

            # Prepare for next hop
            previous_results.extend(hop_result.documents)
            current_query = self.query_expander.expand_query(
                original_query=query,
                previous_results=previous_results,
                hop_number=hop_num + 1
            )

            logger.info(f"Expanded query for hop {hop_num + 1}: '{current_query}'")

        # Synthesize results
        logger.info("Synthesizing results from all hops")
        final_documents = self.result_synthesizer.synthesize(
            hop_results=hop_results,
            original_query=query
        )

        # Calculate final confidence
        final_confidence = self._calculate_final_confidence(hop_results)

        # Create result
        execution_time = time.time() - start_time
        result = MultiHopResult(
            documents=final_documents,
            total_hops=len(hop_results),
            hop_history=hop_results,
            final_confidence=final_confidence,
            execution_time=execution_time,
            metadata={
                "original_query": query,
                "final_query": current_query,
                "metadata_filter": metadata_filter,
                "config": self.config.to_dict()
            }
        )

        # Cache result
        if self.config.enable_caching:
            self._cache[cache_key] = result

        logger.info(
            f"Multi-hop retrieval completed: {len(final_documents)} documents, "
            f"{len(hop_results)} hops, {execution_time:.2f}s, "
            f"confidence: {final_confidence:.2f}"
        )

        return result

    def _execute_hop(
        self,
        query: str,
        hop_number: int,
        previous_results: List[Dict[str, Any]],
        metadata_filter: Optional[Dict[str, Any]] = None
    ) -> HopResult:
        """
        Execute single retrieval hop.

        Args:
            query: Query for this hop
            hop_number: Current hop number (1-indexed)
            previous_results: Results from previous hops
            metadata_filter: Optional metadata filter

        Returns:
            HopResult containing documents and metadata
        """
        hop_start_time = time.time()

        try:
            # Query the collection
            results = self._query_collection(
                query=query,
                n_results=self.config.results_per_hop,
                metadata_filter=metadata_filter
            )

            # Extract documents and distances
            documents = results.get("documents", [[]])[0]
            distances = results.get("distances", [[]])[0]
            metadatas = results.get("metadatas", [[]])[0]

            # Convert to document dictionaries
            doc_dicts = []
            for i, doc in enumerate(documents):
                doc_dict = {
                    "text": doc,
                    "distance": distances[i] if i < len(distances) else 1.0,
                }
                if i < len(metadatas) and metadatas[i]:
                    doc_dict["metadata"] = metadatas[i]
                doc_dicts.append(doc_dict)

            # Calculate confidence for this hop
            confidence = self._calculate_hop_confidence(
                documents=doc_dicts,
                distances=distances,
                previous_results=previous_results
            )

            # Create hop result
            hop_result = HopResult(
                hop_number=hop_number,
                query=query,
                documents=doc_dicts,
                distances=distances,
                metadata={
                    "execution_time": time.time() - hop_start_time,
                    "num_results": len(doc_dicts)
                },
                confidence=confidence
            )

            return hop_result

        except Exception as e:
            logger.error(f"Error executing hop {hop_number}: {str(e)}")
            # Return empty hop result
            return HopResult(
                hop_number=hop_number,
                query=query,
                documents=[],
                distances=[],
                metadata={"error": str(e)},
                confidence=0.0
            )

    def _query_collection(
        self,
        query: str,
        n_results: int,
        metadata_filter: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Query the memory collection.

        Args:
            query: Query string
            n_results: Number of results to retrieve
            metadata_filter: Optional metadata filter

        Returns:
            Query results
        """
        query_params = {
            "query_texts": [query],
            "n_results": n_results
        }

        if metadata_filter:
            query_params["where"] = metadata_filter

        return self.memory_collection.query(**query_params)

    def _should_continue(self, hop_results: List[HopResult]) -> bool:
        """
        Determine if additional hop is needed.

        Logic:
        - Continue if: confidence < min_confidence AND hops < max_hops
        - Stop if: high confidence OR max hops reached OR no improvement

        Args:
            hop_results: Results from all hops so far

        Returns:
            True if should continue, False otherwise
        """
        if not hop_results:
            return True

        latest_hop = hop_results[-1]

        # Stop if max hops reached
        if latest_hop.hop_number >= self.config.max_hops:
            return False

        # Stop if confidence is high enough
        if latest_hop.confidence >= self.config.min_confidence:
            return False

        # Stop if no results found
        if not latest_hop.documents:
            return False

        # Check for improvement if we have multiple hops
        if len(hop_results) >= 2:
            previous_hop = hop_results[-2]
            improvement = latest_hop.confidence - previous_hop.confidence

            # Stop if no significant improvement
            if improvement < self.config.min_improvement_threshold:
                logger.info(
                    f"No significant improvement: {improvement:.3f} < "
                    f"{self.config.min_improvement_threshold}"
                )
                return False

        return True

    def _calculate_hop_confidence(
        self,
        documents: List[Dict[str, Any]],
        distances: List[float],
        previous_results: List[Dict[str, Any]]
    ) -> float:
        """
        Calculate confidence score for a hop.

        Args:
            documents: Retrieved documents
            distances: Distance scores
            previous_results: Results from previous hops

        Returns:
            Confidence score (0.0-1.0)
        """
        if not documents or not distances:
            return 0.0

        # Base confidence on average distance (lower is better)
        avg_distance = sum(distances) / len(distances)

        # Convert distance to confidence (assuming distance is 0-2 range)
        # Lower distance = higher confidence
        distance_confidence = max(0.0, 1.0 - (avg_distance / 2.0))

        # Bonus for finding new documents
        if previous_results:
            new_doc_ratio = self._calculate_new_document_ratio(
                documents, previous_results
            )
            novelty_bonus = new_doc_ratio * 0.2  # Up to 20% bonus
        else:
            novelty_bonus = 0.0

        # Combine scores
        confidence = min(1.0, distance_confidence + novelty_bonus)

        return confidence

    def _calculate_new_document_ratio(
        self,
        current_docs: List[Dict[str, Any]],
        previous_docs: List[Dict[str, Any]]
    ) -> float:
        """
        Calculate ratio of new documents vs. previous results.

        Args:
            current_docs: Documents from current hop
            previous_docs: Documents from previous hops

        Returns:
            Ratio of new documents (0.0-1.0)
        """
        if not current_docs:
            return 0.0

        # Extract texts for comparison
        current_texts = {self._get_doc_text(doc) for doc in current_docs}
        previous_texts = {self._get_doc_text(doc) for doc in previous_docs}

        # Count new documents
        new_docs = current_texts - previous_texts

        return len(new_docs) / len(current_docs)

    def _calculate_final_confidence(self, hop_results: List[HopResult]) -> float:
        """
        Calculate final confidence from all hops.

        Args:
            hop_results: Results from all hops

        Returns:
            Final confidence score (0.0-1.0)
        """
        if not hop_results:
            return 0.0

        # Use maximum confidence across all hops
        max_confidence = max(hop.confidence for hop in hop_results)

        # Bonus for multiple successful hops
        successful_hops = sum(1 for hop in hop_results if hop.confidence > 0.5)
        multi_hop_bonus = (successful_hops - 1) * 0.05 if successful_hops > 1 else 0.0

        return min(1.0, max_confidence + multi_hop_bonus)

    def _get_doc_text(self, doc: Dict[str, Any]) -> str:
        """Extract text from document."""
        for key in ["text", "content", "document", "page_content"]:
            if key in doc:
                return str(doc[key])
        return ""

    def _get_cache_key(
        self,
        query: str,
        metadata_filter: Optional[Dict[str, Any]]
    ) -> str:
        """Generate cache key for query."""
        filter_str = str(sorted(metadata_filter.items())) if metadata_filter else ""
        return f"{query}||{filter_str}"

    def clear_cache(self):
        """Clear the result cache."""
        self._cache.clear()
        logger.info("Cache cleared")