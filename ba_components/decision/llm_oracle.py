"""LLM-based decision oracle for complex routing."""

import json
import requests
import os
from typing import Dict, Optional, Any
from ba_components.interfaces import IDecisionEngine, RoutingDecision
from ba_components.config_loader import get_config
from ba_components.models import get_registry


class LLMOracle(IDecisionEngine):
    """
    Consults LLM for routing decisions when rules are uncertain.
    
    Used for 20% of requests where pattern matching is insufficient.
    """
    
    def __init__(self, config_path: Optional[str] = None):
        """Initialize oracle."""
        self.config = get_config(config_path)
        self.registry = get_registry(config_path)
        
        oracle_config = self.config.get_llm_consultation_config()
        self.oracle_model = oracle_config.get('model', 'qwen2.5:7b')
        self.timeout = oracle_config.get('timeout', 60)
        self.prompt_template = oracle_config.get('prompt_template', '')
        self.ollama_url = os.getenv('OLLAMA_BASE_URL', 'http://localhost:11434')
    
    def decide(self, message: str, context: Dict[str, Any]) -> RoutingDecision:
        """
        Consult LLM for routing decision.
        
        Args:
            message: User message
            context: Additional context
        
        Returns:
            RoutingDecision
        """
        # Build prompt
        models_info = self._get_models_summary()
        
        prompt = self.prompt_template.format(
            request=message,
            models=models_info
        )
        
        try:
            # Call Ollama with Oracle model
            response = self._call_ollama(prompt)
            
            if response:
                # Parse JSON response
                decision_data = json.loads(response)
                
                # CRITICAL FIX: Extract only model ID (before any colon after space)
                # Format: "qwen2.5:7b: general_reasoning" → "qwen2.5:7b"
                raw_model = decision_data.get('model')
                selected_model = self._extract_model_id(raw_model) if raw_model else None
                
                return RoutingDecision(
                    action=decision_data.get('action', 'ANSWER_LOCALLY'),
                    confidence=decision_data.get('confidence', 0.7),
                    reason=decision_data.get('reason', 'Oracle decision'),
                    context_needed=True,
                    estimated_cost=self._estimate_cost(decision_data.get('action')),
                    selected_model=selected_model
                )
            else:
                # Fallback if Oracle fails
                return self._fallback_decision()
                
        except Exception as e:
            print(f"[LLMOracle] Error: {e}")
            return self._fallback_decision()
    
    def select_model(
        self,
        task_type: str,
        complexity: str,
        constraints: Optional[Dict[str, Any]] = None
    ) -> str:
        """
        Select model by consulting Oracle.
        
        Args:
            task_type: Type of task
            complexity: simple, medium, complex
            constraints: Optional constraints
        
        Returns:
            Model identifier
        """
        # Build consultation prompt
        prompt = f"""
        Task: {task_type}
        Complexity: {complexity}
        Constraints: {constraints or {}}
        
        Available models:
        {self._get_models_summary()}
        
        Which model is best suited?
        Respond with JSON: {{"model": "model_id", "reason": "..."}}
        """
        
        try:
            response = self._call_ollama(prompt)
            if response:
                data = json.loads(response)
                raw_model = data.get('model', 'qwen2.5:7b')
                # CRITICAL FIX: Extract only model ID
                return self._extract_model_id(raw_model)
        except:
            pass
        
        # Fallback to registry
        return self.registry.get_best_model_for_task(
            task_type=task_type,
            local_only=constraints.get('local_only', True) if constraints else True
        ) or 'qwen2.5:7b'
    
    def _call_ollama(self, prompt: str) -> Optional[str]:
        """Call Ollama API."""
        try:
            # CRITICAL: Add language instruction to prevent Chinese responses
            # qwen2.5:7b is a Chinese model - needs explicit English instruction
            full_prompt = (
                "IMPORTANT: You must respond in English only. "
                "Never use Chinese characters in your response.\n\n"
                + prompt
            )
            
            response = requests.post(
                f"{self.ollama_url}/api/generate",
                json={
                    "model": self.oracle_model,
                    "prompt": full_prompt,
                    "format": "json",
                    "stream": False
                },
                timeout=self.timeout
            )
            
            if response.status_code == 200:
                data = response.json()
                return data.get('response', '')
            
            return None
            
        except Exception as e:
            print(f"[LLMOracle] Ollama call failed: {e}")
            return None
    
    def _get_models_summary(self) -> str:
        """Get summary of available models."""
        models = self.registry.get_available_models(filter_type='ollama')
        
        summary = []
        for model in models:
            if model.get('available'):
                summary.append(
                    f"- {model['id']}: {model['specialization']} "
                    f"(quality: {model['quality']}, speed: {model['speed']})"
                )
        
        return "\n".join(summary)
    
    def _estimate_cost(self, action: str) -> float:
        """Estimate cost for action."""
        if action == 'ANSWER_LOCALLY':
            return 0.0
        elif action == 'DELEGATE_CLAUDE_TOOLS':
            return 0.01
        else:
            return 0.001
    
    def _fallback_decision(self) -> RoutingDecision:
        """Fallback decision if Oracle fails."""
        return RoutingDecision(
            action="ANSWER_LOCALLY",
            confidence=0.6,
            reason="Oracle unavailable - using fallback",
            context_needed=True,
            estimated_cost=0.0,
            selected_model="qwen2.5:7b"
        )
    
    def _extract_model_id(self, raw_model: str) -> str:
        """
        Extract clean model ID from LLM response.
        
        Handles formats like:
        - "qwen2.5:7b: general_reasoning" → "qwen2.5:7b"
        - "qwen2.5:7b" → "qwen2.5:7b"
        
        Args:
            raw_model: Raw model string from LLM
        
        Returns:
            Clean model ID
        """
        if not raw_model:
            return "qwen2.5:7b"
        
        # Split by space to separate ID from description
        # "qwen2.5:7b: general_reasoning" → ["qwen2.5:7b:", "general_reasoning"]
        parts = raw_model.split()
        
        if len(parts) > 0:
            # Take first part and remove trailing colon if present
            model_id = parts[0].rstrip(':')
            return model_id
        
        return raw_model
