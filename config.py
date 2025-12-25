"""
Configuration management for multi-hop retrieval system.
"""

from dataclasses import dataclass, asdict
from typing import Dict, Any, Optional


@dataclass
class MultiHopConfig:
    """
    Configuration for multi-hop retrieval system.

    Attributes:
        max_hops: Maximum number of retrieval iterations (default: 3)
        min_confidence: Minimum confidence threshold to stop early (default: 0.7)
        results_per_hop: Number of results to retrieve per hop (default: 5)
        expansion_strategy: Query expansion strategy ('semantic', 'keyterm', 'hybrid')
        max_expansion_terms: Maximum terms to add during expansion (default: 5)
        deduplication_threshold: Similarity threshold for deduplication (default: 0.95)
        ranking_strategy: Result ranking strategy ('rrf', 'distance', 'hybrid')
        enable_caching: Enable result caching between hops (default: True)
        timeout_per_hop: Maximum time per hop in seconds (default: 5.0)
        min_improvement_threshold: Minimum improvement to continue (default: 0.1)
    """

    # Hop settings
    max_hops: int = 3
    min_confidence: float = 0.7
    results_per_hop: int = 5

    # Query expansion settings
    expansion_strategy: str = "semantic"
    max_expansion_terms: int = 5

    # Result synthesis settings
    deduplication_threshold: float = 0.95
    ranking_strategy: str = "rrf"

    # Performance settings
    enable_caching: bool = True
    timeout_per_hop: float = 5.0
    min_improvement_threshold: float = 0.1

    # Advanced settings
    metadata_filters: Optional[Dict[str, Any]] = None
    use_reranking: bool = False

    def __post_init__(self):
        """Validate configuration values."""
        if self.max_hops < 1:
            raise ValueError("max_hops must be at least 1")

        if not 0.0 <= self.min_confidence <= 1.0:
            raise ValueError("min_confidence must be between 0.0 and 1.0")

        if self.results_per_hop < 1:
            raise ValueError("results_per_hop must be at least 1")

        if self.expansion_strategy not in ["semantic", "keyterm", "hybrid"]:
            raise ValueError(
                f"Invalid expansion_strategy: {self.expansion_strategy}. "
                "Must be 'semantic', 'keyterm', or 'hybrid'"
            )

        if self.ranking_strategy not in ["rrf", "distance", "hybrid"]:
            raise ValueError(
                f"Invalid ranking_strategy: {self.ranking_strategy}. "
                "Must be 'rrf', 'distance', or 'hybrid'"
            )

        if not 0.0 <= self.deduplication_threshold <= 1.0:
            raise ValueError("deduplication_threshold must be between 0.0 and 1.0")

    @classmethod
    def from_dict(cls, config: Dict[str, Any]) -> "MultiHopConfig":
        """
        Create configuration from dictionary.

        Args:
            config: Dictionary containing configuration values

        Returns:
            MultiHopConfig instance

        Example:
            >>> config_dict = {"max_hops": 5, "min_confidence": 0.8}
            >>> config = MultiHopConfig.from_dict(config_dict)
        """
        return cls(**config)

    def to_dict(self) -> Dict[str, Any]:
        """
        Export configuration to dictionary.

        Returns:
            Dictionary representation of configuration

        Example:
            >>> config = MultiHopConfig(max_hops=5)
            >>> config_dict = config.to_dict()
            >>> print(config_dict["max_hops"])
            5
        """
        return asdict(self)

    def copy(self, **kwargs) -> "MultiHopConfig":
        """
        Create a copy with optional overrides.

        Args:
            **kwargs: Configuration values to override

        Returns:
            New MultiHopConfig instance with overrides applied

        Example:
            >>> config = MultiHopConfig(max_hops=3)
            >>> config2 = config.copy(max_hops=5, min_confidence=0.8)
        """
        config_dict = self.to_dict()
        config_dict.update(kwargs)
        return MultiHopConfig.from_dict(config_dict)

    @classmethod
    def fast(cls) -> "MultiHopConfig":
        """Fast preset: Quick retrieval with fewer hops"""
        return cls(
            max_hops=2,
            results_per_hop=3,
            max_expansion_terms=3,
            timeout_per_hop=3.0,
        )
    
    @classmethod
    def balanced(cls) -> "MultiHopConfig":
        """Balanced preset: Good mix of speed and thoroughness (default)"""
        return cls(
            max_hops=3,
            results_per_hop=5,
            max_expansion_terms=5,
            timeout_per_hop=5.0,
        )
    
    @classmethod
    def thorough(cls) -> "MultiHopConfig":
        """Thorough preset: Deep search with more hops"""
        return cls(
            max_hops=5,
            results_per_hop=10,
            max_expansion_terms=7,
            timeout_per_hop=10.0,
            min_confidence=0.85,
        )


# Preset configurations for common use cases
PRESETS = {
    "fast": MultiHopConfig(
        max_hops=2,
        results_per_hop=3,
        max_expansion_terms=3,
        timeout_per_hop=3.0,
    ),
    "balanced": MultiHopConfig(
        max_hops=3,
        results_per_hop=5,
        max_expansion_terms=5,
        timeout_per_hop=5.0,
    ),
    "thorough": MultiHopConfig(
        max_hops=5,
        results_per_hop=10,
        max_expansion_terms=7,
        timeout_per_hop=10.0,
        min_confidence=0.85,
    ),
    "conservative": MultiHopConfig(
        max_hops=2,
        results_per_hop=3,
        expansion_strategy="keyterm",
        max_expansion_terms=3,
    ),
}


def get_preset(preset_name: str) -> MultiHopConfig:
    """
    Get a preset configuration.

    Args:
        preset_name: Name of preset ('fast', 'balanced', 'thorough', 'conservative')

    Returns:
        MultiHopConfig instance with preset values

    Raises:
        ValueError: If preset_name is not recognized

    Example:
        >>> config = get_preset("fast")
        >>> print(config.max_hops)
        2
    """
    if preset_name not in PRESETS:
        raise ValueError(
            f"Unknown preset: {preset_name}. "
            f"Available presets: {', '.join(PRESETS.keys())}"
        )

    return PRESETS[preset_name].copy()
