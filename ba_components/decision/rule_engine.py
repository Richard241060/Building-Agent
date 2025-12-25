"""Rule-based decision engine."""

from typing import Dict, List, Optional, Any
from ba_components.interfaces import IDecisionEngine, RoutingDecision
from ba_components.config_loader import get_config


class RuleEngine(IDecisionEngine):
    """
    Pattern-based routing decisions.
    
    Fast, deterministic, handles 80% of requests.
    """
    
    def __init__(self, config_path: Optional[str] = None):
        """Initialize with config."""
        self.config = get_config(config_path)
        self.rules = self.config.get_rules()
    
    def decide(self, message: str, context: Dict[str, Any]) -> RoutingDecision:
        """
        Make routing decision based on rules.
        
        Args:
            message: User message
            context: Additional context
        
        Returns:
            RoutingDecision
        """
        message_lower = message.lower().strip()
        
        # Try each rule
        for rule in self.rules:
            patterns = rule.get('patterns', [])
            
            # Check if any pattern matches
            if any(pattern in message_lower for pattern in patterns):
                # Found matching rule
                return RoutingDecision(
                    action=rule['action'],
                    confidence=rule.get('confidence', 0.8),
                    reason=rule.get('reason', f"Matched rule: {rule['name']}"),
                    context_needed=rule.get('context_needed', True),
                    estimated_cost=self._estimate_cost(rule),
                    selected_model=rule.get('model')
                )
        
        # No rule matched - return low confidence default
        return RoutingDecision(
            action="ANSWER_LOCALLY",
            confidence=0.5,
            reason="No rule matched - attempting local answer",
            context_needed=True,
            estimated_cost=0.0001,
            selected_model="qwen2.5:7b"
        )
    
    def select_model(
        self,
        task_type: str,
        complexity: str,
        constraints: Optional[Dict[str, Any]] = None
    ) -> str:
        """
        Select model based on task type and complexity.
        
        Args:
            task_type: Type of task
            complexity: simple, medium, complex
            constraints: Optional constraints
        
        Returns:
            Model identifier
        """
        # Map task_type to specialization
        task_to_spec = {
            'code': 'code_generation',
            'reasoning': 'complex_reasoning',
            'architecture': 'complex_reasoning',
            'quick_qa': 'quick_qa',
            'general': 'general_reasoning'
        }
        
        specialization = task_to_spec.get(task_type, 'general_reasoning')
        
        # Find rule with matching specialization
        for rule in self.rules:
            if rule.get('action') == 'ANSWER_LOCALLY':
                model = rule.get('model')
                if model:
                    # Check if model matches specialization (simplified)
                    if 'coder' in model and specialization == 'code_generation':
                        return model
                    elif ':32b' in model and specialization == 'complex_reasoning':
                        return model
                    elif 'mini' in model and specialization == 'quick_qa':
                        return model
        
        # Default fallback
        if complexity == 'complex':
            return 'qwen2.5-coder:14b'  # Best available for complex tasks
        elif complexity == 'simple':
            return 'phi3:mini'
        else:
            return 'qwen2.5:7b'
    
    def _estimate_cost(self, rule: Dict[str, Any]) -> float:
        """Estimate cost for rule."""
        action = rule.get('action')
        
        if action == 'ANSWER_LOCALLY':
            return 0.0  # Local is free
        elif action == 'DELEGATE_CLAUDE_TOOLS':
            return 0.01  # Claude API cost
        elif action == 'DELEGATE_ORCHESTRATOR':
            return 0.001  # Orchestrator uses local
        
        return 0.0
    
    def add_rule(self, rule: Dict[str, Any]):
        """Add new rule dynamically."""
        self.rules.append(rule)
    
    def get_matching_rules(self, message: str) -> List[Dict[str, Any]]:
        """
        Get all rules that match message.
        
        Args:
            message: User message
        
        Returns:
            List of matching rules
        """
        message_lower = message.lower()
        matching = []
        
        for rule in self.rules:
            patterns = rule.get('patterns', [])
            if any(pattern in message_lower for pattern in patterns):
                matching.append(rule)
        
        return matching
