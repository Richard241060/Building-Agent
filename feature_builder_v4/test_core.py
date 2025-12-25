"""Basic tests for Phase 1 core functionality."""

import pytest
from datetime import datetime
from unittest.mock import Mock

from feature_builder_v4.models import Architecture, ArchitectureScore, ScoringWeights
from feature_builder_v4.architecture_scorer import ArchitectureScorer
from feature_builder_v4.scoring_criteria import (
    score_completeness,
    score_clarity,
    score_modularity,
    score_testability,
    score_security,
    score_maintainability
)
from feature_builder_v4.selection_strategies import (
    best_score_strategy,
    balanced_strategy,
    weighted_strategy
)
from feature_builder_v4.multi_architecture_selector import MultiArchitectureSelector


class TestScoringWeights:
    """Test scoring weights validation."""

    def test_weights_sum_to_one(self):
        """Test scoring weights validate correctly."""
        weights = ScoringWeights()
        total = sum([
            weights.completeness,
            weights.clarity,
            weights.modularity,
            weights.testability,
            weights.security,
            weights.maintainability
        ])
        assert 0.99 <= total <= 1.01, f"Weights sum to {total}, expected ~1.0"

    def test_custom_weights(self):
        """Test custom weights can be created."""
        weights = ScoringWeights(
            completeness=0.3,
            clarity=0.3,
            modularity=0.2,
            testability=0.1,
            security=0.05,
            maintainability=0.05
        )
        total = sum([
            weights.completeness,
            weights.clarity,
            weights.modularity,
            weights.testability,
            weights.security,
            weights.maintainability
        ])
        assert abs(total - 1.0) < 0.01


class TestArchitectureValidation:
    """Test architecture data validation."""

    def test_valid_architecture(self):
        """Test creating valid architecture."""
        arch = Architecture(
            description="Test architecture with components",
            components=["ComponentA"],
            file_structure={"src": ["main.py"]},
            dependencies=["pytest"],
            estimated_complexity="medium",
            tokens=100,
            timestamp=datetime.now()
        )
        assert arch.description == "Test architecture with components"
        assert len(arch.components) == 1

    def test_empty_description_fails(self):
        """Test empty description raises error."""
        with pytest.raises(ValueError):
            Architecture(
                description="",
                components=[],
                file_structure={},
                dependencies=[],
                estimated_complexity="medium",
                tokens=100,
                timestamp=datetime.now()
            )

    def test_architecture_with_raw_response(self):
        """Test architecture can store raw response."""
        arch = Architecture(
            description="Test",
            components=["A"],
            file_structure={},
            dependencies=[],
            estimated_complexity="low",
            tokens=50,
            timestamp=datetime.now(),
            raw_response="Raw LLM response here"
        )
        assert arch.raw_response == "Raw LLM response here"


class TestArchitectureScorer:
    """Test architecture scoring system."""

    def test_scoring_is_deterministic(self):
        """Test that same architecture gets same score."""
        arch = Architecture(
            description="Test architecture with components, dependencies, and error handling",
            components=["ComponentA", "ComponentB"],
            file_structure={"src": ["main.py", "utils.py"]},
            dependencies=["pytest", "anthropic"],
            estimated_complexity="medium",
            tokens=100,
            timestamp=datetime.now()
        )

        scorer = ArchitectureScorer()

        # Score twice
        score1 = scorer.score_architecture(arch)
        score2 = scorer.score_architecture(arch)

        # Should be identical
        assert score1.weighted_total == score2.weighted_total
        assert score1.completeness == score2.completeness
        assert score1.clarity == score2.clarity

    def test_scorer_with_custom_weights(self):
        """Test scorer accepts custom weights."""
        weights = ScoringWeights(
            completeness=0.5,
            clarity=0.5,
            modularity=0.0,
            testability=0.0,
            security=0.0,
            maintainability=0.0
        )
        scorer = ArchitectureScorer(weights=weights)

        arch = Architecture(
            description="Simple test",
            components=["A"],
            file_structure={},
            dependencies=[],
            estimated_complexity="low",
            tokens=50,
            timestamp=datetime.now()
        )

        score = scorer.score_architecture(arch)
        # With custom weights, only completeness and clarity matter
        expected = (score.completeness * 0.5) + (score.clarity * 0.5)
        assert abs(score.weighted_total - expected) < 0.1


class TestScoringCriteria:
    """Test individual scoring criteria."""

    def test_completeness_scoring(self):
        """Test completeness scoring logic."""
        arch_complete = Architecture(
            description="Architecture with components, dependencies, files, error handling, and tests",
            components=["A", "B", "C"],
            file_structure={"src": ["a.py", "b.py"]},
            dependencies=["pytest"],
            estimated_complexity="medium",
            tokens=100,
            timestamp=datetime.now()
        )

        arch_incomplete = Architecture(
            description="Basic architecture",
            components=[],
            file_structure={},
            dependencies=[],
            estimated_complexity="low",
            tokens=50,
            timestamp=datetime.now()
        )

        score_complete = score_completeness(arch_complete)
        score_incomplete = score_completeness(arch_incomplete)

        assert score_complete > score_incomplete
        assert score_complete > 70
        assert 0 <= score_incomplete <= 100

    def test_clarity_scoring(self):
        """Test clarity scoring logic."""
        arch_clear = Architecture(
            description="Clear architecture with main.py, utils.py, and config.yaml files",
            components=["Parser", "Validator", "Executor"],
            file_structure={"src": ["main.py"]},
            dependencies=["anthropic"],
            estimated_complexity="medium",
            tokens=150,
            timestamp=datetime.now()
        )

        score = score_clarity(arch_clear)
        assert score > 50
        assert 0 <= score <= 100

    def test_modularity_scoring(self):
        """Test modularity scoring logic."""
        arch_modular = Architecture(
            description="Modular architecture with interface abstraction and reusable utilities",
            components=["ServiceA", "ServiceB", "ServiceC", "Utils"],
            file_structure={"src": ["a.py", "b.py", "c.py"]},
            dependencies=[],
            estimated_complexity="medium",
            tokens=100,
            timestamp=datetime.now()
        )

        score = score_modularity(arch_modular)
        assert score > 60
        assert 0 <= score <= 100

    def test_testability_scoring(self):
        """Test testability scoring logic."""
        arch = Architecture(
            description="Architecture with test strategy, mock interfaces, and clear API methods",
            components=["Service", "Interface"],
            file_structure={"src": ["main.py"], "tests": ["test_main.py"]},
            dependencies=["pytest"],
            estimated_complexity="medium",
            tokens=100,
            timestamp=datetime.now()
        )

        score = score_testability(arch)
        assert score > 50
        assert 0 <= score <= 100

    def test_security_scoring(self):
        """Test security scoring logic."""
        arch = Architecture(
            description="Architecture with error handling, input validation, security checks, and logging",
            components=["Validator", "Logger"],
            file_structure={},
            dependencies=[],
            estimated_complexity="medium",
            tokens=100,
            timestamp=datetime.now()
        )

        score = score_security(arch)
        assert score > 70
        assert 0 <= score <= 100

    def test_maintainability_scoring(self):
        """Test maintainability scoring logic."""
        arch = Architecture(
            description="Architecture with config management, documentation, and extensible design",
            components=["Config", "Docs"],
            file_structure={"src": ["main.py"], "docs": ["README.md"]},
            dependencies=[],
            estimated_complexity="medium",
            tokens=100,
            timestamp=datetime.now()
        )

        score = score_maintainability(arch)
        assert score > 60
        assert 0 <= score <= 100

    def test_scores_are_in_valid_range(self):
        """Test all scores are between 0 and 100."""
        arch = Architecture(
            description="Test architecture",
            components=["A"],
            file_structure={},
            dependencies=[],
            estimated_complexity="low",
            tokens=50,
            timestamp=datetime.now()
        )

        scores = [
            score_completeness(arch),
            score_clarity(arch),
            score_modularity(arch),
            score_testability(arch),
            score_security(arch),
            score_maintainability(arch)
        ]

        for score in scores:
            assert 0 <= score <= 100


class TestSelectionStrategies:
    """Test architecture selection strategies."""

    def test_best_score_strategy(self):
        """Test best score selection strategy."""
        arch1 = Architecture(
            description="Arch 1",
            components=["A"],
            file_structure={},
            dependencies=[],
            estimated_complexity="low",
            tokens=50,
            timestamp=datetime.now()
        )

        arch2 = Architecture(
            description="Arch 2 - better",
            components=["A", "B", "C"],
            file_structure={"src": ["main.py"]},
            dependencies=["pytest"],
            estimated_complexity="medium",
            tokens=100,
            timestamp=datetime.now()
        )

        score1 = ArchitectureScore(
            completeness=50.0,
            clarity=60.0,
            modularity=55.0,
            testability=50.0,
            security=45.0,
            maintainability=50.0,
            weighted_total=52.5
        )

        score2 = ArchitectureScore(
            completeness=85.0,
            clarity=80.0,
            modularity=90.0,
            testability=75.0,
            security=70.0,
            maintainability=80.0,
            weighted_total=82.0
        )

        scored = [(arch1, score1), (arch2, score2)]
        best_arch, best_score = best_score_strategy(scored)

        assert best_arch == arch2
        assert best_score.weighted_total == 82.0

    def test_balanced_strategy(self):
        """Test balanced selection strategy."""

        # Architecture with high peak but low valley
        arch1 = Architecture(
            description="Arch 1 - unbalanced",
            components=["A"],
            file_structure={},
            dependencies=[],
            estimated_complexity="low",
            tokens=50,
            timestamp=datetime.now()
        )

        # Architecture with balanced scores
        arch2 = Architecture(
            description="Arch 2 - balanced",
            components=["A", "B"],
            file_structure={"src": ["main.py"]},
            dependencies=["pytest"],
            estimated_complexity="medium",
            tokens=100,
            timestamp=datetime.now()
        )

        score1 = ArchitectureScore(
            completeness=100.0,
            clarity=40.0,
            modularity=40.0,
            testability=40.0,
            security=40.0,
            maintainability=40.0,
            weighted_total=55.0
        )

        score2 = ArchitectureScore(
            completeness=70.0,
            clarity=70.0,
            modularity=70.0,
            testability=70.0,
            security=70.0,
            maintainability=70.0,
            weighted_total=70.0
        )

        scored = [(arch1, score1), (arch2, score2)]
        best_arch, best_score = balanced_strategy(scored)

        # Should prefer balanced architecture
        assert best_arch == arch2

    def test_weighted_strategy(self):
        """Test weighted selection strategy."""

        arch1 = Architecture(
            description="Arch 1",
            components=["A"],
            file_structure={},
            dependencies=[],
            estimated_complexity="low",
            tokens=50,
            timestamp=datetime.now()
        )

        arch2 = Architecture(
            description="Arch 2",
            components=["A", "B"],
            file_structure={},
            dependencies=[],
            estimated_complexity="medium",
            tokens=100,
            timestamp=datetime.now()
        )

        # Arch1 has one very low score (penalty)
        score1 = ArchitectureScore(
            completeness=80.0,
            clarity=30.0,  # Very low
            modularity=80.0,
            testability=80.0,
            security=80.0,
            maintainability=80.0,
            weighted_total=75.0
        )

        # Arch2 has all decent scores
        score2 = ArchitectureScore(
            completeness=70.0,
            clarity=70.0,
            modularity=70.0,
            testability=70.0,
            security=70.0,
            maintainability=70.0,
            weighted_total=70.0
        )

        scored = [(arch1, score1), (arch2, score2)]
        best_arch, best_score = weighted_strategy(scored)

        # Should prefer arch2 (no scores below 50)
        assert best_arch == arch2

    def test_strategies_with_empty_list(self):
        """Test strategies handle empty list."""
        with pytest.raises(ValueError):
            best_score_strategy([])

        with pytest.raises(ValueError):
            balanced_strategy([])

        with pytest.raises(ValueError):
            weighted_strategy([])


class TestMultiArchitectureSelector:
    """Test multi-architecture selector (without API calls)."""

    def test_selector_initialization(self):
        """Test selector can be initialized."""
        client = Mock()

        selector = MultiArchitectureSelector(client)
        assert selector.architectures_generated == 0
        assert selector.total_tokens == 0
        assert selector.total_cost == 0.0

    def test_get_stats(self):
        """Test statistics retrieval."""
        client = Mock()

        selector = MultiArchitectureSelector(client)
        stats = selector.get_stats()

        assert 'architectures_generated' in stats
        assert 'total_tokens' in stats
        assert 'total_cost' in stats


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
