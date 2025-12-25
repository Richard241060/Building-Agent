"""
Blueprint Manager - Verwaltet Blueprints und Templates für neue KI-Systeme.
"""

from pathlib import Path
from typing import Dict, List, Optional, Any
import shutil
import yaml
from datetime import datetime


class BlueprintManager:
    """Verwaltet Blueprints und erstellt neue Projekte."""
    
    def __init__(self, blueprints_dir: str = "E:\\Building_Agent\\blueprints"):
        """Initialize Blueprint Manager."""
        self.blueprints_dir = Path(blueprints_dir)
        self.templates_dir = self.blueprints_dir / "templates"
        self._ensure_directories()
    
    def _ensure_directories(self):
        """Stellt sicher, dass Blueprint-Verzeichnisse existieren."""
        self.blueprints_dir.mkdir(parents=True, exist_ok=True)
        self.templates_dir.mkdir(parents=True, exist_ok=True)
    
    def create_project_from_blueprint(
        self,
        project_name: str,
        target_path: str,
        blueprint: str = "new_ki_project",
        components: Optional[List[str]] = None
    ) -> Dict[str, Any]:
        """Erstellt neues Projekt aus Blueprint."""
        print(f"\n[BLUEPRINT] Creating project: {project_name}")
        
        target = Path(target_path) / project_name
        target.mkdir(parents=True, exist_ok=True)
        
        # Basis-Struktur erstellen
        (target / "config").mkdir(exist_ok=True)
        (target / "tests").mkdir(exist_ok=True)
        (target / "src").mkdir(exist_ok=True)
        
        # Config erstellen
        config = {
            'project_name': project_name,
            'blueprint': blueprint,
            'components': components or [],
            'created': datetime.now().isoformat()
        }
        
        config_file = target / "config" / "project.yaml"
        with open(config_file, 'w', encoding='utf-8') as f:
            yaml.dump(config, f)
        
        print(f"[CREATED] {target}")
        
        return config
    
    def list_blueprints(self) -> List[str]:
        """Listet verfügbare Blueprints."""
        return ["new_ki_project", "plugin_template", "microservice_template"]
