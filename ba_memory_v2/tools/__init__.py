"""BA Memory V2 Tools - Module interface for memory access.

This module provides tools for modules to interact with BA Memory:
- Store information
- Search semantically
- Query knowledge graph
- List collections/documents
- Delete safely
"""

from .memory_store import memory_store, store
from .memory_search import memory_search, search
from .memory_list import memory_list, list_memory
from .memory_delete import memory_delete, delete
from .memory_graph_query import memory_graph_query, query_graph, COMMON_QUERIES


__all__ = [
    # Primary functions
    'memory_store',
    'memory_search',
    'memory_list',
    'memory_delete',
    'memory_graph_query',
    
    # Aliases
    'store',
    'search',
    'list_memory',
    'delete',
    'query_graph',
    
    # Common queries
    'COMMON_QUERIES'
]


__version__ = '2.0.0'
__author__ = 'BA Memory V2'
