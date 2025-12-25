"""Architecture selection strategies."""

from typing import List, Tuple
import statistics

from .models import Architecture, ArchitectureScore


def best_score_strategy(
    scored_architectures: List[Tuple[Architecture, ArchitectureScore]]
) -> Tuple[Architecture, ArchitectureScore]:
    """
    Select architecture with highest weighted total score.

    Simple and effective for most cases.

    Args:
        scored_architectures: List of (Architecture, ArchitectureScore) tuples

    Returns:
        (Architecture, ArchitectureScore) tuple with highest score

    Raises:
        ValueError: If scored_architectures is empty
    """
    if not scored_architectures:
        raise ValueError("scored_architectures cannot be empty")

    return max(scored_architectures, key=lambda x: x[1].weighted_total)


def balanced_strategy(
    scored_architectures: List[Tuple[Architecture, ArchitectureScore]]
) -> Tuple[Architecture, ArchitectureScore]:
    """
    Select architecture with most balanced scores.

    Prefers no weak areas over high peaks.

    Args:
        scored_architectures: List of (Architecture, ArchitectureScore) tuples

    Returns:
        (Architecture, ArchitectureScore) tuple with most balanced scores

    Raises:
        ValueError: If scored_architectures is empty
    """
    if not scored_architectures:
        raise ValueError("scored_architectures cannot be empty")

    def balance_score(item: Tuple[Architecture, ArchitectureScore]) -> float:
        arch, score = item
        scores = [
            score.completeness,
            score.clarity,
            score.modularity,
            score.testability,
            score.security,
            score.maintainability
        ]
        # Lower std dev = more balanced
        # Add weighted total as primary factor, subtract std dev penalty
        if len(scores) > 1:
            std_dev = statistics.stdev(scores)
            return score.weighted_total - (std_dev * 0.5)
        return score.weighted_total

    return max(scored_architectures, key=balance_score)


def weighted_strategy(
    scored_architectures: List[Tuple[Architecture, ArchitectureScore]]
) -> Tuple[Architecture, ArchitectureScore]:
    """
    Consider score distribution, not just total.

    Penalizes extreme imbalances and low individual scores.

    Args:
        scored_architectures: List of (Architecture, ArchitectureScore) tuples

    Returns:
        (Architecture, ArchitectureScore) tuple with best weighted score

    Raises:
        ValueError: If scored_architectures is empty
    """
    if not scored_architectures:
        raise ValueError("scored_architectures cannot be empty")

    def weighted_score(item: Tuple[Architecture, ArchitectureScore]) -> float:
        arch, score = item
        # Penalize if any score < 50
        scores = [
            score.completeness,
            score.clarity,
            score.modularity,
            score.testability,
            score.security,
            score.maintainability
        ]
        penalty = sum(max(0, 50 - s) for s in scores)
        return score.weighted_total - penalty

    return max(scored_architectures, key=weighted_score)