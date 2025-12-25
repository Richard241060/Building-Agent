"""Interfaces package."""
from .orchestration import IOrchestrator, IDecisionEngine, IModelRegistry, RoutingDecision

# Service Layer (Phase 2.1)
from .service import (
    IService,
    IServiceWithCache,
    IServiceWithMetrics,
    ServiceContext,
    ServiceResult,
    ServiceHealth,
    ServiceStatus,
    ServiceError,
    ServiceConfigurationError,
    ServiceDependencyError
)

# Repository Pattern (Phase 2.2)
from .repository import (
    IRepository,
    ISearchableRepository,
    IVersionedRepository,
    ICachedRepository,
    QueryOptions,
    QueryFilter,
    RepositoryError,
    EntityNotFoundError,
    DuplicateEntityError,
    RepositoryConnectionError,
    QueryValidationError
)

__all__ = [
    # Orchestration
    'IOrchestrator',
    'IDecisionEngine',
    'IModelRegistry',
    'RoutingDecision',
    # Service Layer
    'IService',
    'IServiceWithCache',
    'IServiceWithMetrics',
    'ServiceContext',
    'ServiceResult',
    'ServiceHealth',
    'ServiceStatus',
    'ServiceError',
    'ServiceConfigurationError',
    'ServiceDependencyError',
    # Repository Pattern
    'IRepository',
    'ISearchableRepository',
    'IVersionedRepository',
    'ICachedRepository',
    'QueryOptions',
    'QueryFilter',
    'RepositoryError',
    'EntityNotFoundError',
    'DuplicateEntityError',
    'RepositoryConnectionError',
    'QueryValidationError'
]
