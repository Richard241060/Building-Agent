"""
Feature Integration System - WITH TOOL INTEGRATION
"""

from .manifest import (
    FeatureManifest,
    GUIConfig,
    InputConfig,
    OutputConfig,
    ActionConfig,
    FeatureType,
    InputType,
    OutputType,
    EXAMPLE_MANIFEST
)

from .registry import (
    Feature,
    FeatureRegistry
)

from .renderer import (
    DynamicFeatureRenderer
)

# NEW: Tool Integration
from .tool_loader import FeatureToolLoader
from .feature_tool import FeatureTool
from .ollama_tools import OllamaToolHandler
from .registry_integration import register_feature_tools

__all__ = [
    # Existing
    'FeatureManifest',
    'GUIConfig',
    'InputConfig',
    'OutputConfig',
    'ActionConfig',
    'FeatureType',
    'InputType',
    'OutputType',
    'EXAMPLE_MANIFEST',
    'Feature',
    'FeatureRegistry',
    'DynamicFeatureRenderer',
    # NEW: Tool Integration
    'FeatureToolLoader',
    'FeatureTool',
    'OllamaToolHandler',
    'register_feature_tools',
]
