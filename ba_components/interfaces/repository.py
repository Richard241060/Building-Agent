"""Repository Pattern Interfaces - Phase 2.2

Provides data access abstraction following the Repository Pattern
for clean separation between business logic and data persistence.
"""

from abc import ABC, abstractmethod
from typing import Generic, TypeVar, List, Optional, Dict, Any
from dataclasses import dataclass


T = TypeVar('T')  # Entity type
ID = TypeVar('ID')  # ID type (str, int, UUID, etc.)


@dataclass
class QueryFilter:
    """Filter criteria for repository queries."""
    field: str
    operator: str  # eq, ne, gt, lt, gte, lte, in, contains
    value: Any
    
    def matches(self, entity: Dict[str, Any]) -> bool:
        """Check if entity matches this filter."""
        entity_value = entity.get(self.field)
        
        if self.operator == 'eq':
            return entity_value == self.value
        elif self.operator == 'ne':
            return entity_value != self.value
        elif self.operator == 'gt':
            return entity_value > self.value
        elif self.operator == 'lt':
            return entity_value < self.value
        elif self.operator == 'gte':
            return entity_value >= self.value
        elif self.operator == 'lte':
            return entity_value <= self.value
        elif self.operator == 'in':
            return entity_value in self.value
        elif self.operator == 'contains':
            return self.value in str(entity_value)
        else:
            return False


@dataclass
class QueryOptions:
    """Options for repository queries."""
    filters: List[QueryFilter] = None
    sort_by: Optional[str] = None
    sort_desc: bool = False
    limit: Optional[int] = None
    offset: int = 0
    
    def __post_init__(self):
        if self.filters is None:
            self.filters = []


class IRepository(Generic[T, ID], ABC):
    """Generic repository interface.
    
    Provides standard CRUD operations and querying capabilities
    for any entity type with any ID type.
    
    Type Parameters:
        T: Entity type (e.g., Memory, Tool, Config)
        ID: ID type (e.g., str, int, UUID)
    """
    
    @abstractmethod
    def get_by_id(self, id: ID) -> Optional[T]:
        """Get entity by ID.
        
        Args:
            id: Entity ID
            
        Returns:
            Entity if found, None otherwise
        """
        pass
    
    @abstractmethod
    def get_all(self, options: Optional[QueryOptions] = None) -> List[T]:
        """Get all entities.
        
        Args:
            options: Optional query options (filters, sorting, pagination)
            
        Returns:
            List of entities
        """
        pass
    
    @abstractmethod
    def find(self, options: QueryOptions) -> List[T]:
        """Find entities matching criteria.
        
        Args:
            options: Query options with filters
            
        Returns:
            List of matching entities
        """
        pass
    
    @abstractmethod
    def exists(self, id: ID) -> bool:
        """Check if entity exists.
        
        Args:
            id: Entity ID
            
        Returns:
            True if exists, False otherwise
        """
        pass
    
    @abstractmethod
    def count(self, options: Optional[QueryOptions] = None) -> int:
        """Count entities.
        
        Args:
            options: Optional query options (filters only)
            
        Returns:
            Number of entities
        """
        pass
    
    @abstractmethod
    def add(self, entity: T) -> ID:
        """Add new entity.
        
        Args:
            entity: Entity to add
            
        Returns:
            Generated ID
        """
        pass
    
    @abstractmethod
    def update(self, id: ID, entity: T) -> bool:
        """Update existing entity.
        
        Args:
            id: Entity ID
            entity: Updated entity
            
        Returns:
            True if updated, False if not found
        """
        pass
    
    @abstractmethod
    def delete(self, id: ID) -> bool:
        """Delete entity by ID.
        
        Args:
            id: Entity ID
            
        Returns:
            True if deleted, False if not found
        """
        pass
    
    @abstractmethod
    def delete_all(self, options: Optional[QueryOptions] = None) -> int:
        """Delete multiple entities.
        
        Args:
            options: Optional query options (filters only)
            
        Returns:
            Number of deleted entities
        """
        pass


class ISearchableRepository(IRepository[T, ID], ABC):
    """Repository with search capabilities.
    
    Extends IRepository with semantic/full-text search operations.
    """
    
    @abstractmethod
    def search(
        self,
        query: str,
        limit: int = 10,
        filters: Optional[List[QueryFilter]] = None
    ) -> List[T]:
        """Search entities using semantic/full-text search.
        
        Args:
            query: Search query
            limit: Maximum results
            filters: Optional additional filters
            
        Returns:
            List of matching entities sorted by relevance
        """
        pass
    
    @abstractmethod
    def search_with_scores(
        self,
        query: str,
        limit: int = 10,
        filters: Optional[List[QueryFilter]] = None
    ) -> List[tuple[T, float]]:
        """Search entities with relevance scores.
        
        Args:
            query: Search query
            limit: Maximum results
            filters: Optional additional filters
            
        Returns:
            List of (entity, score) tuples sorted by score
        """
        pass


class IVersionedRepository(IRepository[T, ID], ABC):
    """Repository with versioning support.
    
    Extends IRepository with version tracking and history.
    """
    
    @abstractmethod
    def get_version(self, id: ID, version: int) -> Optional[T]:
        """Get specific version of entity.
        
        Args:
            id: Entity ID
            version: Version number
            
        Returns:
            Entity at that version, None if not found
        """
        pass
    
    @abstractmethod
    def get_versions(self, id: ID) -> List[tuple[int, T]]:
        """Get all versions of entity.
        
        Args:
            id: Entity ID
            
        Returns:
            List of (version_number, entity) tuples
        """
        pass
    
    @abstractmethod
    def get_latest_version(self, id: ID) -> int:
        """Get latest version number.
        
        Args:
            id: Entity ID
            
        Returns:
            Latest version number, -1 if not found
        """
        pass


class ICachedRepository(IRepository[T, ID], ABC):
    """Repository with caching support.
    
    Extends IRepository with cache operations.
    """
    
    @abstractmethod
    def clear_cache(self) -> None:
        """Clear entire cache."""
        pass
    
    @abstractmethod
    def invalidate(self, id: ID) -> None:
        """Invalidate cache entry for specific ID.
        
        Args:
            id: Entity ID
        """
        pass
    
    @abstractmethod
    def get_cache_stats(self) -> Dict[str, Any]:
        """Get cache statistics.
        
        Returns:
            Dict with hit rate, miss rate, size, etc.
        """
        pass


# Common repository exceptions

class RepositoryError(Exception):
    """Base repository exception."""
    pass


class EntityNotFoundError(RepositoryError):
    """Entity not found in repository."""
    
    def __init__(self, entity_type: str, id: Any):
        super().__init__(f"{entity_type} with ID {id} not found")
        self.entity_type = entity_type
        self.id = id


class DuplicateEntityError(RepositoryError):
    """Entity already exists."""
    
    def __init__(self, entity_type: str, id: Any):
        super().__init__(f"{entity_type} with ID {id} already exists")
        self.entity_type = entity_type
        self.id = id


class RepositoryConnectionError(RepositoryError):
    """Repository connection/initialization error."""
    pass


class QueryValidationError(RepositoryError):
    """Query validation error."""
    pass
