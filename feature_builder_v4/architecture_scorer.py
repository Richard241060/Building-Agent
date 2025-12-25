"""Architecture scoring system."""

from typing import Optional

from .models import Architecture, ArchitectureScore, ScoringWeights
from .scoring_criteria import (
    score_completeness,
    score_clarity,
    score_modularity,
    score_testability,
    score_security,
    score_maintainability
)


class ArchitectureScorer:
    """
    Scores architectures on multiple criteria.

    Usage:
        scorer = ArchitectureScorer()
        score = scorer.score_architecture(architecture)
    """

    def __init__(self, weights: Optional[ScoringWeights] = None):
        """
        Initialize scorer.

        Args:
            weights: Optional custom weights (uses default if None)
        """
        self.weights = weights or ScoringWeights()

    def score_architecture(self, arch: Architecture) -> ArchitectureScore:
        """
        Score an architecture on all criteria.

        Args:
            arch: Architecture to score

        Returns:
            ArchitectureScore with all scores and breakdown
        """
        # Calculate individual scores
        completeness = score_completeness(arch)
        clarity = score_clarity(arch)
        modularity = score_modularity(arch)
        testability = score_testability(arch)
        security = score_security(arch)
        maintainability = score_maintainability(arch)

        # Calculate weighted total
        weighted_total = (
            completeness * self.weights.completeness +
            clarity * self.weights.clarity +
            modularity * self.weights.modularity +
            testability * self.weights.testability +
            security * self.weights.security +
            maintainability * self.weights.maintainability
        )

        # Build breakdown
        breakdown = {
            'completeness': f"Score: {completeness:.1f}/100 (weight: {self.weights.completeness:.2f})",
            'clarity': f"Score: {clarity:.1f}/100 (weight: {self.weights.clarity:.2f})",
            'modularity': f"Score: {modularity:.1f}/100 (weight: {self.weights.modularity:.2f})",
            'testability': f"Score: {testability:.1f}/100 (weight: {self.weights.testability:.2f})",
            'security': f"Score: {security:.1f}/100 (weight: {self.weights.security:.2f})",
            'maintainability': f"Score: {maintainability:.1f}/100 (weight: {self.weights.maintainability:.2f})",
            'weighted_total': f"Total: {weighted_total:.1f}/100"
        }

        return ArchitectureScore(
            completeness=completeness,
            clarity=clarity,
            modularity=modularity,
            testability=testability,
            security=security,
            maintainability=maintainability,
            weighted_total=weighted_total,
            breakdown=breakdown
        )

    def set_weights(self, weights: ScoringWeights) -> None:
        """
        Update scoring weights.

        Args:
            weights: New weights to use
        """
        self.weights = weights

    def get_weights(self) -> ScoringWeights:
        """
        Get current scoring weights.

        Returns:
            Current ScoringWeights instance
        """
        return self.weights