"""
Component Exporter - Exportiert BA Komponenten in neue Projekte.
"""

from pathlib import Path
from typing import List, Optional
import shutil
from .component_registry import ComponentRegistry


class ComponentExporter:
    """Exportiert Komponenten in neue Projekte."""
    
    def __init__(self, registry: Optional[ComponentRegistry] = None):
        """Initialize Component Exporter."""
        self.registry = registry or ComponentRegistry()
    
    def export_component(
        self,
        component_name: str,
        target_project: str,
        include_tests: bool = True,
        include_dependencies: bool = True
    ) -> List[str]:
        """
        Exportiert Komponente in Ziel-Projekt.
        
        Args:
            component_name: Name der Komponente
            target_project: Ziel-Projekt Pfad
            include_tests: Tests mit exportieren
            include_dependencies: Dependencies auch exportieren
            
        Returns:
            Liste exportierter Dateien
        """
        component = self.registry.get_component(component_name)
        if not component:
            raise ValueError(f"Component '{component_name}' not found")
        
        print(f"\n[EXPORT] {component_name} → {target_project}")
        
        files_exported = []
        target = Path(target_project)
        source = Path(component.path)
        
        # Komponente kopieren
        if source.is_dir() and source.exists():
            target_dir = target / source.name
            shutil.copytree(source, target_dir, dirs_exist_ok=True)
            files_exported.append(str(target_dir))
            print(f"[COPIED] {source} → {target_dir}")
        else:
            print(f"[WARNING] Source not found: {source}")
        
        # Tests kopieren wenn gewünscht
        if include_tests:
            test_dir = Path("E:\\Building_Agent\\tests")
            if test_dir.exists():
                test_pattern = f"test_{component_name}*.py"
                
                for test_file in test_dir.glob(test_pattern):
                    target_test = target / "tests" / test_file.name
                    target_test.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(test_file, target_test)
                    files_exported.append(str(target_test))
                    print(f"[TEST] {test_file.name} → {target_test}")
        
        return files_exported
