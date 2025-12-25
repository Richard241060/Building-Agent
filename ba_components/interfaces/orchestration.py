"""Abstract interfaces for Meister orchestration."""

from abc import ABC, abstractmethod
from typing import Dict, List, Optional, Any
from dataclasses import dataclass


@dataclass
class RoutingDecision:
    """Routing decision result."""
    action: str
    confidence: float
    reason: str
    context_needed: bool
    estimated_cost: float
    selected_model: Optional[str] = None


class IOrchestrator(ABC):
    """Core orchestration interface."""
    
    @abstractmethod
    def route_request(self, message: str, context: Dict) -> RoutingDecision:
        """Analyze request and decide routing."""
        pass
    
    @abstractmethod
    def answer_request(self, message: str, context: Dict, model: Optional[str] = None) -> str:
        """Answer request using specified model."""
        pass


class IDecisionEngine(ABC):
    """Decision logic interface."""
    
    @abstractmethod
    def decide(self, message: str, context: Dict) -> RoutingDecision:
        """Make routing decision."""
        pass
    
    @abstractmethod
    def select_model(self, task_type: str, complexity: str) -> str:
        """Select best model for task."""
        pass


class IModelRegistry(ABC):
    """Model management interface."""
    
    @abstractmethod
    def get_available_models(self, filter_type: Optional[str] = None) -> List[Dict]:
        """Get available models."""
        pass
    
    @abstractmethod
    def is_model_available(self, model: str) -> bool:
        """Check if model available."""
        pass
    
    @abstractmethod
    def load_model(self, model: str) -> bool:
        """Load model."""
        pass
