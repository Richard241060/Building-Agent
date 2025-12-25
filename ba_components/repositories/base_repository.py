"""Base Repository Implementation - Phase 2.2

Provides reusable base classes for repositories with common functionality.
"""

import logging
from typing import Generic, TypeVar, List, Optional, Dict, Any
from abc import ABC

from ba_components.interfaces.repository import (
    IRepository,
    ISearchableRepository,
    ICachedRepository,
    QueryOptions,
    QueryFilter,
    EntityNotFoundError,
    RepositoryError
)


logger = logging.getLogger(__name__)

T = TypeVar('T')
ID = TypeVar('ID')


class InMemoryRepository(IRepository[T, ID]):
    """In-memory repository implementation.
    
    Useful for testing and simple use cases.
    Stores entities in a dictionary.
    """
    
    def __init__(self, entity_type: str = "Entity"):
        """Initialize in-memory repository.
        
        Args:
            entity_type: Type name for logging/errors
        """
        self._entity_type = entity_type
        self._store: Dict[ID, T] = {}
        self._id_counter = 0
        
        logger.info(f"[{entity_type}Repository] Initialized (in-memory)")
    
    def get_by_id(self, id: ID) -> Optional[T]:
        """Get entity by ID."""
        return self._store.get(id)
    
    def get_all(self, options: Optional[QueryOptions] = None) -> List[T]:
        """Get all entities."""
        entities = list(self._store.values())
        
        if options:
            # Apply filters
            if options.filters:
                entities = self._apply_filters(entities, options.filters)
            
            # Apply sorting
            if options.sort_by:
                entities = self._apply_sorting(entities, options.sort_by, options.sort_desc)
            
            # Apply pagination
            if options.offset > 0:
                entities = entities[options.offset:]
            if options.limit:
                entities = entities[:options.limit]
        
        return entities
    
    def find(self, options: QueryOptions) -> List[T]:
        """Find entities matching criteria."""
        return self.get_all(options)
    
    def exists(self, id: ID) -> bool:
        """Check if entity exists."""
        return id in self._store
    
    def count(self, options: Optional[QueryOptions] = None) -> int:
        """Count entities."""
        if not options or not options.filters:
            return len(self._store)
        
        entities = list(self._store.values())
        filtered = self._apply_filters(entities, options.filters)
        return len(filtered)
    
    def add(self, entity: T) -> ID:
        """Add new entity."""
        # Generate ID if entity doesn't have one
        if hasattr(entity, 'id') and entity.id:
            id = entity.id
        else:
            self._id_counter += 1
            id = self._id_counter  # type: ignore
            if hasattr(entity, 'id'):
                entity.id = id
        
        self._store[id] = entity
        logger.debug(f"[{self._entity_type}Repository] Added entity {id}")
        return id
    
    def update(self, id: ID, entity: T) -> bool:
        """Update existing entity."""
        if id not in self._store:
            return False
        
        self._store[id] = entity
        logger.debug(f"[{self._entity_type}Repository] Updated entity {id}")
        return True
    
    def delete(self, id: ID) -> bool:
        """Delete entity by ID."""
        if id not in self._store:
            return False
        
        del self._store[id]
        logger.debug(f"[{self._entity_type}Repository] Deleted entity {id}")
        return True
    
    def delete_all(self, options: Optional[QueryOptions] = None) -> int:
        """Delete multiple entities."""
        if not options or not options.filters:
            # Delete all
            count = len(self._store)
            self._store.clear()
            logger.info(f"[{self._entity_type}Repository] Deleted all {count} entities")
            return count
        
        # Delete filtered
        entities_to_delete = self.find(options)
        count = 0
        for entity in entities_to_delete:
            if hasattr(entity, 'id'):
                if self.delete(entity.id):
                    count += 1
        
        logger.info(f"[{self._entity_type}Repository] Deleted {count} entities")
        return count
    
    def _apply_filters(self, entities: List[T], filters: List[QueryFilter]) -> List[T]:
        """Apply filters to entity list."""
        filtered = []
        for entity in entities:
            # Convert entity to dict for filtering
            if hasattr(entity, '__dict__'):
                entity_dict = entity.__dict__
            elif isinstance(entity, dict):
                entity_dict = entity
            else:
                entity_dict = {'value': entity}
            
            # Check all filters
            if all(f.matches(entity_dict) for f in filters):
                filtered.append(entity)
        
        return filtered
    
    def _apply_sorting(self, entities: List[T], sort_by: str, desc: bool) -> List[T]:
        """Apply sorting to entity list."""
        try:
            return sorted(
                entities,
                key=lambda e: getattr(e, sort_by) if hasattr(e, sort_by) else None,
                reverse=desc
            )
        except Exception as e:
            logger.warning(f"[{self._entity_type}Repository] Sort failed: {e}")
            return entities


class CachedRepository(InMemoryRepository[T, ID], ICachedRepository[T, ID]):
    """Repository with caching support.
    
    Wraps another repository and adds caching layer.
    """
    
    def __init__(
        self,
        underlying_repo: IRepository[T, ID],
        entity_type: str = "Entity",
        cache_size: int = 1000
    ):
        """Initialize cached repository.
        
        Args:
            underlying_repo: Repository to wrap
            entity_type: Type name for logging
            cache_size: Maximum cache entries
        """
        super().__init__(entity_type)
        self._underlying = underlying_repo
        self._cache_size = cache_size
        self._cache_hits = 0
        self._cache_misses = 0
        
        logger.info(f"[{entity_type}Repository] Initialized with cache (size: {cache_size})")
    
    def get_by_id(self, id: ID) -> Optional[T]:
        """Get entity by ID (cached)."""
        # Check cache
        cached = super().get_by_id(id)
        if cached is not None:
            self._cache_hits += 1
            return cached
        
        # Cache miss - fetch from underlying
        self._cache_misses += 1
        entity = self._underlying.get_by_id(id)
        
        if entity:
            # Add to cache
            self._add_to_cache(id, entity)
        
        return entity
    
    def add(self, entity: T) -> ID:
        """Add new entity."""
        id = self._underlying.add(entity)
        
        # Add to cache
        self._add_to_cache(id, entity)
        
        return id
    
    def update(self, id: ID, entity: T) -> bool:
        """Update existing entity."""
        success = self._underlying.update(id, entity)
        
        if success:
            # Update cache
            super().update(id, entity)
        
        return success
    
    def delete(self, id: ID) -> bool:
        """Delete entity by ID."""
        success = self._underlying.delete(id)
        
        if success:
            # Remove from cache
            super().delete(id)
        
        return success
    
    def clear_cache(self) -> None:
        """Clear entire cache."""
        self._store.clear()
        self._cache_hits = 0
        self._cache_misses = 0
        logger.info(f"[{self._entity_type}Repository] Cache cleared")
    
    def invalidate(self, id: ID) -> None:
        """Invalidate cache entry."""
        if id in self._store:
            del self._store[id]
            logger.debug(f"[{self._entity_type}Repository] Cache invalidated for {id}")
    
    def get_cache_stats(self) -> Dict[str, Any]:
        """Get cache statistics."""
        total = self._cache_hits + self._cache_misses
        hit_rate = self._cache_hits / total if total > 0 else 0.0
        
        return {
            'size': len(self._store),
            'max_size': self._cache_size,
            'hits': self._cache_hits,
            'misses': self._cache_misses,
            'hit_rate': round(hit_rate, 3),
            'fill_percentage': round(len(self._store) / self._cache_size * 100, 1)
        }
    
    def _add_to_cache(self, id: ID, entity: T):
        """Add entity to cache with size limit."""
        # Check cache size
        if len(self._store) >= self._cache_size:
            # Simple eviction: remove first item (FIFO)
            first_id = next(iter(self._store))
            del self._store[first_id]
        
        self._store[id] = entity


# Helper functions
def create_in_memory_repo(entity_type: str) -> InMemoryRepository:
    """Create in-memory repository.
    
    Args:
        entity_type: Type name for the repository
        
    Returns:
        InMemoryRepository instance
    """
    return InMemoryRepository(entity_type)


def create_cached_repo(
    underlying_repo: IRepository,
    entity_type: str,
    cache_size: int = 1000
) -> CachedRepository:
    """Create cached repository.
    
    Args:
        underlying_repo: Repository to wrap
        entity_type: Type name for the repository
        cache_size: Maximum cache entries
        
    Returns:
        CachedRepository instance
    """
    return CachedRepository(underlying_repo, entity_type, cache_size)
