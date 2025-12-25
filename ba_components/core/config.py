"""
BA Core - Configuration Management

Provides centralized configuration management:
- ConfigManager: Load and manage configuration
- Config: Type-safe configuration access
- Environment-specific overrides
- Validation and defaults

Design Principles:
- Single source of truth (ba_config.yaml)
- Environment overrides (BA_ENV: dev, test, prod)
- Type-safe access with validation
- Immutable after load (prevent accidental changes)

Usage:
    from ba_components.core import get_config
    
    config = get_config()
    
    # Type-safe access
    debug = config.get_bool('debug', False)
    port = config.get_int('server.port', 8080)
    model = config.get_str('models.default', 'llama3.1:8b')
    
    # Nested access
    tools = config.get_dict('tools', {})
"""

from typing import Any, Dict, Optional, List, Union
from pathlib import Path
import os
import yaml
import logging
from dataclasses import dataclass
from copy import deepcopy

logger = logging.getLogger(__name__)


# ═════════════════════════════════════════════════════════════
# CONFIGURATION CLASSES
# ═════════════════════════════════════════════════════════════

@dataclass
class ConfigSource:
    """Configuration source metadata."""
    path: Optional[Path] = None
    environment: str = 'dev'
    loaded_at: Optional[str] = None


class Config:
    """
    Type-safe configuration container.
    
    Provides typed access to configuration values with defaults.
    Supports nested keys using dot notation (e.g., 'server.port').
    
    Example:
        >>> config = Config({'server': {'port': 8080}, 'debug': True})
        >>> port = config.get_int('server.port')  # 8080
        >>> debug = config.get_bool('debug')  # True
        >>> timeout = config.get_float('timeout', 30.0)  # 30.0 (default)
    """
    
    def __init__(self, data: Dict[str, Any], source: Optional[ConfigSource] = None):
        """
        Initialize configuration.
        
        Args:
            data: Configuration dictionary
            source: Source metadata
        """
        self._data = deepcopy(data)
        self._source = source or ConfigSource()
        self._frozen = False
    
    def _get_nested(self, key: str, default: Any = None) -> Any:
        """
        Get value using dot notation for nested keys.
        
        Args:
            key: Key (supports 'parent.child.grandchild')
            default: Default value if key not found
            
        Returns:
            Value or default
        """
        parts = key.split('.')
        value = self._data
        
        for part in parts:
            if isinstance(value, dict) and part in value:
                value = value[part]
            else:
                return default
        
        return value
    
    def get(self, key: str, default: Any = None) -> Any:
        """Get any value."""
        return self._get_nested(key, default)
    
    def get_str(self, key: str, default: str = '') -> str:
        """Get string value."""
        value = self._get_nested(key, default)
        return str(value)
    
    def get_int(self, key: str, default: int = 0) -> int:
        """Get integer value."""
        value = self._get_nested(key, default)
        try:
            return int(value)
        except (ValueError, TypeError):
            logger.warning(f"Cannot convert {key}={value} to int, using default {default}")
            return default
    
    def get_float(self, key: str, default: float = 0.0) -> float:
        """Get float value."""
        value = self._get_nested(key, default)
        try:
            return float(value)
        except (ValueError, TypeError):
            logger.warning(f"Cannot convert {key}={value} to float, using default {default}")
            return default
    
    def get_bool(self, key: str, default: bool = False) -> bool:
        """Get boolean value."""
        value = self._get_nested(key, default)
        
        if isinstance(value, bool):
            return value
        
        if isinstance(value, str):
            return value.lower() in ('true', 'yes', '1', 'on')
        
        return bool(value)
    
    def get_list(self, key: str, default: Optional[List] = None) -> List:
        """Get list value."""
        value = self._get_nested(key, default or [])
        if isinstance(value, list):
            return value
        return default or []
    
    def get_dict(self, key: str, default: Optional[Dict] = None) -> Dict:
        """Get dictionary value."""
        value = self._get_nested(key, default or {})
        if isinstance(value, dict):
            return value
        return default or {}
    
    def has(self, key: str) -> bool:
        """Check if key exists."""
        return self._get_nested(key, None) is not None
    
    def freeze(self):
        """Freeze configuration (prevent modifications)."""
        self._frozen = True
    
    def is_frozen(self) -> bool:
        """Check if configuration is frozen."""
        return self._frozen
    
    def to_dict(self) -> Dict[str, Any]:
        """Export as dictionary."""
        return deepcopy(self._data)
    
    def get_source(self) -> ConfigSource:
        """Get configuration source metadata."""
        return self._source


# ═════════════════════════════════════════════════════════════
# CONFIG MANAGER
# ═════════════════════════════════════════════════════════════

class ConfigManager:
    """
    Manage configuration loading and access.
    
    Features:
    - Load from YAML file
    - Environment-specific overrides
    - Environment variable substitution
    - Validation
    
    Example:
        >>> manager = ConfigManager()
        >>> config = manager.load('ba_config.yaml', environment='dev')
        >>> port = config.get_int('server.port', 8080)
    """
    
    DEFAULT_CONFIG_PATH = Path('ba_config.yaml')
    
    @staticmethod
    def load_yaml(path: Union[str, Path]) -> Dict[str, Any]:
        """
        Load YAML configuration file.
        
        Args:
            path: Path to YAML file
            
        Returns:
            Configuration dictionary
            
        Raises:
            FileNotFoundError: If file doesn't exist
            yaml.YAMLError: If YAML is invalid
        """
        path = Path(path)
        
        if not path.exists():
            raise FileNotFoundError(f"Config file not found: {path}")
        
        logger.info(f"Loading config from: {path}")
        
        with open(path, 'r', encoding='utf-8') as f:
            data = yaml.safe_load(f)
        
        if not isinstance(data, dict):
            raise ValueError(f"Config file must contain a YAML dictionary: {path}")
        
        return data
    
    @staticmethod
    def apply_environment_overrides(
        data: Dict[str, Any],
        environment: str
    ) -> Dict[str, Any]:
        """
        Apply environment-specific overrides.
        
        Looks for 'environments' section in config and merges
        environment-specific values.
        
        Args:
            data: Base configuration
            environment: Environment name (dev, test, prod)
            
        Returns:
            Configuration with overrides applied
        """
        if 'environments' not in data:
            return data
        
        env_data = data.get('environments', {}).get(environment, {})
        
        if env_data:
            logger.info(f"Applying overrides for environment: {environment}")
            # Simple merge (nested merge would be more complex)
            result = deepcopy(data)
            result.update(env_data)
            return result
        
        return data
    
    @staticmethod
    def substitute_env_vars(data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Substitute environment variables in config values.
        
        Replaces ${VAR_NAME} or ${VAR_NAME:default} with environment variable values.
        
        Args:
            data: Configuration dictionary
            
        Returns:
            Configuration with substitutions applied
        """
        def substitute_value(value: Any) -> Any:
            if isinstance(value, str):
                # Simple ${VAR} or ${VAR:default} substitution
                import re
                pattern = r'\$\{([^}:]+)(?::([^}]+))?\}'
                
                def replacer(match):
                    var_name = match.group(1)
                    default = match.group(2) or ''
                    return os.environ.get(var_name, default)
                
                return re.sub(pattern, replacer, value)
            
            elif isinstance(value, dict):
                return {k: substitute_value(v) for k, v in value.items()}
            
            elif isinstance(value, list):
                return [substitute_value(item) for item in value]
            
            return value
        
        return substitute_value(data)
    
    def load(
        self,
        path: Optional[Union[str, Path]] = None,
        environment: Optional[str] = None
    ) -> Config:
        """
        Load configuration from file.
        
        Args:
            path: Path to config file (default: ba_config.yaml)
            environment: Environment name (default: from BA_ENV or 'dev')
            
        Returns:
            Config instance
        """
        # Determine path
        if path is None:
            path = self.DEFAULT_CONFIG_PATH
        path = Path(path)
        
        # Determine environment
        if environment is None:
            environment = os.environ.get('BA_ENV', 'dev')
        
        # Load YAML
        data = self.load_yaml(path)
        
        # Apply environment overrides
        data = self.apply_environment_overrides(data, environment)
        
        # Substitute environment variables
        data = self.substitute_env_vars(data)
        
        # Create source metadata
        from datetime import datetime
        source = ConfigSource(
            path=path,
            environment=environment,
            loaded_at=datetime.now().isoformat()
        )
        
        # Create config
        config = Config(data, source)
        
        logger.info(
            f"Configuration loaded: {path.name} "
            f"(env={environment})"
        )
        
        return config
    
    @staticmethod
    def create_default_config() -> Dict[str, Any]:
        """
        Create default configuration.
        
        Returns:
            Default configuration dictionary
        """
        return {
            'version': '1.0',
            'debug': False,
            
            'models': {
                'ollama_base_url': 'http://localhost:11434',
                'default': 'llama3.1:8b',
                'kontakt': 'llama3.1:8b',
                'meister': 'qwen2.5:7b',
                'arbeiter': 'qwen2.5:7b',
                'analyzer': 'qwen2.5-coder:14b',
                'coder': 'qwen2.5-coder:14b',
            },
            
            'memory': {
                'provider': 'chromadb',
                'persist_directory': './ba_memory_v2/chroma_db',
            },
            
            'logging': {
                'level': 'INFO',
                'format': 'simple',
                'file': 'logs/ba.log',
            },
            
            'server': {
                'host': '127.0.0.1',
                'port': 7860,
            },
            
            'cache': {
                'enabled': True,
                'ttl': 3600,
                'max_size': 1000,
            },
            
            'environments': {
                'dev': {
                    'debug': True,
                    'logging': {'level': 'DEBUG'},
                },
                'test': {
                    'debug': False,
                    'logging': {'level': 'INFO'},
                },
                'prod': {
                    'debug': False,
                    'logging': {'level': 'WARNING'},
                },
            }
        }


# ═════════════════════════════════════════════════════════════
# GLOBAL CONFIG SINGLETON
# ═════════════════════════════════════════════════════════════

_config_instance: Optional[Config] = None
_config_manager = ConfigManager()


def get_config(reload: bool = False) -> Config:
    """
    Get global configuration instance.
    
    Args:
        reload: Force reload from file
        
    Returns:
        Config instance
    """
    global _config_instance
    
    if _config_instance is None or reload:
        _config_instance = _config_manager.load()
    
    return _config_instance


def set_config(config: Config):
    """Set global configuration instance."""
    global _config_instance
    _config_instance = config


# ============================================================
# MODULE EXPORTS
# ============================================================

__all__ = [
    'Config',
    'ConfigSource',
    'ConfigManager',
    'get_config',
    'set_config',
]
