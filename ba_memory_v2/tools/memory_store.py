"""Memory Store Tool - Store information in BA Memory V2.

This tool allows modules to store actions, decisions, and context
for later retrieval.
"""

from typing import Dict, Any, Optional
from datetime import datetime


def memory_store(
    content: str,
    collection: str,
    metadata: Optional[Dict[str, Any]] = None,
    memory_manager: Any = None
) -> Dict[str, Any]:
    """
    Store information in memory.
    
    Args:
        content: Text content to store
        collection: Collection name (e.g., 'kontakt_actions', 'coder_sessions')
        metadata: Optional metadata dict (module, tool_used, timestamp, etc.)
        memory_manager: MemoryManager instance
    
    Returns:
        {
            'success': True/False,
            'doc_id': '...',
            'message': '...',
            'error': '...' (if failed)
        }
    
    Example:
        >>> memory_store(
        ...     content="User asked about weather. Used Brave Search. Result: 4°C München",
        ...     collection="kontakt_actions",
        ...     metadata={
        ...         'module': 'kontakt',
        ...         'tool_used': 'brave_search',
        ...         'success': True,
        ...         'timestamp': '2024-12-17 23:30:00'
        ...     }
        ... )
        {'success': True, 'doc_id': 'abc123...', 'message': 'Stored in kontakt_actions'}
    """
    if not memory_manager:
        return {
            'success': False,
            'doc_id': None,
            'message': 'Memory manager not available',
            'error': 'NO_MEMORY_MANAGER'
        }
    
    if not content or not content.strip():
        return {
            'success': False,
            'doc_id': None,
            'message': 'Content is required',
            'error': 'EMPTY_CONTENT'
        }
    
    if not collection or not collection.strip():
        return {
            'success': False,
            'doc_id': None,
            'message': 'Collection name is required',
            'error': 'EMPTY_COLLECTION'
        }
    
    try:
        # Add timestamp if not present
        if metadata is None:
            metadata = {}
        
        if 'timestamp' not in metadata:
            metadata['timestamp'] = datetime.now().isoformat()
        
        # Store document
        doc_id = memory_manager.store_document(
            content=content,
            collection=collection,
            metadata=metadata
        )
        
        return {
            'success': True,
            'doc_id': doc_id,
            'message': f'Stored in {collection}',
            'error': None
        }
        
    except Exception as e:
        return {
            'success': False,
            'doc_id': None,
            'message': f'Storage failed: {str(e)}',
            'error': str(e)
        }


# Alias for backward compatibility
store = memory_store
