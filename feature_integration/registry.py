"""
Feature Registry - Verwaltet alle geladenen Features
Scannt features/ Ordner und lädt MANIFEST.json Dateien
"""

import sys
import importlib.util
from pathlib import Path
from typing import List, Dict, Optional, Any
import json

from .manifest import FeatureManifest, FeatureType


class Feature:
    """Repräsentiert ein geladenes Feature"""
    
    def __init__(self, manifest: FeatureManifest, feature_dir: Path):
        """
        Initialize Feature.
        
        Args:
            manifest: Feature manifest
            feature_dir: Directory containing the feature
        """
        self.manifest = manifest
        self.feature_dir = feature_dir
        self._module = None
        self._instance = None
    
    @property
    def name(self) -> str:
        """Feature name"""
        return self.manifest.feature_name
    
    @property
    def version(self) -> str:
        """Feature version"""
        return self.manifest.version
    
    @property
    def type(self) -> FeatureType:
        """Feature type"""
        return self.manifest.type
    
    @property
    def gui_config(self):
        """GUI configuration"""
        return self.manifest.gui_config
    
    def load_module(self):
        """
        Lädt das Python-Modul des Features
        
        Returns:
            Loaded module
        """
        if self._module is not None:
            return self._module
        
        # Construct full path to entry point
        entry_path = self.feature_dir / self.manifest.entry_point
        
        if not entry_path.exists():
            raise FileNotFoundError(f"Entry point not found: {entry_path}")
        
        # Load module dynamically
        spec = importlib.util.spec_from_file_location(
            f"feature_{self.name}",
            entry_path
        )
        
        if spec is None or spec.loader is None:
            raise ImportError(f"Could not load module from {entry_path}")
        
        self._module = importlib.util.module_from_spec(spec)
        sys.modules[f"feature_{self.name}"] = self._module
        spec.loader.exec_module(self._module)
        
        return self._module
    
    def get_instance(self):
        """
        Holt oder erstellt Feature-Instance
        
        Returns:
            Instance of the feature's main class
        """
        if self._instance is not None:
            return self._instance
        
        # Load module if not loaded
        module = self.load_module()
        
        # Get main class
        main_class = getattr(module, self.manifest.main_class, None)
        
        if main_class is None:
            raise AttributeError(
                f"Main class '{self.manifest.main_class}' not found in module"
            )
        
        # Create instance
        self._instance = main_class()
        
        return self._instance
    
    def call_function(self, function_name: str, *args, **kwargs) -> Any:
        """
        Ruft eine Funktion des Features auf
        
        Args:
            function_name: Name of the function to call
            *args: Positional arguments
            **kwargs: Keyword arguments
            
        Returns:
            Function result
        """
        instance = self.get_instance()
        func = getattr(instance, function_name, None)
        
        if func is None:
            raise AttributeError(
                f"Function '{function_name}' not found in {self.manifest.main_class}"
            )
        
        return func(*args, **kwargs)


class FeatureRegistry:
    """Verwaltet alle verfügbaren Features"""
    
    def __init__(self, features_dir: Path):
        """
        Initialize FeatureRegistry.
        
        Args:
            features_dir: Directory containing feature folders
        """
        self.features_dir = Path(features_dir)
        self.features: Dict[str, Feature] = {}
        self.scan_errors: List[tuple[str, str]] = []
    
    def scan_features(self) -> List[Feature]:
        """
        Scannt features/ Ordner nach MANIFEST.json Dateien
        
        Returns:
            List of successfully loaded features
        """
        self.features = {}
        self.scan_errors = []
        
        if not self.features_dir.exists():
            print(f"[WARNING] Features directory not found: {self.features_dir}")
            return []
        
        # Scan all subdirectories
        for feature_dir in self.features_dir.iterdir():
            if not feature_dir.is_dir():
                continue
            
            manifest_path = feature_dir / "MANIFEST.json"
            
            if not manifest_path.exists():
                # Silently skip directories without MANIFEST.json
                continue
            
            try:
                # Load manifest
                manifest = FeatureManifest.from_file(manifest_path)
                
                # Validate manifest
                is_valid, errors = manifest.validate()
                
                if not is_valid:
                    error_msg = f"Invalid manifest: {', '.join(errors)}"
                    self.scan_errors.append((feature_dir.name, error_msg))
                    print(f"[ERROR] {feature_dir.name}: {error_msg}")
                    continue
                
                # Create feature
                feature = Feature(manifest, feature_dir)
                
                # Register feature
                self.features[manifest.feature_name] = feature
                print(f"[OK] Loaded feature: {manifest.feature_name}")
                
            except Exception as e:
                error_msg = f"Error loading manifest: {str(e)}"
                self.scan_errors.append((feature_dir.name, error_msg))
                print(f"[ERROR] {feature_dir.name}: {error_msg}")
        
        return list(self.features.values())
    
    def get_feature(self, feature_name: str) -> Optional[Feature]:
        """
        Holt ein Feature by name
        
        Args:
            feature_name: Name of the feature
            
        Returns:
            Feature or None if not found
        """
        return self.features.get(feature_name)
    
    def get_gui_features(self) -> List[Feature]:
        """
        Holt alle Features mit GUI-Konfiguration
        
        Returns:
            List of features with GUI enabled
        """
        return [
            f for f in self.features.values()
            if f.gui_config is not None and f.gui_config.enabled
        ]
    
    def reload_feature(self, feature_name: str) -> bool:
        """
        Lädt ein Feature neu
        
        Args:
            feature_name: Name of the feature to reload
            
        Returns:
            True if successful
        """
        feature = self.get_feature(feature_name)
        
        if feature is None:
            return False
        
        try:
            # Reset module and instance
            feature._module = None
            feature._instance = None
            
            # Reload
            feature.load_module()
            
            return True
            
        except Exception as e:
            print(f"[ERROR] Failed to reload {feature_name}: {e}")
            return False
    
    def get_stats(self) -> Dict[str, Any]:
        """
        Statistiken über geladene Features
        
        Returns:
            Dictionary with statistics
        """
        total = len(self.features)
        gui_enabled = len(self.get_gui_features())
        errors = len(self.scan_errors)
        
        types = {}
        for feature in self.features.values():
            type_name = feature.type.value
            types[type_name] = types.get(type_name, 0) + 1
        
        return {
            'total_features': total,
            'gui_enabled': gui_enabled,
            'scan_errors': errors,
            'by_type': types,
            'error_details': self.scan_errors
        }
