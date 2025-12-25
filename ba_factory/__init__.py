"""
BA Factory - AI Factory System for Building Agent 1.0

This module transforms BA into a complete AI Factory that can generate 
new AI systems, export components, and provide remote access capabilities.

Version: 2.0
Author: Feature Builder V3
"""

from .feature_builder_core import FeatureBuilderCore, FeatureSpec, GenerationResult, generate_feature
from .template_manager import TemplateManager
from .quality_gates import QualityGates
from .blueprint_manager import BlueprintManager

__version__ = "2.0.0"
__author__ = "Feature Builder V3"

__all__ = [
    "FeatureBuilderCore",
    "FeatureSpec", 
    "GenerationResult",
    "generate_feature",
    "TemplateManager",
    "QualityGates",
    "BlueprintManager"
]