"""Tool Service - Phase 2.3

Domain service for tool management and execution.
Combines ToolRepository (for queries) with ToolOrchestrator (for execution).
"""

import logging
from typing import Dict, Any, Optional, List

from ba_components.services.base_service import MetricsTrackingService, track_metrics
from ba_components.interfaces import ServiceContext, ServiceResult
from ba_components.repositories import ToolRepository, Tool
from ba_components.interfaces.repository import QueryOptions, QueryFilter


logger = logging.getLogger(__name__)


class ToolService(MetricsTrackingService):
    """Service for tool operations.
    
    Responsibilities:
    - Tool discovery and querying (via ToolRepository)
    - Tool execution (via ToolOrchestrator)
    - Tool validation
    - Execution metrics
    
    Architecture:
        ToolService → ToolRepository → FeatureToolLoader (discovery)
        ToolService → ToolOrchestrator → Feature Tools (execution)
    """
    
    def __init__(
        self,
        tool_repository: ToolRepository,
        tool_orchestrator
    ):
        """Initialize tool service.
        
        Args:
            tool_repository: Repository for tool queries
            tool_orchestrator: Orchestrator for tool execution
        """
        super().__init__("tool_service")
        self.repository = tool_repository
        self.orchestrator = tool_orchestrator
        
        logger.info("[ToolService] Service created")
    
    def _do_initialize(self, context: ServiceContext) -> None:
        """Initialize service - verify dependencies."""
        # Check repository
        if not self.repository:
            from ba_components.interfaces.service import ServiceDependencyError
            raise ServiceDependencyError("ToolRepository not available")
        
        # Check orchestrator
        if not self.orchestrator:
            from ba_components.interfaces.service import ServiceDependencyError
            raise ServiceDependencyError("ToolOrchestrator not available")
        
        self._add_dependency_check("tool_repository", True)
        self._add_dependency_check("tool_orchestrator", True)
        
        logger.info("[ToolService] Dependencies verified")
    
    def _perform_health_checks(self) -> Dict[str, bool]:
        """Perform health checks."""
        checks = super()._perform_health_checks()
        
        # Check repository availability
        checks["repository_available"] = self.repository is not None
        
        # Check orchestrator availability
        checks["orchestrator_available"] = self.orchestrator is not None
        
        # Check if tools are loaded
        try:
            tool_count = self.repository.count()
            checks["tools_loaded"] = tool_count > 0
        except Exception:
            checks["tools_loaded"] = False
        
        return checks
    
    # === Tool Discovery Operations ===
    
    @track_metrics
    def get_tool(
        self,
        tool_id: str,
        context: ServiceContext
    ) -> ServiceResult[Dict[str, Any]]:
        """Get tool information by ID.
        
        Args:
            tool_id: Tool identifier (e.g., 'ba_remember')
            context: Service context
            
        Returns:
            ServiceResult with tool information
        """
        try:
            tool = self.repository.get_by_id(tool_id)
            
            if not tool:
                return ServiceResult.fail(
                    f"Tool '{tool_id}' not found",
                    error_code="TOOL_NOT_FOUND"
                )
            
            return ServiceResult.ok(self._tool_to_dict(tool))
            
        except Exception as e:
            logger.error(f"[ToolService] Error getting tool {tool_id}: {e}")
            return ServiceResult.fail(str(e), error_code="GET_TOOL_ERROR")
    
    @track_metrics
    def list_tools(
        self,
        category: Optional[str] = None,
        feature: Optional[str] = None,
        limit: Optional[int] = None,
        context: Optional[ServiceContext] = None
    ) -> ServiceResult[List[Dict[str, Any]]]:
        """List available tools with optional filtering.
        
        Args:
            category: Optional category filter (e.g., 'Memory')
            feature: Optional feature filter (e.g., 'ba_memory_tools')
            limit: Optional result limit
            context: Service context
            
        Returns:
            ServiceResult with list of tools
        """
        try:
            # Build query options
            filters = []
            if category:
                filters.append(QueryFilter('category', 'eq', category))
            if feature:
                filters.append(QueryFilter('feature_name', 'eq', feature))
            
            options = QueryOptions(
                filters=filters if filters else None,
                limit=limit,
                sort_by='name'
            )
            
            tools = self.repository.find(options)
            
            return ServiceResult.ok(
                [self._tool_to_dict(t) for t in tools],
                count=len(tools)
            )
            
        except Exception as e:
            logger.error(f"[ToolService] Error listing tools: {e}")
            return ServiceResult.fail(str(e), error_code="LIST_TOOLS_ERROR")
    
    @track_metrics
    def search_tools(
        self,
        query: str,
        category: Optional[str] = None,
        limit: int = 10,
        context: Optional[ServiceContext] = None
    ) -> ServiceResult[List[Dict[str, Any]]]:
        """Search tools by description.
        
        Args:
            query: Search query
            category: Optional category filter
            limit: Maximum results
            context: Service context
            
        Returns:
            ServiceResult with matching tools
        """
        try:
            # Get filtered tools
            if category:
                tools = self.repository.get_by_category(category)
            else:
                tools = self.repository.get_all()
            
            # Filter by search query
            query_lower = query.lower()
            matching_tools = [
                t for t in tools
                if query_lower in t.description.lower() or query_lower in t.name.lower()
            ]
            
            # Apply limit
            matching_tools = matching_tools[:limit]
            
            return ServiceResult.ok(
                [self._tool_to_dict(t) for t in matching_tools],
                count=len(matching_tools),
                query=query
            )
            
        except Exception as e:
            logger.error(f"[ToolService] Error searching tools: {e}")
            return ServiceResult.fail(str(e), error_code="SEARCH_TOOLS_ERROR")
    
    @track_metrics
    def get_tool_categories(
        self,
        context: Optional[ServiceContext] = None
    ) -> ServiceResult[List[str]]:
        """Get list of tool categories.
        
        Args:
            context: Service context
            
        Returns:
            ServiceResult with list of unique categories
        """
        try:
            tools = self.repository.get_all()
            
            # Extract unique categories
            categories = set()
            for tool in tools:
                if tool.category:
                    categories.add(tool.category)
            
            return ServiceResult.ok(
                sorted(list(categories)),
                count=len(categories)
            )
            
        except Exception as e:
            logger.error(f"[ToolService] Error getting categories: {e}")
            return ServiceResult.fail(str(e), error_code="GET_CATEGORIES_ERROR")
    
    # === Tool Execution Operations ===
    
    @track_metrics
    def execute_tool(
        self,
        tool_id: str,
        parameters: Dict[str, Any],
        context: ServiceContext
    ) -> ServiceResult[Any]:
        """Execute a tool with given parameters.
        
        Args:
            tool_id: Tool identifier
            parameters: Tool parameters
            context: Service context
            
        Returns:
            ServiceResult with tool execution result
        """
        try:
            # Verify tool exists
            if not self.repository.exists(tool_id):
                return ServiceResult.fail(
                    f"Tool '{tool_id}' not found",
                    error_code="TOOL_NOT_FOUND"
                )
            
            # Execute via orchestrator
            logger.debug(f"[ToolService] Executing tool: {tool_id}")
            result = self.orchestrator.execute_tool(tool_id, parameters)
            
            # Check result
            if result.get('success', False):
                return ServiceResult.ok(
                    result.get('result'),
                    execution_time_ms=result.get('execution_time_ms')
                )
            else:
                return ServiceResult.fail(
                    result.get('error', 'Tool execution failed'),
                    error_code="TOOL_EXECUTION_FAILED"
                )
            
        except Exception as e:
            logger.error(f"[ToolService] Error executing tool {tool_id}: {e}")
            return ServiceResult.fail(str(e), error_code="EXECUTION_ERROR")
    
    @track_metrics
    def execute_tool_with_fallback(
        self,
        tool_id: str,
        parameters: Dict[str, Any],
        context: ServiceContext
    ) -> ServiceResult[Any]:
        """Execute tool with fallback mechanism.
        
        Args:
            tool_id: Tool identifier
            parameters: Tool parameters
            context: Service context
            
        Returns:
            ServiceResult with tool execution result
        """
        try:
            # Verify tool exists
            if not self.repository.exists(tool_id):
                return ServiceResult.fail(
                    f"Tool '{tool_id}' not found",
                    error_code="TOOL_NOT_FOUND"
                )
            
            # Execute with fallback
            logger.debug(f"[ToolService] Executing tool with fallback: {tool_id}")
            
            if hasattr(self.orchestrator, 'execute_tool_with_fallback'):
                result = self.orchestrator.execute_tool_with_fallback(
                    tool_id=tool_id,
                    parameters=parameters,
                    fallback_strategy='alternative'
                )
            else:
                # Fallback to regular execution
                result = self.orchestrator.execute_tool(tool_id, parameters)
            
            # Check result
            if result.get('success', False):
                return ServiceResult.ok(
                    result.get('result'),
                    execution_time_ms=result.get('execution_time_ms'),
                    fallback_used=result.get('fallback_used', False)
                )
            else:
                return ServiceResult.fail(
                    result.get('error', 'Tool execution failed'),
                    error_code="TOOL_EXECUTION_FAILED"
                )
            
        except Exception as e:
            logger.error(f"[ToolService] Error executing tool {tool_id}: {e}")
            return ServiceResult.fail(str(e), error_code="EXECUTION_ERROR")
    
    # === Helper Methods ===
    
    def _tool_to_dict(self, tool: Tool) -> Dict[str, Any]:
        """Convert Tool entity to dictionary.
        
        Args:
            tool: Tool entity
            
        Returns:
            Tool as dictionary
        """
        return {
            'id': tool.id,
            'name': tool.name,
            'description': tool.description,
            'feature_name': tool.feature_name,
            'category': tool.category,
            'parameters': tool.parameters
        }


# Factory function
def create_tool_service(
    tool_repository: ToolRepository,
    tool_orchestrator
) -> ToolService:
    """Create tool service.
    
    Args:
        tool_repository: ToolRepository instance
        tool_orchestrator: ToolOrchestrator instance
        
    Returns:
        ToolService instance
    """
    service = ToolService(tool_repository, tool_orchestrator)
    
    # Initialize with default context
    from uuid import uuid4
    context = ServiceContext(request_id=f"init-{uuid4().hex[:8]}")
    init_result = service.initialize(context)
    
    if not init_result.success:
        logger.warning(f"[ToolService] Initialization warning: {init_result.error}")
    
    return service
