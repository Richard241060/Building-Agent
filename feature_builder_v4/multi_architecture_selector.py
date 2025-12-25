"""Multi-architecture generation and selection."""

from typing import List, Tuple, Optional
from datetime import datetime
from anthropic import Anthropic

from .models import Architecture, ArchitectureScore
from .architecture_scorer import ArchitectureScorer
from .selection_strategies import best_score_strategy


class MultiArchitectureSelector:
    """
    Generates and selects best architecture from multiple candidates.

    Usage:
        selector = MultiArchitectureSelector(client, model='claude-3-5-haiku-20241022')
        architectures = selector.generate_architectures(prompt, n=3)
        scored = selector.score_architectures(architectures)
        best = selector.select_best(scored)
    """

    def __init__(
        self,
        client: Anthropic,
        model: str = 'claude-3-5-haiku-20241022',
        scorer: Optional[ArchitectureScorer] = None
    ):
        """
        Initialize selector.

        Args:
            client: Anthropic API client
            model: Model to use for generation (Haiku for cost efficiency)
            scorer: Optional custom scorer (creates default if None)
        """
        self.client = client
        self.model = model
        self.scorer = scorer or ArchitectureScorer()
        self.architectures_generated = 0
        self.total_tokens = 0
        self.total_cost = 0.0

    def generate_architectures(
        self,
        prompt: str,
        n: int = 3,
        max_tokens: int = 2048
    ) -> List[Architecture]:
        """
        Generate N architecture variants.

        Args:
            prompt: Feature description
            n: Number of architectures to generate (1-20)
            max_tokens: Max tokens per architecture

        Returns:
            List of Architecture objects

        Raises:
            ValueError: If n is not between 1 and 20
        """
        if not 1 <= n <= 20:
            raise ValueError(f"n must be between 1 and 20, got {n}")

        architectures = []

        # SCORING CRITERIA - transparent to Claude for self-optimization
        scoring_info = """Your architecture will be scored on:
1. COMPLETENESS (25%): All features covered, error handling, validation
2. CLARITY (20%): Clear structure, well-defined components, organized
3. MODULARITY (25%): Separate files, single responsibility, reusable
4. TESTABILITY (10%): Easy to test, mockable, isolated
5. SECURITY (10%): Input validation, error handling, safe operations
6. MAINTAINABILITY (10%): Readable, documented, scalable

KEYWORDS that boost scores:
- "separate components" / "separate files" → Modularity +20
- "error handling" / "validation" → Completeness +10, Security +20
- "testable" / "unit tests" → Testability +20
- "clear separation" / "organized" → Clarity +20
- "documented" / "comments" → Maintainability +15"""

        # VARIATION HINTS - soft suggestions for diversity
        variation_hints = [
            "Focus on maximum modularity with many small files",
            "Balance simplicity and structure",
            "Emphasize testability and clear interfaces",
            "Prioritize security and validation",
            "Optimize for maintainability and documentation",
            "Create highly reusable components",
            "Design for extensibility and plugins",
            "Minimize files while keeping clarity",
            "Maximize separation of concerns",
            "Balance all scoring criteria equally"
        ]

        for i in range(n):
            hint = variation_hints[i % len(variation_hints)]
            print(f"  [Arch {i+1}/{n}] Generating... (Variation {i+1})")

            # Meta-optimization prompt
            arch_prompt = f"""Plan architecture for this feature:

{prompt}

{scoring_info}

VARIATION GOAL: {hint}

Your task: Design an architecture that scores as HIGH as possible!
Be creative and strategic in how you structure components, files, and descriptions.
Use keywords that demonstrate good architecture principles.

Provide:
1. Component list (with responsibilities)
2. File structure (directories and files with purposes)
3. Dependencies
4. Key architecture decisions
5. Estimated complexity

Format: Clear, detailed, keyword-rich description."""

            response = self.client.messages.create(
                model=self.model,
                max_tokens=max_tokens,
                temperature=1.0,  # Maximum creativity for diverse architectures
                messages=[{"role": "user", "content": arch_prompt}]
            )

            # Extract response
            content = response.content[0].text
            input_tokens = response.usage.input_tokens
            output_tokens = response.usage.output_tokens

            # Track metrics
            self.architectures_generated += 1
            self.total_tokens += input_tokens + output_tokens

            # Calculate cost (Haiku pricing)
            input_cost = (input_tokens / 1_000_000) * 0.80
            output_cost = (output_tokens / 1_000_000) * 4.00
            cost = input_cost + output_cost
            self.total_cost += cost

            # Parse architecture (simple parsing for Phase 1)
            arch = Architecture(
                description=content,
                components=self._extract_components(content),
                file_structure=self._extract_file_structure(content),
                dependencies=self._extract_dependencies(content),
                estimated_complexity=self._extract_complexity(content),
                tokens=output_tokens,
                timestamp=datetime.now(),
                raw_response=content
            )

            architectures.append(arch)
            print(f"      Tokens: {output_tokens}, Cost: ${cost:.4f}")

        return architectures

    def score_architectures(
        self,
        architectures: List[Architecture]
    ) -> List[Tuple[Architecture, ArchitectureScore]]:
        """
        Score all architectures.

        Args:
            architectures: List of Architecture objects

        Returns:
            List of (Architecture, ArchitectureScore) tuples
        """
        scored = []

        for i, arch in enumerate(architectures):
            print(f"  [Arch {i+1}] Scoring...")
            score = self.scorer.score_architecture(arch)
            scored.append((arch, score))
            print(f"      Total: {score.weighted_total:.1f}/100")
            print(f"      - Completeness: {score.completeness:.1f}")
            print(f"      - Clarity: {score.clarity:.1f}")
            print(f"      - Modularity: {score.modularity:.1f}")

        return scored

    def select_best(
        self,
        scored_architectures: List[Tuple[Architecture, ArchitectureScore]],
        strategy: str = 'best'
    ) -> Tuple[Architecture, ArchitectureScore]:
        """
        Select best architecture using specified strategy.

        Args:
            scored_architectures: List of (Architecture, Score) tuples
            strategy: Selection strategy ('best', 'balanced', 'weighted')

        Returns:
            (Architecture, ArchitectureScore) tuple

        Raises:
            ValueError: If strategy is unknown
        """
        from .selection_strategies import (
            best_score_strategy,
            balanced_strategy,
            weighted_strategy
        )

        strategies = {
            'best': best_score_strategy,
            'balanced': balanced_strategy,
            'weighted': weighted_strategy
        }

        if strategy not in strategies:
            raise ValueError(f"Unknown strategy: {strategy}. Choose from: {list(strategies.keys())}")

        return strategies[strategy](scored_architectures)

    def _extract_components(self, text: str) -> List[str]:
        """
        Extract component names from architecture text.

        Args:
            text: Architecture description

        Returns:
            List of component names
        """
        components = []
        for line in text.split('\n'):
            line_lower = line.lower()
            if 'component' in line_lower or 'class' in line_lower:
                # Extract component name
                parts = line.split(':')
                if len(parts) >= 2:
                    comp = parts[0].strip('- ').strip()
                    if comp:
                        components.append(comp)
        return components if components else ['main']

    def _extract_file_structure(self, text: str) -> dict:
        """
        Extract file structure from architecture text.

        Args:
            text: Architecture description

        Returns:
            Dictionary mapping directories to files
        """
        # Simple extraction for Phase 1
        structure = {}
        lines = text.split('\n')

        for line in lines:
            if '.py' in line or '.yaml' in line or '.json' in line:
                # Extract filename
                words = line.split()
                for word in words:
                    if '.' in word and not word.startswith('.'):
                        if 'src' not in structure:
                            structure['src'] = []
                        structure['src'].append(word.strip('`,.:;()[]{}'))

        return structure if structure else {'src': ['main.py']}

    def _extract_dependencies(self, text: str) -> List[str]:
        """
        Extract dependencies from architecture text.

        Args:
            text: Architecture description

        Returns:
            List of dependency names
        """
        deps = []
        for line in text.split('\n'):
            line_lower = line.lower()
            if 'dependency' in line_lower or 'require' in line_lower or 'import' in line_lower:
                # Extract potential package names
                words = line.split()
                for word in words:
                    word_clean = word.strip('`,.:;()[]{}')
                    if len(word_clean) > 2 and word_clean.isalnum():
                        deps.append(word_clean)

        return deps if deps else []

    def _extract_complexity(self, text: str) -> str:
        """
        Extract complexity estimation from architecture text.

        Args:
            text: Architecture description

        Returns:
            Complexity level ('low', 'medium', or 'high')
        """
        text_lower = text.lower()
        if 'high complexity' in text_lower or 'complex' in text_lower:
            return 'high'
        elif 'low complexity' in text_lower or 'simple' in text_lower:
            return 'low'
        return 'medium'

    def get_stats(self) -> dict:
        """
        Get generation statistics.

        Returns:
            Dictionary with generation metrics
        """
        return {
            'architectures_generated': self.architectures_generated,
            'total_tokens': self.total_tokens,
            'total_cost': self.total_cost,
            'avg_tokens_per_arch': self.total_tokens / max(self.architectures_generated, 1),
            'avg_cost_per_arch': self.total_cost / max(self.architectures_generated, 1)
        }