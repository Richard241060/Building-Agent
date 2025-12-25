"""Memory List Tool - List collections and documents in BA Memory V2.

This tool allows modules to browse what's stored in memory.
"""

from typing import Dict, Any, Optional


def memory_list(
    list_type: str = 'collections',
    collection: Optional[str] = None,
    limit: int = 100,
    memory_manager: Any = None
) -> Dict[str, Any]:
    """
    List collections or documents.
    
    Args:
        list_type: What to list - 'collections' or 'documents'
        collection: If list_type='documents', which collection to list
        limit: Maximum number of items (default 100)
        memory_manager: MemoryManager instance
    
    Returns:
        {
            'success': True/False,
            'type': 'collections' or 'documents',
            'items': [
                {
                    'name': '...',
                    'count': N,  # for collections
                    'doc_id': '...',  # for documents
                    'title': '...',  # for documents
                    'created_at': '...',
                    ...
                },
                ...
            ],
            'count': N,
            'message': '...',
            'error': '...' (if failed)
        }
    
    Example:
        >>> # List all collections
        >>> memory_list(list_type='collections')
        {
            'success': True,
            'type': 'collections',
            'items': [
                {'name': 'kontakt_actions', 'count': 45},
                {'name': 'coder_sessions', 'count': 12}
            ],
            'count': 2
        }
        
        >>> # List documents in a collection
        >>> memory_list(
        ...     list_type='documents',
        ...     collection='kontakt_actions',
        ...     limit=10
        ... )
        {
            'success': True,
            'type': 'documents',
            'items': [
                {
                    'doc_id': 'abc123',
                    'title': 'Weather query',
                    'created_at': '2024-12-17T23:30:00'
                },
                ...
            ],
            'count': 10
        }
    """
    if not memory_manager:
        return {
            'success': False,
            'type': list_type,
            'items': [],
            'count': 0,
            'message': 'Memory manager not available',
            'error': 'NO_MEMORY_MANAGER'
        }
    
    if list_type not in ['collections', 'documents']:
        return {
            'success': False,
            'type': list_type,
            'items': [],
            'count': 0,
            'message': "list_type must be 'collections' or 'documents'",
            'error': 'INVALID_LIST_TYPE'
        }
    
    try:
        if list_type == 'collections':
            # List all collections
            collections = memory_manager.list_collections()
            
            items = []
            for coll in collections:
                items.append({
                    'name': coll.get('name'),
                    'count': coll.get('document_count', 0),
                    'created_at': coll.get('created_at')
                })
            
            return {
                'success': True,
                'type': 'collections',
                'items': items,
                'count': len(items),
                'message': f'Found {len(items)} collections',
                'error': None
            }
        
        else:  # list_type == 'documents'
            if not collection:
                return {
                    'success': False,
                    'type': 'documents',
                    'items': [],
                    'count': 0,
                    'message': 'Collection name required for listing documents',
                    'error': 'NO_COLLECTION'
                }
            
            # List documents in collection
            documents = memory_manager.list_documents(
                collection=collection,
                limit=limit
            )
            
            items = []
            for doc in documents:
                items.append({
                    'doc_id': doc.get('doc_id'),
                    'title': doc.get('title', 'Untitled'),
                    'source': doc.get('source'),
                    'created_at': doc.get('created_at'),
                    'metadata': doc.get('metadata', {})
                })
            
            return {
                'success': True,
                'type': 'documents',
                'items': items,
                'count': len(items),
                'message': f'Found {len(items)} documents in {collection}',
                'error': None
            }
        
    except Exception as e:
        return {
            'success': False,
            'type': list_type,
            'items': [],
            'count': 0,
            'message': f'List failed: {str(e)}',
            'error': str(e)
        }


# Alias for backward compatibility
list_memory = memory_list
