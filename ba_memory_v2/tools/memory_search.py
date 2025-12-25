"""Memory Search Tool - Search BA Memory V2 semantically.

This tool allows modules to search for relevant past context,
actions, and decisions.
"""

from typing import Dict, Any, List, Optional


def memory_search(
    query: str,
    collection: Optional[str] = None,
    limit: int = 10,
    metadata_filter: Optional[Dict[str, Any]] = None,
    memory_manager: Any = None
) -> Dict[str, Any]:
    """
    Search memory semantically.
    
    Args:
        query: Search query (natural language)
        collection: Optional collection filter
        limit: Maximum number of results (default 10)
        metadata_filter: Optional metadata filter (e.g., {'tool_used': 'brave_search'})
        memory_manager: MemoryManager instance
    
    Returns:
        {
            'success': True/False,
            'results': [
                {
                    'doc_id': '...',
                    'content': '...',
                    'metadata': {...},
                    'score': 0.95,
                    'collection': '...'
                },
                ...
            ],
            'count': N,
            'message': '...',
            'error': '...' (if failed)
        }
    
    Example:
        >>> # What did I do recently?
        >>> memory_search(
        ...     query="recent actions",
        ...     collection="kontakt_actions",
        ...     limit=5
        ... )
        {
            'success': True,
            'results': [
                {'content': 'User asked about weather...', 'score': 0.95},
                {'content': 'User asked about news...', 'score': 0.89},
                ...
            ],
            'count': 5
        }
        
        >>> # Did I use Brave Search?
        >>> memory_search(
        ...     query="web search",
        ...     metadata_filter={'tool_used': 'brave_search'}
        ... )
    """
    if not memory_manager:
        return {
            'success': False,
            'results': [],
            'count': 0,
            'message': 'Memory manager not available',
            'error': 'NO_MEMORY_MANAGER'
        }
    
    if not query or not query.strip():
        return {
            'success': False,
            'results': [],
            'count': 0,
            'message': 'Query is required',
            'error': 'EMPTY_QUERY'
        }
    
    try:
        # Search memory
        results = memory_manager.search(
            query=query,
            collection=collection,
            limit=limit,
            metadata_filter=metadata_filter
        )
        
        # Format results
        formatted_results = []
        for result in results:
            formatted_results.append({
                'doc_id': result.get('doc_id'),
                'content': result.get('content'),
                'metadata': result.get('metadata', {}),
                'score': result.get('score', 0.0),
                'collection': result.get('collection', 'unknown')
            })
        
        return {
            'success': True,
            'results': formatted_results,
            'count': len(formatted_results),
            'message': f'Found {len(formatted_results)} results',
            'error': None
        }
        
    except Exception as e:
        return {
            'success': False,
            'results': [],
            'count': 0,
            'message': f'Search failed: {str(e)}',
            'error': str(e)
        }


# Alias for backward compatibility
search = memory_search
