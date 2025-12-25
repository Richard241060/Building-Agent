"""
Template Manager - Verwaltet Feature Templates für BA Factory.
"""

from pathlib import Path
from typing import Dict, List, Optional, Any
import yaml
import shutil
import re


class TemplateManager:
    """Verwaltet und lädt Feature Templates."""
    
    def __init__(self, templates_dir: str = "E:\\Building_Agent\\templates"):
        """
        Initialize Template Manager.
        
        Args:
            templates_dir: Verzeichnis mit Templates
        """
        self.templates_dir = Path(templates_dir)
        self.templates: Dict[str, dict] = {}
        self._ensure_templates_dir()
        self._load_templates()
    
    def _ensure_templates_dir(self):
        """Stellt sicher, dass Template-Verzeichnis existiert."""
        if not self.templates_dir.exists():
            self.templates_dir.mkdir(parents=True, exist_ok=True)
            print(f"[TEMPLATE] Created templates directory: {self.templates_dir}")
    
    def _load_templates(self):
        """Lädt alle verfügbaren Templates."""
        if not self.templates_dir.exists():
            return
        
        for template_dir in self.templates_dir.iterdir():
            if template_dir.is_dir():
                template_config = self._load_template_config(template_dir)
                if template_config:
                    self.templates[template_dir.name] = template_config
                    print(f"[TEMPLATE] Loaded: {template_dir.name}")
    
    def _load_template_config(self, template_dir: Path) -> Optional[dict]:
        """
        Lädt Template Konfiguration.
        
        Args:
            template_dir: Template Verzeichnis
            
        Returns:
            Template Config oder None
        """
        config_file = template_dir / "template.yaml"
        
        if config_file.exists():
            try:
                with open(config_file, 'r', encoding='utf-8') as f:
                    return yaml.safe_load(f)
            except Exception as e:
                print(f"[ERROR] Failed to load template config {config_file}: {e}")
                return None
        else:
            # Fallback: Auto-generate config
            return {
                'name': template_dir.name,
                'description': f"Template for {template_dir.name}",
                'version': '1.0.0',
                'variables': self._detect_template_variables(template_dir)
            }
    
    def _detect_template_variables(self, template_dir: Path) -> List[str]:
        """
        Detektiert Template-Variablen automatisch.
        
        Args:
            template_dir: Template Verzeichnis
            
        Returns:
            Liste von Variablen-Namen
        """
        variables = set()
        
        for file_path in template_dir.rglob('*'):
            if file_path.is_file():
                try:
                    content = file_path.read_text(encoding='utf-8')
                    # Suche nach {{variable}} Pattern
                    matches = re.findall(r'\{\{(\w+)\}\}', content)
                    variables.update(matches)
                except Exception:
                    # Ignore binary files etc.
                    pass
        
        return sorted(list(variables))
    
    def get_template(self, template_type: str) -> Optional[dict]:
        """
        Gibt Template zurück.
        
        Args:
            template_type: Typ des Templates (z.B. "plugin", "microservice")
            
        Returns:
            Template Config oder None
        """
        return self.templates.get(template_type)
    
    def list_templates(self) -> List[str]:
        """
        Listet alle verfügbaren Templates.
        
        Returns:
            Liste von Template-Namen
        """
        return list(self.templates.keys())
    
    def create_from_template(
        self, 
        template_type: str,
        target_path: str,
        variables: Dict[str, str]
    ) -> List[str]:
        """
        Erstellt Feature aus Template.
        
        Args:
            template_type: Template Typ
            target_path: Ziel-Pfad
            variables: Template Variablen (z.B. {"name": "MyFeature"})
            
        Returns:
            Liste erstellter Dateien
            
        Raises:
            ValueError: Wenn Template nicht gefunden
        """
        template = self.get_template(template_type)
        if not template:
            raise ValueError(f"Template '{template_type}' not found")
        
        print(f"[TEMPLATE] Creating from template: {template_type}")
        print(f"[TEMPLATE] Target: {target_path}")
        print(f"[TEMPLATE] Variables: {variables}")
        
        template_dir = self.templates_dir / template_type
        target = Path(target_path)
        files_created = []
        
        # Alle Template-Dateien kopieren und Variablen ersetzen
        for file_path in template_dir.rglob('*'):
            if file_path.is_file() and file_path.name != 'template.yaml':
                rel_path = file_path.relative_to(template_dir)
                target_file = target / rel_path
                
                # Verzeichnis erstellen
                target_file.parent.mkdir(parents=True, exist_ok=True)
                
                # Datei kopieren und Variablen ersetzen
                try:
                    content = file_path.read_text(encoding='utf-8')
                    processed_content = self._process_template_variables(content, variables)
                    
                    target_file.write_text(processed_content, encoding='utf-8')
                    files_created.append(str(target_file))
                    print(f"[CREATED] {target_file}")
                    
                except Exception as e:
                    print(f"[ERROR] Failed to process {file_path}: {e}")
        
        return files_created
    
    def _process_template_variables(self, content: str, variables: Dict[str, str]) -> str:
        """
        Ersetzt Template-Variablen im Content.
        
        Args:
            content: Template Content
            variables: Variablen-Dictionary
            
        Returns:
            Prozessierter Content
        """
        processed = content
        
        for key, value in variables.items():
            # Standard {{variable}} replacement
            processed = processed.replace(f"{{{{{key}}}}}", value)
            
            # Auch {{VARIABLE}} (uppercase) replacement
            processed = processed.replace(f"{{{{{key.upper()}}}}}", value.upper())
            
            # {{variable_lower}} replacement
            processed = processed.replace(f"{{{{{key}_lower}}}}", value.lower())
            
            # {{variable_title}} replacement
            processed = processed.replace(f"{{{{{key}_title}}}}", value.title())
        
        return processed
    
    def create_template(
        self,
        template_name: str,
        source_path: str,
        template_config: Optional[Dict[str, Any]] = None
    ) -> str:
        """
        Erstellt neues Template aus bestehendem Code.
        
        Args:
            template_name: Name des Templates
            source_path: Quell-Pfad
            template_config: Template Konfiguration
            
        Returns:
            Pfad zum erstellten Template
        """
        template_dir = self.templates_dir / template_name
        source = Path(source_path)
        
        if not source.exists():
            raise FileNotFoundError(f"Source path not found: {source_path}")
        
        print(f"[TEMPLATE] Creating template: {template_name}")
        print(f"[TEMPLATE] From source: {source_path}")
        
        # Source kopieren
        if source.is_file():
            template_dir.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, template_dir / source.name)
        else:
            shutil.copytree(source, template_dir, dirs_exist_ok=True)
        
        # Template Config erstellen
        if not template_config:
            template_config = {
                'name': template_name,
                'description': f"Template created from {source.name}",
                'version': '1.0.0',
                'variables': self._detect_template_variables(template_dir)
            }
        
        # template.yaml schreiben
        config_file = template_dir / "template.yaml"
        with open(config_file, 'w', encoding='utf-8') as f:
            yaml.dump(template_config, f, default_flow_style=False)
        
        # Template in Registry laden
        self.templates[template_name] = template_config
        
        print(f"[TEMPLATE] Created: {template_dir}")
        return str(template_dir)
    
    def validate_template(self, template_type: str) -> Dict[str, Any]:
        """
        Validiert Template auf Vollständigkeit.
        
        Args:
            template_type: Template Typ
            
        Returns:
            Validierungs-Ergebnis
        """
        template = self.get_template(template_type)
        if not template:
            return {'valid': False, 'errors': [f'Template {template_type} not found']}
        
        template_dir = self.templates_dir / template_type
        errors = []
        warnings = []
        
        # Check: template.yaml exists
        config_file = template_dir / "template.yaml"
        if not config_file.exists():
            errors.append("template.yaml missing")
        
        # Check: At least one template file exists
        template_files = list(template_dir.rglob('*'))
        template_files = [f for f in template_files if f.is_file() and f.name != 'template.yaml']
        
        if not template_files:
            errors.append("No template files found")
        
        # Check: Variables are properly defined
        variables = template.get('variables', [])
        if not variables:
            warnings.append("No template variables defined")
        
        # Check: All variables are used in files
        used_variables = set()
        for file_path in template_files:
            try:
                content = file_path.read_text(encoding='utf-8')
                matches = re.findall(r'\{\{(\w+)\}\}', content)
                used_variables.update(matches)
            except Exception:
                pass
        
        unused_vars = set(variables) - used_variables
        if unused_vars:
            warnings.append(f"Unused variables: {', '.join(unused_vars)}")
        
        undefined_vars = used_variables - set(variables)
        if undefined_vars:
            errors.append(f"Undefined variables: {', '.join(undefined_vars)}")
        
        return {
            'valid': len(errors) == 0,
            'errors': errors,
            'warnings': warnings,
            'files_count': len(template_files),
            'variables': list(used_variables)
        }


def create_default_templates():
    """
    Erstellt Standard-Templates für BA Factory.
    
    Diese Funktion kann aufgerufen werden um die wichtigsten
    Templates zu initialisieren.
    """
    manager = TemplateManager()
    templates_dir = manager.templates_dir
    
    # Plugin Template
    plugin_dir = templates_dir / "plugin_template"
    plugin_dir.mkdir(parents=True, exist_ok=True)
    
    plugin_config = {
        'name': 'plugin_template',
        'description': 'Template for BA1.0 compatible plugins',
        'version': '1.0.0',
        'variables': ['plugin_name', 'author', 'description']
    }
    
    # Plugin Template Files
    plugin_init = plugin_dir / "__init__.py"
    plugin_init.write_text('''"""
{{description}}

Plugin: {{plugin_name}}
Author: {{author}}
"""

from .{{plugin_name}}_plugin import {{plugin_name}}Plugin

__version__ = "1.0.0"
__author__ = "{{author}}"

def get_plugin():
    """Returns the plugin instance."""
    return {{plugin_name}}Plugin()
''')
    
    plugin_main = plugin_dir / "{{plugin_name}}_plugin.py"
    plugin_main.write_text('''"""
{{plugin_name}} Plugin Implementation
"""

from typing import Dict, Any, Optional
import logging

logger = logging.getLogger(__name__)


class {{plugin_name}}Plugin:
    """{{description}}"""
    
    def __init__(self):
        """Initialize {{plugin_name}} plugin."""
        self.name = "{{plugin_name}}"
        self.version = "1.0.0"
        self.author = "{{author}}"
        logger.info(f"Initialized {self.name} v{self.version}")
    
    def activate(self) -> bool:
        """
        Activate the plugin.
        
        Returns:
            True if activation successful
        """
        try:
            # Plugin activation logic here
            logger.info(f"Activated plugin: {self.name}")
            return True
        except Exception as e:
            logger.error(f"Failed to activate {self.name}: {e}")
            return False
    
    def deactivate(self) -> bool:
        """
        Deactivate the plugin.
        
        Returns:
            True if deactivation successful
        """
        try:
            # Plugin cleanup logic here
            logger.info(f"Deactivated plugin: {self.name}")
            return True
        except Exception as e:
            logger.error(f"Failed to deactivate {self.name}: {e}")
            return False
    
    def get_info(self) -> Dict[str, Any]:
        """
        Get plugin information.
        
        Returns:
            Plugin info dictionary
        """
        return {
            'name': self.name,
            'version': self.version,
            'author': self.author,
            'description': '{{description}}'
        }
''')
    
    # Plugin config
    (plugin_dir / "template.yaml").write_text(yaml.dump(plugin_config, default_flow_style=False))
    
    print(f"[TEMPLATE] Created plugin_template in {plugin_dir}")
    
    # Microservice Template
    micro_dir = templates_dir / "microservice_template"
    micro_dir.mkdir(parents=True, exist_ok=True)
    
    micro_config = {
        'name': 'microservice_template',
        'description': 'Template for FastAPI microservices',
        'version': '1.0.0',
        'variables': ['service_name', 'port', 'author']
    }
    
    micro_main = micro_dir / "{{service_name}}_service.py"
    micro_main.write_text('''"""
{{service_name}} Microservice

A FastAPI-based microservice template.
Author: {{author}}
"""

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Dict, Any
import uvicorn
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="{{service_name}} Service",
    description="{{service_name}} microservice",
    version="1.0.0"
)


class StatusResponse(BaseModel):
    """Status response model."""
    status: str
    service: str
    version: str


@app.get("/")
async def root():
    """Root endpoint."""
    return {"message": "{{service_name}} Service", "status": "running"}


@app.get("/health")
async def health_check() -> StatusResponse:
    """Health check endpoint."""
    return StatusResponse(
        status="healthy",
        service="{{service_name}}",
        version="1.0.0"
    )


def start_service(host: str = "0.0.0.0", port: int = {{port}}):
    """
    Start the microservice.
    
    Args:
        host: Host address
        port: Port number
    """
    logger.info(f"Starting {{service_name}} service on {host}:{port}")
    uvicorn.run(app, host=host, port=port)


if __name__ == "__main__":
    start_service()
''')
    
    (micro_dir / "template.yaml").write_text(yaml.dump(micro_config, default_flow_style=False))
    
    print(f"[TEMPLATE] Created microservice_template in {micro_dir}")
    
    # Load templates
    manager._load_templates()
    
    return manager


if __name__ == "__main__":
    # Create default templates when run directly
    create_default_templates()