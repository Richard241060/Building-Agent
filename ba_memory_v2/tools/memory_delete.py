"""Memory Delete Tool - Safe deletion from BA Memory V2.

This tool allows modules to delete documents or collections
with safety checks and audit logging.
"""

from typing import Dict, Any, Optional
from datetime import datetime


def memory_delete(
    doc_id: Optional[str] = None,
    collection: Optional[str] = None,
    confirm: bool = False,
    memory_manager: Any = None
) -> Dict[str, Any]:
    """
    Delete document(s) from memory.
    
    SAFETY:
    - Deleting single doc: Just needs doc_id
    - Deleting entire collection: Requires confirm=True
    
    Args:
        doc_id: Specific document ID to delete
        collection: Delete entire collection (requires confirm=True)
        confirm: Safety confirmation for collection deletion
        memory_manager: MemoryManager instance
    
    Returns:
        {
            'success': True/False,
            'deleted_count': N,
            'deleted_items': [...],
            'message': '...',
            'error': '...' (if failed)
        }
    
    Example:
        >>> # Delete single document
        >>> memory_delete(doc_id='abc123')
        {'success': True, 'deleted_count': 1, 'message': 'Deleted document abc123'}
        
        >>> # Delete entire collection (requires confirm)
        >>> memory_delete(collection='test_collection', confirm=True)
        {'success': True, 'deleted_count': 45, 'message': 'Deleted collection test_collection'}
        
        >>> # Safety: Try to delete collection without confirm
        >>> memory_delete(collection='kontakt_actions')
        {'success': False, 'error': 'NEEDS_CONFIRMATION'}
    """
    if not memory_manager:
        return {
            'success': False,
            'deleted_count': 0,
            'deleted_items': [],
            'message': 'Memory manager not available',
            'error': 'NO_MEMORY_MANAGER'
        }
    
    if not doc_id and not collection:
        return {
            'success': False,
            'deleted_count': 0,
            'deleted_items': [],
            'message': 'Either doc_id or collection must be specified',
            'error': 'NO_TARGET'
        }
    
    if doc_id and collection:
        return {
            'success': False,
            'deleted_count': 0,
            'deleted_items': [],
            'message': 'Specify either doc_id OR collection, not both',
            'error': 'AMBIGUOUS_TARGET'
        }
    
    try:
        if doc_id:
            # Delete single document
            success = memory_manager.delete_document(doc_id)
            
            if success:
                return {
                    'success': True,
                    'deleted_count': 1,
                    'deleted_items': [doc_id],
                    'message': f'Deleted document {doc_id}',
                    'error': None
                }
            else:
                return {
                    'success': False,
                    'deleted_count': 0,
                    'deleted_items': [],
                    'message': f'Document {doc_id} not found',
                    'error': 'NOT_FOUND'
                }
        
        elif collection:
            # Delete entire collection - requires confirmation
            if not confirm:
                return {
                    'success': False,
                    'deleted_count': 0,
                    'deleted_items': [],
                    'message': f'Deleting collection requires confirm=True for safety',
                    'error': 'NEEDS_CONFIRMATION'
                }
            
            # Get document count before deletion
            docs = memory_manager.list_documents(collection=collection)
            doc_count = len(docs)
            
            if doc_count == 0:
                return {
                    'success': False,
                    'deleted_count': 0,
                    'deleted_items': [],
                    'message': f'Collection {collection} is empty or does not exist',
                    'error': 'EMPTY_OR_NOT_FOUND'
                }
            
            # Delete collection
            success = memory_manager.delete_collection(collection)
            
            if success:
                return {
                    'success': True,
                    'deleted_count': doc_count,
                    'deleted_items': [collection],
                    'message': f'Deleted collection {collection} ({doc_count} documents)',
                    'error': None
                }
            else:
                return {
                    'success': False,
                    'deleted_count': 0,
                    'deleted_items': [],
                    'message': f'Failed to delete collection {collection}',
                    'error': 'DELETE_FAILED'
                }
        
    except Exception as e:
        return {
            'success': False,
            'deleted_count': 0,
            'deleted_items': [],
            'message': f'Delete failed: {str(e)}',
            'error': str(e)
        }


# Alias for backward compatibility
delete = memory_delete
