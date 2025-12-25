"""
API route definitions - FIXED VERSION
Proper async/sync handling for BA integration
"""

import logging
import asyncio
from concurrent.futures import ThreadPoolExecutor
from fastapi import APIRouter, Depends, HTTPException, status, Request
from slowapi import Limiter
from slowapi.util import get_remote_address

from api.models import (
    ChatRequest,
    ChatResponse,
    ToolRequest,
    ToolResponse,
    ToolsListResponse,
    ToolInfo,
    StatusResponse,
    HealthResponse,
    ErrorResponse
)
from api.auth import get_api_key
from api.ba_wrapper import get_ba_wrapper, BAWrapper
from api.config import get_settings


logger = logging.getLogger(__name__)
router = APIRouter()
settings = get_settings()

# Rate limiter
limiter = Limiter(key_func=get_remote_address)

# Thread pool for running sync BA operations
executor = ThreadPoolExecutor(max_workers=4)


def run_sync_in_async(func, *args, **kwargs):
    """Run synchronous function in async context"""
    loop = asyncio.get_event_loop()
    return loop.run_in_executor(executor, lambda: func(*args, **kwargs))


@router.get(
    "/health",
    response_model=HealthResponse,
    tags=["health"],
    summary="Health check endpoint",
    description="Check if the API is running and healthy"
)
async def health_check() -> HealthResponse:
    """
    Health check endpoint - no authentication required
    
    Returns:
        HealthResponse with status
    """
    return HealthResponse(status="healthy")


@router.get(
    "/status",
    response_model=StatusResponse,
    tags=["status"],
    summary="Get BA system status",
    description="Get detailed status information about the BA system",
    responses={
        401: {"model": ErrorResponse, "description": "Unauthorized"},
        500: {"model": ErrorResponse, "description": "Internal Server Error"}
    }
)
async def get_status(
    request: Request,
    api_key: str = Depends(get_api_key),
    ba: BAWrapper = Depends(get_ba_wrapper)
) -> StatusResponse:
    """
    Get BA system status
    
    Args:
        request: FastAPI request
        api_key: Validated API key
        ba: BA wrapper instance
    
    Returns:
        StatusResponse with system status
    """
    try:
        # Run sync BA call in thread pool
        status_data = await run_sync_in_async(ba.get_status)
        
        return StatusResponse(
            ba_status=status_data.get("ba_status", "unknown"),
            uptime=status_data.get("uptime", 0.0),
            tool_count=status_data.get("tool_count", 0),
            api_version=settings.API_VERSION
        )

    except Exception as e:
        logger.exception(f"Error getting status: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get status: {str(e)}"
        )


@router.get(
    "/tools",
    response_model=ToolsListResponse,
    tags=["tools"],
    summary="List available tools",
    description="Get a list of all available BA tools",
    responses={
        401: {"model": ErrorResponse, "description": "Unauthorized"},
        500: {"model": ErrorResponse, "description": "Internal Server Error"}
    }
)
async def list_tools(
    request: Request,
    api_key: str = Depends(get_api_key),
    ba: BAWrapper = Depends(get_ba_wrapper)
) -> ToolsListResponse:
    """
    List all available tools
    
    Args:
        request: FastAPI request
        api_key: Validated API key
        ba: BA wrapper instance
    
    Returns:
        ToolsListResponse with list of tools
    """
    try:
        # Run sync BA call in thread pool
        tools_data = await run_sync_in_async(ba.get_available_tools)
        
        tools = [
            ToolInfo(
                name=tool.get("name", "unknown"),
                description=tool.get("description", ""),
                parameters=tool.get("parameters", {}),
                category=tool.get("category")
            )
            for tool in tools_data
        ]
        
        return ToolsListResponse(
            tools=tools,
            count=len(tools)
        )

    except Exception as e:
        logger.exception(f"Error listing tools: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to list tools: {str(e)}"
        )


@router.post(
    "/chat",
    response_model=ChatResponse,
    tags=["chat"],
    summary="Chat with BA",
    description="Send a message to the Building Agent and get a response",
    responses={
        401: {"model": ErrorResponse, "description": "Unauthorized"},
        429: {"model": ErrorResponse, "description": "Rate Limit Exceeded"},
        500: {"model": ErrorResponse, "description": "Internal Server Error"}
    }
)
async def chat(
    chat_request: ChatRequest,
    request: Request,
    api_key: str = Depends(get_api_key),
    ba: BAWrapper = Depends(get_ba_wrapper)
) -> ChatResponse:
    """
    Chat with Building Agent
    
    Args:
        chat_request: ChatRequest with message and optional history
        request: FastAPI request
        api_key: Validated API key
        ba: BA wrapper instance
    
    Returns:
        ChatResponse with BA's response
    """
    try:
        # Check if BA is available
        if not ba.is_available():
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="BA system is currently unavailable"
            )
        
        # Run sync BA call in thread pool
        result = await run_sync_in_async(
            ba.chat,
            message=chat_request.message,
            history=chat_request.history
        )
        
        return ChatResponse(
            response=result.get("response", ""),
            tool_calls=result.get("tool_calls"),
            metadata=result.get("metadata")
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.exception(f"Error in chat endpoint: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Chat processing failed: {str(e)}"
        )


@router.post(
    "/tools/{tool_name}",
    response_model=ToolResponse,
    tags=["tools"],
    summary="Execute a specific tool",
    description="Execute a BA tool with the provided parameters",
    responses={
        401: {"model": ErrorResponse, "description": "Unauthorized"},
        404: {"model": ErrorResponse, "description": "Tool Not Found"},
        429: {"model": ErrorResponse, "description": "Rate Limit Exceeded"},
        500: {"model": ErrorResponse, "description": "Internal Server Error"}
    }
)
async def execute_tool(
    tool_name: str,
    tool_request: ToolRequest,
    request: Request,
    api_key: str = Depends(get_api_key),
    ba: BAWrapper = Depends(get_ba_wrapper)
) -> ToolResponse:
    """
    Execute a specific tool
    
    Args:
        tool_name: Name of the tool to execute
        tool_request: ToolRequest with parameters
        request: FastAPI request
        api_key: Validated API key
        ba: BA wrapper instance
    
    Returns:
        ToolResponse with execution result
    """
    try:
        # Check if BA is available
        if not ba.is_available():
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="BA system is currently unavailable"
            )
        
        # Check if tool exists
        available_tools = await run_sync_in_async(ba.get_available_tools)
        tool_names = [t.get("name") for t in available_tools]
        
        if tool_name not in tool_names:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Tool '{tool_name}' not found. Available tools: {', '.join(tool_names)}"
            )
        
        # Execute tool in thread pool
        result = await run_sync_in_async(
            ba.execute_tool,
            tool_name=tool_name,
            parameters=tool_request.parameters
        )
        
        return ToolResponse(**result)

    except HTTPException:
        raise
    except Exception as e:
        logger.exception(f"Error executing tool {tool_name}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Tool execution failed: {str(e)}"
        )
