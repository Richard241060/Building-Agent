"""
Feature Manifest - Definition und Datenklassen
Definiert das Format für Feature-Manifests (MANIFEST.json)
"""

from dataclasses import dataclass, field, asdict
from typing import List, Optional, Dict, Any, Literal
from pathlib import Path
import json
from enum import Enum


class FeatureType(Enum):
    """Typ des Features"""
    GUI_COMPONENT = "gui_component"
    TOOL = "tool"
    SERVICE = "service"
    BACKGROUND = "background"


class InputType(Enum):
    """Typ eines GUI-Inputs"""
    TEXT = "text"
    NUMBER = "number"
    DROPDOWN = "dropdown"
    CHECKBOX = "checkbox"
    SLIDER = "slider"
    FILE = "file"
    IMAGE = "image"


class OutputType(Enum):
    """Typ eines GUI-Outputs"""
    TEXT = "text"
    MARKDOWN = "markdown"
    JSON = "json"
    IMAGE = "image"
    FILE = "file"


@dataclass
class InputConfig:
    """Konfiguration für einen GUI-Input"""
    name: str
    type: InputType
    label: str
    default: Any = None
    placeholder: str = ""
    choices: List[str] = field(default_factory=list)  # Für Dropdown
    min_value: Optional[float] = None  # Für Number/Slider
    max_value: Optional[float] = None  # Für Number/Slider
    step: Optional[float] = None  # Für Slider
    required: bool = True
    help_text: str = ""
    
    @classmethod
    def from_dict(cls, data: dict) -> 'InputConfig':
        """Erstellt InputConfig aus Dictionary"""
        # Convert type string to enum
        if isinstance(data.get('type'), str):
            data['type'] = InputType(data['type'])
        return cls(**data)
    
    def to_dict(self) -> dict:
        """Konvertiert zu Dictionary"""
        d = asdict(self)
        d['type'] = self.type.value
        return d


@dataclass
class OutputConfig:
    """Konfiguration für einen GUI-Output"""
    name: str
    type: OutputType
    label: str
    
    @classmethod
    def from_dict(cls, data: dict) -> 'OutputConfig':
        """Erstellt OutputConfig aus Dictionary"""
        if isinstance(data.get('type'), str):
            data['type'] = OutputType(data['type'])
        return cls(**data)
    
    def to_dict(self) -> dict:
        """Konvertiert zu Dictionary"""
        d = asdict(self)
        d['type'] = self.type.value
        return d


@dataclass
class ActionConfig:
    """Konfiguration für eine GUI-Action (Button)"""
    name: str
    label: str
    function: str
    variant: str = "primary"  # primary, secondary, stop
    size: str = "lg"  # sm, lg
    
    @classmethod
    def from_dict(cls, data: dict) -> 'ActionConfig':
        """Erstellt ActionConfig aus Dictionary"""
        return cls(**data)
    
    def to_dict(self) -> dict:
        """Konvertiert zu Dictionary"""
        return asdict(self)


@dataclass
class GUIConfig:
    """GUI-Konfiguration für ein Feature"""
    enabled: bool
    tab_title: str
    icon: str = "⚙️"
    inputs: List[InputConfig] = field(default_factory=list)
    outputs: List[OutputConfig] = field(default_factory=list)
    actions: List[ActionConfig] = field(default_factory=list)
    description: str = ""
    
    @classmethod
    def from_dict(cls, data: dict) -> 'GUIConfig':
        """Erstellt GUIConfig aus Dictionary"""
        inputs = [InputConfig.from_dict(i) for i in data.get('inputs', [])]
        outputs = [OutputConfig.from_dict(o) for o in data.get('outputs', [])]
        actions = [ActionConfig.from_dict(a) for a in data.get('actions', [])]
        
        return cls(
            enabled=data.get('enabled', True),
            tab_title=data.get('tab_title', 'Feature'),
            icon=data.get('icon', '⚙️'),
            inputs=inputs,
            outputs=outputs,
            actions=actions,
            description=data.get('description', '')
        )
    
    def to_dict(self) -> dict:
        """Konvertiert zu Dictionary"""
        return {
            'enabled': self.enabled,
            'tab_title': self.tab_title,
            'icon': self.icon,
            'inputs': [i.to_dict() for i in self.inputs],
            'outputs': [o.to_dict() for o in self.outputs],
            'actions': [a.to_dict() for a in self.actions],
            'description': self.description
        }


@dataclass
class FeatureManifest:
    """Vollständiges Feature-Manifest"""
    feature_name: str
    version: str
    type: FeatureType
    author: str
    description: str
    entry_point: str
    main_class: str
    gui_config: Optional[GUIConfig]
    dependencies: List[str] = field(default_factory=list)
    python_version: str = ">=3.13"
    
    @classmethod
    def from_file(cls, manifest_path: Path) -> 'FeatureManifest':
        """Lädt Manifest aus JSON-Datei"""
        with open(manifest_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        return cls.from_dict(data)
    
    @classmethod
    def from_dict(cls, data: dict) -> 'FeatureManifest':
        """Erstellt Manifest aus Dictionary"""
        # Convert type string to enum
        if isinstance(data.get('type'), str):
            data['type'] = FeatureType(data['type'])
        
        # Parse GUI config if present
        gui_config = None
        if 'gui_config' in data and data['gui_config']:
            gui_config = GUIConfig.from_dict(data['gui_config'])
        
        return cls(
            feature_name=data['feature_name'],
            version=data['version'],
            type=data['type'],
            author=data['author'],
            description=data['description'],
            entry_point=data['entry_point'],
            main_class=data['main_class'],
            gui_config=gui_config,
            dependencies=data.get('dependencies', []),
            python_version=data.get('python_version', '>=3.13')
        )
    
    def to_dict(self) -> dict:
        """Konvertiert zu Dictionary"""
        return {
            'feature_name': self.feature_name,
            'version': self.version,
            'type': self.type.value,
            'author': self.author,
            'description': self.description,
            'entry_point': self.entry_point,
            'main_class': self.main_class,
            'gui_config': self.gui_config.to_dict() if self.gui_config else None,
            'dependencies': self.dependencies,
            'python_version': self.python_version
        }
    
    def to_file(self, manifest_path: Path):
        """Speichert Manifest als JSON-Datei"""
        with open(manifest_path, 'w', encoding='utf-8') as f:
            json.dump(self.to_dict(), f, indent=2)
    
    def validate(self) -> tuple[bool, List[str]]:
        """
        Validiert das Manifest
        
        Returns:
            Tuple of (is_valid, error_messages)
        """
        errors = []
        
        # Required fields
        if not self.feature_name:
            errors.append("feature_name is required")
        
        if not self.version:
            errors.append("version is required")
        
        if not self.entry_point:
            errors.append("entry_point is required")
        
        if not self.main_class:
            errors.append("main_class is required")
        
        # GUI config validation
        if self.gui_config:
            if not self.gui_config.tab_title:
                errors.append("gui_config.tab_title is required when GUI is enabled")
            
            if not self.gui_config.actions:
                errors.append("gui_config.actions is required (at least one action)")
            
            # Check that all action functions are unique
            action_names = [a.function for a in self.gui_config.actions]
            if len(action_names) != len(set(action_names)):
                errors.append("gui_config.actions must have unique function names")
        
        return len(errors) == 0, errors


# Example manifest for reference
EXAMPLE_MANIFEST = {
    "feature_name": "calculator",
    "version": "1.0.0",
    "type": "gui_component",
    "author": "BA1.0",
    "description": "Simple calculator for basic arithmetic",
    "entry_point": "src/calculator.py",
    "main_class": "Calculator",
    "gui_config": {
        "enabled": True,
        "tab_title": "Calculator",
        "icon": "🧮",
        "description": "Perform basic arithmetic operations",
        "inputs": [
            {
                "name": "number1",
                "type": "number",
                "label": "First Number",
                "default": 0,
                "required": True
            },
            {
                "name": "operation",
                "type": "dropdown",
                "label": "Operation",
                "choices": ["+", "-", "*", "/"],
                "default": "+",
                "required": True
            },
            {
                "name": "number2",
                "type": "number",
                "label": "Second Number",
                "default": 0,
                "required": True
            }
        ],
        "outputs": [
            {
                "name": "result",
                "type": "text",
                "label": "Result"
            }
        ],
        "actions": [
            {
                "name": "calculate",
                "label": "Calculate",
                "function": "calculate",
                "variant": "primary"
            }
        ]
    },
    "dependencies": [],
    "python_version": ">=3.13"
}
