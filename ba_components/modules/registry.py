"""Module Registry - Manages specialized modules."""

import yaml
import re
from typing import Dict, List, Optional, Any
from pathlib import Path
from dataclasses import dataclass


@dataclass
class ModuleInfo:
    """Information about a module."""
    id: str
    name: str
    category: str
    role: str
    description: str
    model: str
    fallback: str
    strengths: List[str]
    use_cases: List[str]
    priority: int
    requires_upgrade: bool = False


class ModulRegistry:
    """
    Registry of specialized modules.
    
    Modules are specialized models/agents for specific tasks:
    - Kontakt: Conversational specialist (user interface)
    - Coder: Code generation
    - Debugger: Error analysis
    - Analyst: System analysis
    - Documenter: Documentation
    """
    
    def __init__(self, config_path: Optional[str] = None):
        """
        Initialize module registry.
        
        Args:
            config_path: Optional path to modul_registry.yaml
        """
        if config_path is None:
            config_path = Path(__file__).parent.parent.parent / "modul_registry.yaml"
        
        self.config_path = Path(config_path)
        self.modules: Dict[str, ModuleInfo] = {}
        self.categories: List[str] = []
        self.selection_rules: List[Dict[str, Any]] = []
        self.default_module: str = "contact"
        
        self._load_config()
    
    def _load_config(self):
        """Load module configuration from YAML."""
        try:
            with open(self.config_path, 'r', encoding='utf-8') as f:
                config = yaml.safe_load(f)
            
            # Load categories
            self.categories = config.get('categories', [])
            
            # Load modules
            modules_config = config.get('modules', {})
            for module_id, module_data in modules_config.items():
                self.modules[module_id] = ModuleInfo(
                    id=module_data['id'],
                    name=module_data['name'],
                    category=module_data['category'],
                    role=module_data['role'],
                    description=module_data['description'],
                    model=module_data['model'],
                    fallback=module_data['fallback'],
                    strengths=module_data['strengths'],
                    use_cases=module_data['use_cases'],
                    priority=module_data['priority'],
                    requires_upgrade=module_data.get('requires_upgrade', False)
                )
            
            # Load selection rules
            self.selection_rules = config.get('selection_rules', [])
            
            # Load default module
            self.default_module = config.get('default_module', 'contact')
            
            print(f"[ModulRegistry] Loaded {len(self.modules)} modules")
            
        except Exception as e:
            print(f"[ModulRegistry] Error loading config: {e}")
            # Fallback: Create minimal contact module
            self.modules['contact'] = ModuleInfo(
                id='contact',
                name='Kontakt',
                category='conversation',
                role='conversation_specialist',
                description='Default conversational module',
                model='llama3.1:8b',
                fallback='qwen2.5:7b',
                strengths=['conversation'],
                use_cases=['general'],
                priority=100
            )
    
    def get_module(self, module_id: str) -> Optional[ModuleInfo]:
        """
        Get module by ID.
        
        Args:
            module_id: Module identifier
        
        Returns:
            ModuleInfo or None
        """
        return self.modules.get(module_id)
    
    def get_all_modules(self) -> List[ModuleInfo]:
        """
        Get all modules.
        
        Returns:
            List of ModuleInfo
        """
        return list(self.modules.values())
    
    def get_modules_by_category(self, category: str) -> List[ModuleInfo]:
        """
        Get modules by category.
        
        Args:
            category: Category name
        
        Returns:
            List of ModuleInfo
        """
        return [
            module for module in self.modules.values()
            if module.category == category
        ]
    
    def select_module(self, task: str, context: Optional[Dict[str, Any]] = None) -> str:
        """
        Select appropriate module for task.
        
        Uses pattern matching from selection_rules.
        
        Args:
            task: Task description
            context: Optional context
        
        Returns:
            Module ID
        """
        task_lower = task.lower()
        
        # Try pattern matching
        for rule in self.selection_rules:
            pattern = rule.get('pattern', '')
            if re.search(pattern, task_lower):
                module_id = rule.get('module')
                confidence = rule.get('confidence', 0.8)
                
                print(f"[ModulRegistry] Pattern match: '{pattern}' → {module_id} ({confidence:.2f})")
                return module_id
        
        # No pattern matched - use default
        print(f"[ModulRegistry] No pattern match → default: {self.default_module}")
        return self.default_module
    
    def get_available_modules(self, exclude_upgrade_required: bool = True) -> List[str]:
        """
        Get list of available module IDs.
        
        Args:
            exclude_upgrade_required: Exclude modules requiring hardware upgrade
        
        Returns:
            List of module IDs
        """
        modules = []
        for module_id, module in self.modules.items():
            if exclude_upgrade_required and module.requires_upgrade:
                continue
            modules.append(module_id)
        
        return modules
    
    def get_module_model(self, module_id: str) -> str:
        """
        Get model for module.
        
        Args:
            module_id: Module identifier
        
        Returns:
            Model identifier
        """
        module = self.get_module(module_id)
        if module:
            return module.model
        return "qwen2.5:7b"  # Fallback
    
    def get_stats(self) -> Dict[str, Any]:
        """
        Get registry statistics.
        
        Returns:
            Statistics dict
        """
        return {
            'total_modules': len(self.modules),
            'categories': len(self.categories),
            'selection_rules': len(self.selection_rules),
            'default_module': self.default_module,
            'modules_by_category': {
                category: len(self.get_modules_by_category(category))
                for category in self.categories
            }
        }


# Singleton
_module_registry_instance: Optional[ModulRegistry] = None

def get_module_registry(config_path: Optional[str] = None) -> ModulRegistry:
    """
    Get module registry singleton.
    
    Args:
        config_path: Optional custom config path
    
    Returns:
        ModulRegistry instance
    """
    global _module_registry_instance
    
    if _module_registry_instance is None or config_path is not None:
        _module_registry_instance = ModulRegistry(config_path)
    
    return _module_registry_instance
