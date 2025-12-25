"""
Feature Builder V4 - Multi-Architecture Selection (Phase 1 + 2).

This package provides advanced feature building capabilities with
multi-architecture selection and scoring.

Phase 1: Core Components
- Architecture models and data structures
- Multi-architecture selector
- Scoring system with multiple criteria
- Selection strategies

Phase 2: Integration
- Feature Builder V4 (extends V3)
- Integration with existing V3 workflow
- Backward compatibility
- Helper functions

Usage:
    >>> from feature_builder_v4 import FeatureBuilderV4WithMultiArch
    >>>
    >>> # Multi-architecture mode
    >>> builder = FeatureBuilderV4WithMultiArch()
    >>> result = builder.build_feature(
    ...     feature_name="calculator",
    ...     description="Build a calculator with basic operations",
    ...     multi_arch=True,
    ...     n_architectures=3
    ... )
    >>>
    >>> # V3 compatibility mode
    >>> result = builder.build_feature(
    ...     feature_name="calculator",
    ...     description="Build a calculator",
    ...     multi_arch=False
    ... )
"""

# Phase 1: Core Components
from .models import (
    Architecture,
    ArchitectureScore,
    ScoringWeights,
    ArchitectureComparison
)

from .multi_architecture_selector import MultiArchitectureSelector
from .architecture_scorer import ArchitectureScorer

from .selection_strategies import (
    best_score_strategy,
    balanced_strategy,
    weighted_strategy
)

# Phase 2: Integration
from .feature_builder_v4 import FeatureBuilderV4WithMultiArch

from .integration_helpers import (
    validate_phase1_components,
    format_architecture_for_code_gen,
    merge_architecture_comparison_to_result
)

__version__ = "4.0.0-complete"
__author__ = "Feature Builder Team"

__all__ = [
    # Phase 1: Models
    "Architecture",
    "ArchitectureScore",
    "ScoringWeights",
    "ArchitectureComparison",
    
    # Phase 1: Selectors and Scorers
    "MultiArchitectureSelector",
    "ArchitectureScorer",
    
    # Phase 1: Strategies
    "best_score_strategy",
    "balanced_strategy",
    "weighted_strategy",
    
    # Phase 2: Main Builder
    "FeatureBuilderV4WithMultiArch",
    
    # Phase 2: Helpers
    "validate_phase1_components",
    "format_architecture_for_code_gen",
    "merge_architecture_comparison_to_result",
]


# Package-level utilities
def get_version() -> str:
    """Get package version."""
    return __version__


def check_dependencies() -> bool:
    """
    Check if all required dependencies are available.
    
    Returns:
        True if all dependencies available, False otherwise
    """
    try:
        validate_phase1_components()
        return True
    except ImportError:
        return False


# Version info
VERSION_INFO = {
    "version": __version__,
    "phase": "Complete (Phase 1 + 2)",
    "features": [
        "Multi-architecture selection",
        "Architecture scoring",
        "V3 backward compatibility",
        "Quality Gates integration"
    ]
}
