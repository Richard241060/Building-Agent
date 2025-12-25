"""BA Core - Dependency Injection"""
from typing import Any, Callable, Dict, Optional
from dataclasses import dataclass
import threading
import logging
from .lifecycle import LifecycleManager, InitPhase
from .config import Config, ConfigManager
from .state import StateManager
from .resources import ResourceTracker
from .caching import CacheManager
from .logging import setup_logging, get_logger

logger = logging.getLogger(__name__)

@dataclass
class ServiceDescriptor:
    name: str
    factory: Callable
    singleton: bool = True
    dependencies: list = None
    init_phase: InitPhase = InitPhase.TOOLS
    
    def __post_init__(self):
        if self.dependencies is None:
            self.dependencies = []

class ServiceContainer:
    def __init__(self):
        self._descriptors: Dict[str, ServiceDescriptor] = {}
        self._instances: Dict[str, Any] = {}
        self._lock = threading.RLock()
        self._resolving: set = set()
    
    def register(self, name: str, factory: Callable, singleton: bool = True,
                 dependencies: Optional[list] = None, init_phase: InitPhase = InitPhase.TOOLS):
        with self._lock:
            descriptor = ServiceDescriptor(name=name, factory=factory, singleton=singleton,
                                         dependencies=dependencies or [], init_phase=init_phase)
            self._descriptors[name] = descriptor
            logger.debug(f"Registered service: {name} (singleton={singleton})")
    
    def register_instance(self, name: str, instance: Any):
        with self._lock:
            self._instances[name] = instance
            logger.debug(f"Registered instance: {name}")
    
    def get(self, name: str) -> Any:
        with self._lock:
            if name in self._instances:
                return self._instances[name]
            if name not in self._descriptors:
                raise KeyError(f"Service not registered: {name}")
            if name in self._resolving:
                raise RuntimeError(f"Circular dependency detected: {name}")
            
            self._resolving.add(name)
            try:
                descriptor = self._descriptors[name]
                resolved_deps = {}
                for dep_name in descriptor.dependencies:
                    resolved_deps[dep_name] = self.get(dep_name)
                
                instance = descriptor.factory(**resolved_deps) if resolved_deps else descriptor.factory()
                if descriptor.singleton:
                    self._instances[name] = instance
                logger.debug(f"Resolved service: {name}")
                return instance
            finally:
                self._resolving.discard(name)
    
    def has(self, name: str) -> bool:
        with self._lock:
            return name in self._descriptors or name in self._instances
    
    def clear(self):
        with self._lock:
            self._instances.clear()
            self._descriptors.clear()
    
    def get_all_names(self) -> list:
        with self._lock:
            return list(set(self._descriptors.keys()) | set(self._instances.keys()))

class BAApplication:
    def __init__(self, container: ServiceContainer, lifecycle: LifecycleManager):
        self.container = container
        self.lifecycle = lifecycle
        self._logger = get_logger(__name__)
    
    def get_service(self, name: str) -> Any:
        return self.container.get(name)
    
    def shutdown(self):
        self._logger.info("Shutting down BA application...")
        self.lifecycle.shutdown()
        self._logger.info("BA application shutdown complete")

class AppFactory:
    def __init__(self):
        self._logger = get_logger(__name__)
    
    def create(self, config_path: Optional[str] = None) -> BAApplication:
        self._logger.info("Creating BA application...")
        container = ServiceContainer()
        lifecycle = LifecycleManager()
        
        self._register_core_services(container, lifecycle, config_path)
        self._register_infrastructure_services(container, lifecycle)
        lifecycle.initialize_all()
        
        app = BAApplication(container, lifecycle)
        self._logger.info("BA application created successfully")
        return app
    
    def _register_core_services(self, container: ServiceContainer, lifecycle: LifecycleManager,
                                config_path: Optional[str]):
        def create_config():
            manager = ConfigManager()
            config = manager.load(config_path)
            return config
        
        container.register('config', create_config, singleton=True, init_phase=InitPhase.CORE)
        lifecycle.register(InitPhase.CORE, 'config', create_config)
        
        def create_logging(config):
            log_config = config.get_dict('logging', {})
            setup_logging(level=log_config.get('level', 'INFO'),
                        format=log_config.get('format', 'simple'),
                        log_file=log_config.get('file'))
            return get_logger('ba')
        
        container.register('logger', create_logging, singleton=True,
                         dependencies=['config'], init_phase=InitPhase.CORE)
        lifecycle.register(InitPhase.CORE, 'logger',
                         lambda components: create_logging(components['config']))
    
    def _register_infrastructure_services(self, container: ServiceContainer, lifecycle: LifecycleManager):
        def create_state_manager():
            return StateManager()
        
        container.register('state_manager', create_state_manager, singleton=True,
                         init_phase=InitPhase.STORAGE)
        lifecycle.register(InitPhase.STORAGE, 'state_manager', lambda c: create_state_manager())
        
        def create_cache_manager(config):
            manager = CacheManager()
            cache_config = config.get_dict('cache', {})
            if cache_config.get('enabled', True):
                manager.create('default', max_size=cache_config.get('max_size', 1000),
                             default_ttl=cache_config.get('ttl', 3600))
            return manager
        
        container.register('cache_manager', create_cache_manager, singleton=True,
                         dependencies=['config'], init_phase=InitPhase.STORAGE)
        lifecycle.register(InitPhase.STORAGE, 'cache_manager',
                         lambda c: create_cache_manager(c['config']))
        
        def create_resource_tracker():
            return ResourceTracker()
        
        container.register('resource_tracker', create_resource_tracker, singleton=True,
                         init_phase=InitPhase.STORAGE)
        lifecycle.register(InitPhase.STORAGE, 'resource_tracker', lambda c: create_resource_tracker())

_global_container: Optional[ServiceContainer] = None

def get_container() -> ServiceContainer:
    global _global_container
    if _global_container is None:
        _global_container = ServiceContainer()
    return _global_container

def set_container(container: ServiceContainer):
    global _global_container
    _global_container = container

__all__ = ['ServiceDescriptor', 'ServiceContainer', 'BAApplication', 'AppFactory',
           'get_container', 'set_container']
