"""
Data models for Feature Builder V4 Multi-Architecture Selection.

This module defines the core data structures used throughout the
multi-architecture selection process.
"""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Dict, List, Optional


@dataclass
class Architecture:
    """
    Represents a generated architecture for a feature.

    Attributes:
        description: Full architecture text from LLM
        components: List of component names
        file_structure: Dict mapping directories to file lists
        dependencies: List of external dependencies
        estimated_complexity: Complexity assessment (low/medium/high)
        tokens: Token count of architecture description
        timestamp: When this architecture was generated
        raw_response: Original LLM response for debugging
    """
    description: str
    components: List[str]
    file_structure: Dict[str, List[str]]
    dependencies: List[str]
    estimated_complexity: str
    tokens: int
    timestamp: datetime
    raw_response: str = ""

    def __post_init__(self):
        """Validate architecture data."""
        if not self.description:
            raise ValueError("Architecture description cannot be empty")
        if self.tokens <= 0:
            raise ValueError("Token count must be positive")
        if self.estimated_complexity not in ['low', 'medium', 'high']:
            raise ValueError(f"Invalid complexity: {self.estimated_complexity}")


@dataclass
class ArchitectureScore:
    """
    Scoring result for an architecture.

    Each score is 0-100, with weighted total calculated based on
    configured weights.

    Attributes:
        completeness: How complete the architecture specification is
        clarity: How clear and unambiguous the architecture is
        modularity: How well separated concerns are
        testability: How easy it will be to test
        security: Security considerations coverage
        maintainability: How maintainable the design is
        weighted_total: Overall weighted score (0-100)
        breakdown: Detailed explanations for each score
        warnings: Any issues detected during scoring
    """
    completeness: float
    clarity: float
    modularity: float
    testability: float
    security: float
    maintainability: float
    weighted_total: float
    breakdown: Dict[str, str] = field(default_factory=dict)
    warnings: List[str] = field(default_factory=list)

    def __post_init__(self):
        """Validate scores are in valid range."""
        scores = [
            self.completeness,
            self.clarity,
            self.modularity,
            self.testability,
            self.security,
            self.maintainability,
            self.weighted_total
        ]
        for score in scores:
            if not 0 <= score <= 100:
                raise ValueError(f"Score {score} out of range [0, 100]")

    def get_score_dict(self) -> Dict[str, float]:
        """Get all scores as a dictionary."""
        return {
            'completeness': self.completeness,
            'clarity': self.clarity,
            'modularity': self.modularity,
            'testability': self.testability,
            'security': self.security,
            'maintainability': self.maintainability,
            'weighted_total': self.weighted_total
        }


@dataclass
class ScoringWeights:
    """
    Weights for architecture scoring criteria.

    All weights must sum to 1.0.
    """
    completeness: float = 0.25
    clarity: float = 0.20
    modularity: float = 0.20
    testability: float = 0.15
    security: float = 0.10
    maintainability: float = 0.10

    def __post_init__(self):
        """Validate weights sum to 1.0."""
        total = (
            self.completeness +
            self.clarity +
            self.modularity +
            self.testability +
            self.security +
            self.maintainability
        )
        if not 0.99 <= total <= 1.01:  # Allow small floating point error
            raise ValueError(f"Weights must sum to 1.0, got {total}")

    def to_dict(self) -> Dict[str, float]:
        """Convert weights to dictionary."""
        return {
            'completeness': self.completeness,
            'clarity': self.clarity,
            'modularity': self.modularity,
            'testability': self.testability,
            'security': self.security,
            'maintainability': self.maintainability
        }


@dataclass
class ArchitectureComparison:
    """
    Comparison data for multiple architectures.

    Used for generating comparison reports.
    """
    n_architectures: int
    selection_strategy: str
    selected_index: int
    architectures: List[Dict]
    timestamp: datetime
    total_cost: float = 0.0
    total_time: float = 0.0

    def get_selected_architecture(self) -> Optional[Dict]:
        """Get the selected architecture data."""
        if 0 <= self.selected_index < len(self.architectures):
            return self.architectures[self.selected_index]
        return None
