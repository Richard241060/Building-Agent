"""Hybrid decision engine - combines rules and LLM oracle."""

from typing import Dict, Optional, Any
from ba_components.interfaces import IDecisionEngine, RoutingDecision
from ba_components.config_loader import get_config
from .rule_engine import RuleEngine
from .llm_oracle import LLMOracle


class HybridEngine(IDecisionEngine):
    """
    Hybrid decision strategy.
    
    80% - Rule Engine (fast, deterministic)
    20% - LLM Oracle (intelligent, adaptive)
    
    Uses Oracle when:
    - No rule matches
    - Rule confidence < threshold
    - Ambiguous requests
    """
    
    def __init__(self, config_path: Optional[str] = None):
        """Initialize hybrid engine."""
        self.config = get_config(config_path)
        self.rule_engine = RuleEngine(config_path)
        self.llm_oracle = LLMOracle(config_path)
        
        oracle_config = self.config.get_llm_consultation_config()
        self.oracle_enabled = oracle_config.get('enabled', True)
        self.confidence_threshold = oracle_config.get('threshold', 0.7)
    
    def decide(self, message: str, context: Dict[str, Any]) -> RoutingDecision:
        """
        Make hybrid routing decision.
        
        Strategy:
        1. Try rule engine first (fast path)
        2. If confidence >= threshold → use rule
        3. If confidence < threshold → consult oracle
        
        Args:
            message: User message
            context: Additional context
        
        Returns:
            RoutingDecision
        """
        # STEP 1: Try rule engine
        rule_decision = self.rule_engine.decide(message, context)
        
        # STEP 2: Check confidence
        if rule_decision.confidence >= self.confidence_threshold:
            # High confidence rule match - use it
            return rule_decision
        
        # STEP 3: Low confidence - consult oracle (if enabled)
        if self.oracle_enabled:
            print(f"[HybridEngine] Rule confidence {rule_decision.confidence:.2f} < {self.confidence_threshold} → consulting Oracle")
            
            try:
                oracle_decision = self.llm_oracle.decide(message, context)
                
                # Use oracle decision if it has higher confidence
                if oracle_decision.confidence > rule_decision.confidence:
                    oracle_decision.reason = f"Oracle: {oracle_decision.reason} (rule was uncertain)"
                    return oracle_decision
                    
            except Exception as e:
                print(f"[HybridEngine] Oracle failed: {e}")
        
        # STEP 4: Fallback to rule decision
        return rule_decision
    
    def select_model(
        self,
        task_type: str,
        complexity: str,
        constraints: Optional[Dict[str, Any]] = None
    ) -> str:
        """
        Select model using hybrid approach.
        
        Args:
            task_type: Type of task
            complexity: simple, medium, complex
            constraints: Optional constraints
        
        Returns:
            Model identifier
        """
        # For simple tasks, use rules (fast)
        if complexity == 'simple':
            return self.rule_engine.select_model(task_type, complexity, constraints)
        
        # For complex tasks, consult oracle (smart)
        if complexity == 'complex' and self.oracle_enabled:
            return self.llm_oracle.select_model(task_type, complexity, constraints)
        
        # Default to rules
        return self.rule_engine.select_model(task_type, complexity, constraints)
    
    def get_stats(self) -> Dict[str, int]:
        """
        Get decision statistics.
        
        Returns:
            Stats dict with counts
        """
        # In production, this would track actual usage
        # For now, return placeholder
        return {
            'total_decisions': 0,
            'rule_based': 0,
            'oracle_consulted': 0,
            'rule_override': 0
        }
