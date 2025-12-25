"""Memory Graph Query Tool - Query Neo4j knowledge graph.

This tool allows modules to query relationships and patterns
in the knowledge graph (requires Neo4j).
"""

from typing import Dict, Any, List, Optional


def memory_graph_query(
    cypher_query: str,
    parameters: Optional[Dict[str, Any]] = None,
    memory_manager: Any = None
) -> Dict[str, Any]:
    """
    Execute Neo4j Cypher query.
    
    REQUIRES: Neo4j enabled and running
    
    Args:
        cypher_query: Cypher query string
        parameters: Optional query parameters for parameterized queries
        memory_manager: MemoryManager instance
    
    Returns:
        {
            'success': True/False,
            'results': [
                {...},  # Query results as dicts
                ...
            ],
            'count': N,
            'message': '...',
            'error': '...' (if failed)
        }
    
    Example:
        >>> # What modules used Brave Search?
        >>> memory_graph_query(
        ...     cypher_query=\"\"\"
        ...         MATCH (m:Module)-[:USED]->(t:Tool {name: 'Brave Search'})
        ...         RETURN m.name as module, count(*) as usage_count
        ...         ORDER BY usage_count DESC
        ...     \"\"\"
        ... )
        {
            'success': True,
            'results': [
                {'module': 'kontakt', 'usage_count': 45},
                {'module': 'coder', 'usage_count': 12}
            ],
            'count': 2
        }
        
        >>> # Parameterized query
        >>> memory_graph_query(
        ...     cypher_query=\"\"\"
        ...         MATCH (d:Document {collection: $coll})
        ...         RETURN d.title as title
        ...     \"\"\",
        ...     parameters={'coll': 'kontakt_actions'}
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
    
    # Check if Neo4j is enabled
    if not hasattr(memory_manager, 'neo4j') or not memory_manager.neo4j:
        return {
            'success': False,
            'results': [],
            'count': 0,
            'message': 'Neo4j not enabled. Enable in memory config.',
            'error': 'NEO4J_DISABLED'
        }
    
    if not cypher_query or not cypher_query.strip():
        return {
            'success': False,
            'results': [],
            'count': 0,
            'message': 'Cypher query is required',
            'error': 'EMPTY_QUERY'
        }
    
    try:
        # Execute Cypher query
        results = memory_manager.query_graph(
            cypher_query=cypher_query,
            parameters=parameters or {}
        )
        
        # Convert results to list of dicts
        result_list = []
        for record in results:
            result_list.append(dict(record))
        
        return {
            'success': True,
            'results': result_list,
            'count': len(result_list),
            'message': f'Query returned {len(result_list)} results',
            'error': None
        }
        
    except Exception as e:
        error_msg = str(e)
        
        # Provide helpful error messages
        if 'connection' in error_msg.lower() or 'neo4j' in error_msg.lower():
            message = 'Neo4j connection failed. Is Neo4j running?'
        elif 'syntax' in error_msg.lower():
            message = 'Cypher syntax error. Check your query.'
        else:
            message = f'Graph query failed: {error_msg}'
        
        return {
            'success': False,
            'results': [],
            'count': 0,
            'message': message,
            'error': error_msg
        }


# Alias for backward compatibility
query_graph = memory_graph_query


# Pre-defined useful queries
COMMON_QUERIES = {
    'tool_usage': """
        MATCH (m:Module)-[:USED]->(t:Tool)
        RETURN m.name as module, t.name as tool, count(*) as times
        ORDER BY times DESC
    """,
    
    'recent_actions': """
        MATCH (d:Document)
        WHERE d.collection = 'kontakt_actions'
        RETURN d.title as action, d.created_at as timestamp
        ORDER BY d.created_at DESC
        LIMIT 10
    """,
    
    'module_dependencies': """
        MATCH (m1:Module)-[:DEPENDS_ON]->(m2:Module)
        RETURN m1.name as module, collect(m2.name) as dependencies
    """,
    
    'find_related': """
        MATCH (d1:Document {doc_id: $doc_id})-[:RELATED_TO]-(d2:Document)
        RETURN d2.doc_id as related_doc_id, d2.title as title, d2.content as content
    """
}
