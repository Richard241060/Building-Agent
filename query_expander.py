"""
Query expansion logic for multi-hop retrieval.
"""

import re
from collections import Counter
from typing import List, Dict, Any, Set, Optional
import math


class QueryExpander:
    """
    Expands queries using semantic enrichment from previous results.

    Implements three expansion strategies:
    1. KeyTerm: Extract salient terms using TF-IDF
    2. Semantic: Add contextually related terms
    3. Hybrid: Combination of both approaches

    Attributes:
        expansion_strategy: Strategy to use ('semantic', 'keyterm', 'hybrid')
        max_expansion_terms: Maximum number of terms to add
        stop_words: Common words to exclude from expansion
    """

    # Common English stop words to exclude
    STOP_WORDS: Set[str] = {
        "a", "an", "and", "are", "as", "at", "be", "by", "for", "from",
        "has", "he", "in", "is", "it", "its", "of", "on", "that", "the",
        "to", "was", "will", "with", "der", "die", "das", "und", "ist",
        "ein", "eine", "für", "von", "auf", "mit", "dem", "den", "des"
    }

    def __init__(
        self,
        expansion_strategy: str = "semantic",
        max_expansion_terms: int = 5,
        stop_words: Optional[Set[str]] = None
    ):
        """
        Initialize query expander.

        Args:
            expansion_strategy: Strategy for expansion ('semantic', 'keyterm', 'hybrid')
            max_expansion_terms: Maximum number of terms to add
            stop_words: Custom stop words (uses default if None)
        """
        if expansion_strategy not in ["semantic", "keyterm", "hybrid"]:
            raise ValueError(f"Invalid expansion strategy: {expansion_strategy}")

        self.expansion_strategy = expansion_strategy
        self.max_expansion_terms = max_expansion_terms
        self.stop_words = stop_words if stop_words is not None else self.STOP_WORDS

        # Cache for term frequencies
        self._term_cache: Dict[str, float] = {}

    def expand_query(
        self,
        original_query: str,
        previous_results: List[Dict[str, Any]],
        hop_number: int
    ) -> str:
        """
        Expand query based on previous results.

        Args:
            original_query: Initial user query
            previous_results: Results from previous hops
            hop_number: Current hop number (1-indexed)

        Returns:
            Expanded query string

        Example:
            >>> expander = QueryExpander()
            >>> results = [{"text": "Vereinbarung über Code Rosebud"}]
            >>> expanded = expander.expand_query("Geheimwort", results, 2)
            >>> print(expanded)
            'Geheimwort Vereinbarung Code Rosebud'
        """
        if not previous_results:
            return original_query

        # Extract expansion terms based on strategy
        if self.expansion_strategy == "keyterm":
            expansion_terms = self._extract_key_terms(previous_results)
        elif self.expansion_strategy == "semantic":
            expansion_terms = self._extract_semantic_terms(
                original_query, previous_results
            )
        else:  # hybrid
            key_terms = self._extract_key_terms(previous_results)
            semantic_terms = self._extract_semantic_terms(
                original_query, previous_results
            )
            # Merge and deduplicate
            expansion_terms = list(dict.fromkeys(key_terms + semantic_terms))

        # Limit to max_expansion_terms
        expansion_terms = expansion_terms[:self.max_expansion_terms]

        # Filter out terms already in query
        original_terms_lower = set(original_query.lower().split())
        expansion_terms = [
            term for term in expansion_terms
            if term.lower() not in original_terms_lower
        ]

        # Build expanded query
        if expansion_terms:
            expanded_query = f"{original_query} {' '.join(expansion_terms)}"
        else:
            expanded_query = original_query

        return expanded_query.strip()

    def _extract_key_terms(
        self,
        documents: List[Dict[str, Any]],
        top_n: Optional[int] = None
    ) -> List[str]:
        """
        Extract key terms using TF-IDF-like scoring.

        Args:
            documents: List of document dictionaries
            top_n: Number of top terms to return (uses max_expansion_terms if None)

        Returns:
            List of key terms sorted by importance
        """
        if top_n is None:
            top_n = self.max_expansion_terms

        # Collect all text
        all_text = []
        for doc in documents:
            if "text" in doc:
                all_text.append(doc["text"])
            elif "content" in doc:
                all_text.append(doc["content"])
            elif "document" in doc:
                all_text.append(doc["document"])

        if not all_text:
            return []

        # Tokenize and count terms
        term_frequencies = Counter()
        document_frequencies = Counter()

        for text in all_text:
            terms = self._tokenize(text)
            term_frequencies.update(terms)
            document_frequencies.update(set(terms))

        # Calculate TF-IDF scores
        num_documents = len(all_text)
        term_scores = {}

        for term, tf in term_frequencies.items():
            if term.lower() in self.stop_words or len(term) < 3:
                continue

            # TF: term frequency
            tf_score = tf / sum(term_frequencies.values())

            # IDF: inverse document frequency
            df = document_frequencies[term]
            idf_score = math.log(num_documents / df) if df > 0 else 0

            # TF-IDF score
            term_scores[term] = tf_score * idf_score

        # Sort by score and return top N
        sorted_terms = sorted(
            term_scores.items(),
            key=lambda x: x[1],
            reverse=True
        )

        return [term for term, score in sorted_terms[:top_n]]

    def _extract_semantic_terms(
        self,
        query: str,
        documents: List[Dict[str, Any]]
    ) -> List[str]:
        """
        Extract semantically related terms from context.

        Args:
            query: Original query
            documents: Retrieved documents

        Returns:
            List of semantically related terms
        """
        # Get key terms first
        key_terms = self._extract_key_terms(documents)

        # For each key term, find nearby terms in context
        contextual_terms = []

        for doc in documents:
            text = self._get_document_text(doc)
            if not text:
                continue

            # Find query term positions
            text_lower = text.lower()
            query_terms = self._tokenize(query)

            for query_term in query_terms:
                # Find occurrences of query term
                pattern = re.compile(r'\b' + re.escape(query_term.lower()) + r'\b')
                matches = pattern.finditer(text_lower)

                for match in matches:
                    # Get context window around match (±50 characters)
                    start = max(0, match.start() - 50)
                    end = min(len(text), match.end() + 50)
                    context = text[start:end]

                    # Extract terms from context
                    context_terms = self._tokenize(context)
                    contextual_terms.extend(context_terms)

        # Count and rank contextual terms
        term_counts = Counter(contextual_terms)

        # Filter and sort
        filtered_terms = [
            term for term, count in term_counts.items()
            if term.lower() not in self.stop_words
            and len(term) >= 3
            and term not in self._tokenize(query)
        ]

        # Sort by frequency
        sorted_terms = sorted(
            filtered_terms,
            key=lambda t: term_counts[t],
            reverse=True
        )

        return sorted_terms[:self.max_expansion_terms]

    def _tokenize(self, text: str) -> List[str]:
        """
        Tokenize text into words.

        Args:
            text: Input text

        Returns:
            List of tokens
        """
        # Simple word tokenization
        tokens = re.findall(r'\b[a-zA-ZäöüÄÖÜß]+\b', text)
        return [token for token in tokens if len(token) >= 2]

    def _get_document_text(self, doc: Dict[str, Any]) -> str:
        """
        Extract text from document dictionary.

        Args:
            doc: Document dictionary

        Returns:
            Text content
        """
        for key in ["text", "content", "document", "page_content"]:
            if key in doc:
                return str(doc[key])
        return ""

    def get_semantic_neighbors(
        self,
        term: str,
        context: str,
        max_neighbors: int = 5
    ) -> List[str]:
        """
        Get semantically related terms based on context.

        Args:
            term: Term to find neighbors for
            context: Context text
            max_neighbors: Maximum number of neighbors

        Returns:
            List of related terms
        """
        # Find term in context
        context_lower = context.lower()
        term_lower = term.lower()

        if term_lower not in context_lower:
            return []

        # Get surrounding text
        pattern = re.compile(r'\b' + re.escape(term_lower) + r'\b')
        matches = pattern.finditer(context_lower)

        neighbors = []
        for match in matches:
            # Extract window around term
            start = max(0, match.start() - 100)
            end = min(len(context), match.end() + 100)
            window = context[start:end]

            # Extract terms from window
            terms = self._tokenize(window)
            neighbors.extend(terms)

        # Count and filter
        term_counts = Counter(neighbors)
        filtered = [
            t for t, c in term_counts.items()
            if t.lower() != term_lower
            and t.lower() not in self.stop_words
            and len(t) >= 3
        ]

        # Sort by frequency
        sorted_neighbors = sorted(
            filtered,
            key=lambda t: term_counts[t],
            reverse=True
        )

        return sorted_neighbors[:max_neighbors]