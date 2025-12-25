"""Config loader for Meister orchestration."""

import yaml
from pathlib import Path
from typing import Dict, Any, Optional


class MeisterConfig:
    """Load and manage Meister configuration."""
    
    def __init__(self, config_path: Optional[str] = None):
        """
        Load configuration.
        
        Args:
            config_path: Path to config file (default: meister_config.yaml)
        """
        if config_path is None:
            # Default: look in BA root directory
            ba_root = Path(__file__).parent.parent
            config_path = ba_root / "meister_config.yaml"
        
        self.config_path = Path(config_path)
        self.config = self._load_config()
    
    def _load_config(self) -> Dict[str, Any]:
        """Load YAML config file."""
        if not self.config_path.exists():
            raise FileNotFoundError(f"Config not found: {self.config_path}")
        
        with open(self.config_path, 'r', encoding='utf-8') as f:
            config = yaml.safe_load(f)
        
        return config
    
    # Core settings
    
    @property
    def meister_core_model(self) -> str:
        """Get core Meister model."""
        return self.config.get('meister_core_model', 'phi3:mini')
    
    @property
    def decision_engine_type(self) -> str:
        """Get decision engine type."""
        return self.config.get('decision_engine', {}).get('type', 'hybrid')
    
    # Decision engine settings
    
    def get_rules(self) -> list:
        """Get routing rules."""
        return self.config.get('decision_engine', {}).get('rules', [])
    
    def get_llm_consultation_config(self) -> Dict[str, Any]:
        """Get LLM consultation settings."""
        return self.config.get('decision_engine', {}).get('llm_consultation', {})
    
    # Model registry
    
    def get_all_models(self) -> Dict[str, list]:
        """Get all registered models."""
        return self.config.get('orchestration_models', {})
    
    def get_ollama_models(self) -> list:
        """Get Ollama models."""
        return self.config.get('orchestration_models', {}).get('ollama', [])
    
    def get_groq_models(self) -> list:
        """Get Groq models."""
        return self.config.get('orchestration_models', {}).get('groq', [])
    
    def get_claude_models(self) -> list:
        """Get Claude models."""
        return self.config.get('orchestration_models', {}).get('claude', [])
    
    def get_model_by_id(self, model_id: str) -> Optional[Dict[str, Any]]:
        """
        Get model info by ID.
        
        Args:
            model_id: Model identifier
        
        Returns:
            Model info dict or None
        """
        all_models = self.get_all_models()
        
        for provider, models in all_models.items():
            for model in models:
                if model.get('id') == model_id:
                    return model
        
        return None
    
    # Model loading
    
    def get_preload_models(self) -> list:
        """Get models to preload."""
        return self.config.get('model_loading', {}).get('preload_models', [])
    
    def get_load_on_demand_models(self) -> list:
        """Get models that load on demand."""
        return self.config.get('model_loading', {}).get('load_on_demand', [])
    
    def should_auto_load(self) -> bool:
        """Check if auto-loading enabled."""
        return self.config.get('model_loading', {}).get('auto_load', True)
    
    def get_max_concurrent_models(self) -> int:
        """Get max concurrent models."""
        return self.config.get('model_loading', {}).get('max_concurrent_models', 3)
    
    # Fallback
    
    def get_fallback_chain(self) -> list:
        """Get fallback model chain."""
        fallback = self.config.get('fallback', {})
        return [
            fallback.get('primary'),
            fallback.get('secondary'),
            fallback.get('emergency')
        ]
    
    # Utilities
    
    def reload(self):
        """Reload configuration from file."""
        self.config = self._load_config()
    
    def get_raw_config(self) -> Dict[str, Any]:
        """Get raw config dict."""
        return self.config


# Singleton instance
_config_instance: Optional[MeisterConfig] = None

def get_config(config_path: Optional[str] = None) -> MeisterConfig:
    """
    Get config singleton.
    
    Args:
        config_path: Optional custom config path
    
    Returns:
        MeisterConfig instance
    """
    global _config_instance
    
    if _config_instance is None or config_path is not None:
        _config_instance = MeisterConfig(config_path)
    
    return _config_instance
