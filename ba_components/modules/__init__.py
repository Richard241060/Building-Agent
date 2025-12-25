"""
BA Modules

This package contains the core modules of the Building Agent:

- arbeiter: Tool execution and management
- analyzer: Code analysis and pattern recognition
- coder: Code generation and file creation
- meister: Orchestration and decision making
- kontakt: Dialog interface (existing)

Each module integrates with the Foundation (Phase 0) services.
"""

from .arbeiter import (
    ToolDefinition,
    ToolResult,
    ToolRegistry,
    ArbeiterModul,
    create_example_tools,
)

from .analyzer import (
    SeverityLevel,
    IssueCategory,
    CodeIssue,
    QualityMetrics,
    AnalysisResult,
    PythonAnalyzer,
    AnalyzerModul,
)

from .coder import (
    GenerationType,
    CodeStyle,
    GenerationRequest,
    GenerationResult,
    PythonGenerator,
    CoderModul,
)

from .meister import (
    TaskType,
    DelegationTarget,
    TaskRequest,
    TaskResult,
    TaskClassifier,
    WorkflowStep,
    WorkflowEngine,
    MeisterModul,
)

__version__ = '1.0.0'


# Module Registry for MeisterBridge V2
_module_registry = {}

def get_module_registry():
    """Get the module registry (singleton)."""
    return _module_registry

def register_module(name: str, module):
    """Register a module in the registry."""
    _module_registry[name] = module

def create_kontakt_module(ollama_client=None, memory_manager=None):
    """
    Create and return a Kontakt module instance.
    Stub for MeisterBridge V2 compatibility.
    """
    # TODO: Integrate with real Kontakt when available
    return {
        'name': 'kontakt',
        'type': 'dialog',
        'ollama_client': ollama_client,
        'memory_manager': memory_manager,
    }


__all__ = [
    # Version
    '__version__',
    
    # Arbeiter
    'ToolDefinition',
    'ToolResult',
    'ToolRegistry',
    'ArbeiterModul',
    'create_example_tools',
    
    # Analyzer
    'SeverityLevel',
    'IssueCategory',
    'CodeIssue',
    'QualityMetrics',
    'AnalysisResult',
    'PythonAnalyzer',
    'AnalyzerModul',
    
    # Coder
    'GenerationType',
    'CodeStyle',
    'GenerationRequest',
    'GenerationResult',
    'PythonGenerator',
    'CoderModul',
    
    # Meister
    'TaskType',
    'DelegationTarget',
    'TaskRequest',
    'TaskResult',
    'TaskClassifier',
    'WorkflowStep',
    'WorkflowEngine',
    'MeisterModul',
    
    # Module Registry
    'get_module_registry',
    'register_module',
    'create_kontakt_module',
]
