"""BA Services Package - Phase 2.1+

Service Layer implementation following clean architecture principles.
"""

from ba_components.services.base_service import (
    BaseService,
    MetricsTrackingService,
    track_metrics
)

from ba_components.services.tool_service import (
    ToolService,
    create_tool_service
)

from ba_components.services.memory_service import (
    Message,
    MemoryEntry,
    ConversationMemory,
    WorkingMemory,
    MemoryService,
    get_memory_service,
    reset_memory_service,
    MEMORY_MANAGER_AVAILABLE,
)

from ba_components.services.memory_integration import (
    MemoryMixin,
    KontaktMemoryMixin,
    MeisterMemoryMixin,
    ArbeiterMemoryMixin,
    AnalyzerMemoryMixin,
    CoderMemoryMixin,
)

__all__ = [
    # Base Services
    'BaseService',
    'MetricsTrackingService',
    'track_metrics',
    
    # Tool Service
    'ToolService',
    'create_tool_service',
    
    # Memory Service (P3.1)
    'Message',
    'MemoryEntry',
    'ConversationMemory',
    'WorkingMemory',
    'MemoryService',
    'get_memory_service',
    'reset_memory_service',
    'MEMORY_MANAGER_AVAILABLE',
    
    # Memory Integration (P3.2)
    'MemoryMixin',
    'KontaktMemoryMixin',
    'MeisterMemoryMixin',
    'ArbeiterMemoryMixin',
    'AnalyzerMemoryMixin',
    'CoderMemoryMixin',
]
