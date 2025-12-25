"""
Component Registry - Zentrale Registry aller BA1.0 Komponenten.
"""

from pathlib import Path
from typing import List, Optional, Dict
import yaml
from . import ComponentInfo


class ComponentRegistry:
    """Registry aller verfügbaren Komponenten."""
    
    def __init__(self, manifest_path: str = "E:\\Building_Agent\\COMPONENT_MANIFEST.yaml"):
        """Initialize Component Registry."""
        self.manifest_path = Path(manifest_path)
        self.components: Dict[str, ComponentInfo] = {}
        self._load_manifest()
    
    def _load_manifest(self):
        """Lädt Component Manifest."""
        if not self.manifest_path.exists():
            self._create_default_manifest()
        
        with open(self.manifest_path, 'r', encoding='utf-8') as f:
            manifest = yaml.safe_load(f)
        
        for name, info in manifest.get('components', {}).items():
            self.components[name] = ComponentInfo(
                name=name,
                version=info['version'],
                description=info['description'],
                path=info['path'],
                dependencies=info.get('dependencies', []),
                test_coverage=info.get('test_coverage', 0.0),
                status=info.get('status', 'stable')
            )
    
    def _create_default_manifest(self):
        """Erstellt Standard-Manifest mit BA1.0 Komponenten."""
        default_manifest = {
            'version': '1.0',
            'components': {
                'plugin_system': {
                    'version': '1.0.0',
                    'description': 'Complete plugin system with hot-reload',
                    'path': 'E:\\Building_Agent\\plugin_system',
                    'dependencies': ['watchdog'],
                    'test_coverage': 0.87,
                    'status': 'stable'
                },
                'memory_rag': {
                    'version': '1.0.0',
                    'description': 'ChromaDB-based memory and RAG system',
                    'path': 'E:\\Building_Agent\\data\\chroma_db',
                    'dependencies': ['chromadb'],
                    'test_coverage': 0.0,
                    'status': 'stable'
                },
                'hot_reload': {
                    'version': '1.0.0',
                    'description': 'Hot-reload system for plugins',
                    'path': 'E:\\Building_Agent\\plugin_system\\hot_reload',
                    'dependencies': ['watchdog'],
                    'test_coverage': 0.0,
                    'status': 'stable'
                }
            }
        }
        
        self.manifest_path.parent.mkdir(parents=True, exist_ok=True)
        with open(self.manifest_path, 'w', encoding='utf-8') as f:
            yaml.dump(default_manifest, f, default_flow_style=False)
    
    def get_component(self, name: str) -> Optional[ComponentInfo]:
        """Gibt Komponenten-Info zurück."""
        return self.components.get(name)
    
    def list_components(self) -> List[ComponentInfo]:
        """Listet alle Komponenten."""
        return list(self.components.values())
