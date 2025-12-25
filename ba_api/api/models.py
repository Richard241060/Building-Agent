"""
Pydantic models for request/response validation
"""

from typing import Dict, List, Optional, Any
from pydantic import BaseModel, Field
from datetime import datetime


class ChatRequest(BaseModel):
    """Chat request model"""
    message: str = Field(..., description="User message", min_length=1)
    history: Optional[List[Dict[str, str]]] = Field(
        default=None,
        description="Chat history as list of {role, content} dicts"
    )
    stream: bool = Field(default=False, description="Enable streaming response")

    class Config:
        json_schema_extra = {
            "example": {
                "message": "Was sind die Funktionen des Building Agent?",
                "history": [
                    {"role": "user", "content": "Hallo"},
                    {"role": "assistant", "content": "Hallo! Wie kann ich helfen?"}
                ],
                "stream": False
            }
        }


class ToolCall(BaseModel):
    """Tool call information"""
    tool_name: str
    parameters: Dict[str, Any]
    result: Optional[Any] = None


class ChatResponse(BaseModel):
    """Chat response model"""
    response: str = Field(..., description="BA response message")
    tool_calls: Optional[List[ToolCall]] = Field(
        default=None,
        description="List of tool calls made during response"
    )
    metadata: Optional[Dict[str, Any]] = Field(
        default=None,
        description="Additional metadata"
    )
    timestamp: datetime = Field(default_factory=datetime.utcnow)

    class Config:
        json_schema_extra = {
            "example": {
                "response": "Der Building Agent kann Ihnen bei folgenden Aufgaben helfen...",
                "tool_calls": [],
                "metadata": {"tokens_used": 150},
                "timestamp": "2024-01-01T12:00:00Z"
            }
        }


class ToolRequest(BaseModel):
    """Tool execution request"""
    parameters: Dict[str, Any] = Field(
        default_factory=dict,
        description="Tool parameters as key-value pairs"
    )

    class Config:
        json_schema_extra = {
            "example": {
                "parameters": {
                    "query": "search term",
                    "limit": 10
                }
            }
        }


class ToolResponse(BaseModel):
    """Tool execution response"""
    success: bool = Field(..., description="Whether tool execution was successful")
    result: Optional[Any] = Field(default=None, description="Tool execution result")
    error: Optional[str] = Field(default=None, description="Error message if failed")
    execution_time: Optional[float] = Field(default=None, description="Execution time in seconds")
    timestamp: datetime = Field(default_factory=datetime.utcnow)

    class Config:
        json_schema_extra = {
            "example": {
                "success": True,
                "result": {"data": "result data"},
                "error": None,
                "execution_time": 0.5,
                "timestamp": "2024-01-01T12:00:00Z"
            }
        }


class ToolInfo(BaseModel):
    """Tool information model"""
    name: str
    description: str
    parameters: Dict[str, Any]
    category: Optional[str] = None


class ToolsListResponse(BaseModel):
    """List of available tools"""
    tools: List[ToolInfo]
    count: int

    class Config:
        json_schema_extra = {
            "example": {
                "tools": [
                    {
                        "name": "search",
                        "description": "Search for information",
                        "parameters": {"query": "string"},
                        "category": "information"
                    }
                ],
                "count": 1
            }
        }


class StatusResponse(BaseModel):
    """BA system status response"""
    ba_status: str = Field(..., description="BA system status")
    uptime: float = Field(..., description="System uptime in seconds")
    tool_count: int = Field(..., description="Number of available tools")
    api_version: str = Field(..., description="API version")
    timestamp: datetime = Field(default_factory=datetime.utcnow)

    class Config:
        json_schema_extra = {
            "example": {
                "ba_status": "operational",
                "uptime": 3600.0,
                "tool_count": 15,
                "api_version": "1.0.0",
                "timestamp": "2024-01-01T12:00:00Z"
            }
        }


class HealthResponse(BaseModel):
    """Health check response"""
    status: str = Field(..., description="Health status")
    timestamp: datetime = Field(default_factory=datetime.utcnow)

    class Config:
        json_schema_extra = {
            "example": {
                "status": "healthy",
                "timestamp": "2024-01-01T12:00:00Z"
            }
        }


class ErrorResponse(BaseModel):
    """Error response model"""
    error: str = Field(..., description="Error type")
    message: str = Field(..., description="Error message")
    details: Optional[Dict[str, Any]] = Field(default=None, description="Additional error details")
    timestamp: datetime = Field(default_factory=datetime.utcnow)

    class Config:
        json_schema_extra = {
            "example": {
                "error": "ValidationError",
                "message": "Invalid request parameters",
                "details": {"field": "message", "issue": "required"},
                "timestamp": "2024-01-01T12:00:00Z"
            }
        }