"""
BA Core - Lifecycle Management

Provides structured initialization and shutdown for BA components:
- InitPhase: Defines initialization order
- LifecycleManager: Orchestrates component lifecycle

Usage:
    from ba_components.core.lifecycle import LifecycleManager, InitPhase
    
    manager = LifecycleManager()
    manager.register(InitPhase.CORE, 'ollama', lambda c: OllamaClient())
    manager.register(InitPhase.TOOLS, 'tools', lambda c: ToolLoader())
    
    components = manager.initialize_all()
"""

from enum import Enum, auto
from typing import List, Callable, Dict, Any, Optional, Tuple
import logging
import time

logger = logging.getLogger(__name__)


class InitPhase(Enum):
    """
    Initialization phases in order.
    
    Components are initialized in phase order (0-5).
    Within a phase, components are initialized in registration order.
    
    Phases:
        VALIDATE: Environment validation (Phase 0)
        CORE: Core services like Ollama, Config (Phase 1)
        STORAGE: Storage backends like Memory, SQLite (Phase 2)
        TOOLS: Tool system, Features (Phase 3)
        MODULES: BA modules like Kontakt, Meister (Phase 4)
        INTEGRATION: Integration layer like MeisterBridge (Phase 5)
    """
    VALIDATE = 0      # Phase 0: Environment validation
    CORE = 1          # Phase 1: Core services (Ollama, Config)
    STORAGE = 2       # Phase 2: Storage (Memory, SQLite)
    TOOLS = 3         # Phase 3: Tools (ToolService, Features)
    MODULES = 4       # Phase 4: Modules (Kontakt, Meister, etc.)
    INTEGRATION = 5   # Phase 5: Integration (MeisterBridge, GUI)


class InitializationError(Exception):
    """Raised when component initialization fails."""
    
    def __init__(self, phase: InitPhase, component: str, cause: Exception):
        self.phase = phase
        self.component = component
        self.cause = cause
        super().__init__(
            f"Initialization failed in phase {phase.name}: "
            f"Component '{component}' failed with: {cause}"
        )


class ShutdownError(Exception):
    """Raised when component shutdown fails."""
    pass


class LifecycleManager:
    """
    Manages component lifecycle (initialization and shutdown).
    
    Features:
    - Ordered initialization by phase
    - Dependency injection via components dict
    - Graceful shutdown in reverse order
    - Error handling with partial initialization support
    
    Example:
        >>> manager = LifecycleManager()
        >>> 
        >>> # Register components
        >>> manager.register(InitPhase.CORE, 'config', lambda c: Config())
        >>> manager.register(InitPhase.CORE, 'ollama', lambda c: OllamaClient())
        >>> manager.register(InitPhase.STORAGE, 'memory', 
        ...     lambda c: MemoryManager(c['config']))
        >>> 
        >>> # Initialize all
        >>> components = manager.initialize_all()
        >>> 
        >>> # Use components
        >>> memory = components['memory']
        >>> 
        >>> # Shutdown
        >>> manager.shutdown()
    """
    
    def __init__(self):
        """Initialize lifecycle manager."""
        # Dict of phase -> list of (name, initializer) tuples
        self._phase_handlers: Dict[InitPhase, List[Tuple[str, Callable]]] = {
            phase: [] for phase in InitPhase
        }
        self._initialized_phases: List[InitPhase] = []
        self._components: Dict[str, Any] = {}
        self._init_times: Dict[str, float] = {}
    
    def register(
        self, 
        phase: InitPhase, 
        name: str, 
        initializer: Callable[[Dict[str, Any]], Any]
    ) -> None:
        """
        Register component for initialization.
        
        Args:
            phase: Initialization phase
            name: Unique component name
            initializer: Factory function that receives components dict
                        and returns the initialized component
        
        Example:
            >>> manager.register(
            ...     InitPhase.STORAGE, 
            ...     'memory',
            ...     lambda components: MemoryManager(components['config'])
            ... )
        """
        self._phase_handlers[phase].append((name, initializer))
        logger.debug(f"Registered component '{name}' for phase {phase.name}")
    
    def initialize_all(self) -> Dict[str, Any]:
        """
        Initialize all registered components in phase order.
        
        Returns:
            Dict of component name -> initialized component
            
        Raises:
            InitializationError: If any component fails to initialize
        """
        logger.info("=" * 60)
        logger.info("STARTING INITIALIZATION")
        logger.info("=" * 60)
        
        total_start = time.time()
        
        for phase in InitPhase:
            self._initialize_phase(phase)
        
        total_time = time.time() - total_start
        
        logger.info("=" * 60)
        logger.info(f"INITIALIZATION COMPLETE ({total_time:.2f}s)")
        logger.info(f"  Components: {len(self._components)}")
        logger.info("=" * 60)
        
        return self._components
    
    def _initialize_phase(self, phase: InitPhase) -> None:
        """Initialize all components in a single phase."""
        handlers = self._phase_handlers[phase]
        
        if not handlers:
            logger.debug(f"Phase {phase.name}: No components registered")
            return
        
        logger.info(f"\n=== PHASE {phase.value}: {phase.name} ===")
        
        for name, initializer in handlers:
            start = time.time()
            
            try:
                logger.info(f"  Initializing '{name}'...")
                component = initializer(self._components)
                self._components[name] = component
                
                elapsed = time.time() - start
                self._init_times[name] = elapsed
                
                logger.info(f"  ✅ '{name}' initialized ({elapsed:.2f}s)")
                
            except Exception as e:
                elapsed = time.time() - start
                logger.error(f"  ❌ '{name}' failed ({elapsed:.2f}s): {e}")
                raise InitializationError(phase, name, e) from e
        
        self._initialized_phases.append(phase)
    
    def initialize_phase(self, phase: InitPhase) -> Dict[str, Any]:
        """
        Initialize a single phase (for testing or partial init).
        
        Args:
            phase: Phase to initialize
            
        Returns:
            Dict of newly initialized components
        """
        before = set(self._components.keys())
        self._initialize_phase(phase)
        after = set(self._components.keys())
        
        new_components = after - before
        return {name: self._components[name] for name in new_components}
    
    def shutdown(self) -> None:
        """
        Graceful shutdown in reverse initialization order.
        
        Calls close() method on each component if it exists.
        Continues shutdown even if individual components fail.
        """
        logger.info("=" * 60)
        logger.info("STARTING SHUTDOWN")
        logger.info("=" * 60)
        
        errors = []
        
        # Shutdown in reverse phase order
        for phase in reversed(self._initialized_phases):
            logger.info(f"\nShutting down phase {phase.name}...")
            
            # Get components from this phase in reverse order
            for name, _ in reversed(self._phase_handlers[phase]):
                component = self._components.get(name)
                
                if component is None:
                    continue
                
                # Try to call close() if it exists
                if hasattr(component, 'close'):
                    try:
                        component.close()
                        logger.info(f"  ✅ '{name}' closed")
                    except Exception as e:
                        logger.warning(f"  ⚠️ '{name}' close failed: {e}")
                        errors.append((name, e))
                else:
                    logger.debug(f"  '{name}' has no close() method")
        
        # Clear state
        self._components.clear()
        self._initialized_phases.clear()
        
        logger.info("=" * 60)
        if errors:
            logger.warning(f"SHUTDOWN COMPLETE WITH {len(errors)} ERRORS")
        else:
            logger.info("SHUTDOWN COMPLETE")
        logger.info("=" * 60)
    
    def get_component(self, name: str) -> Optional[Any]:
        """Get initialized component by name."""
        return self._components.get(name)
    
    def get_init_times(self) -> Dict[str, float]:
        """Get initialization times for all components."""
        return dict(self._init_times)
    
    def is_initialized(self, name: str) -> bool:
        """Check if component is initialized."""
        return name in self._components
    
    def get_status(self) -> Dict[str, Any]:
        """Get lifecycle status information."""
        return {
            'initialized_phases': [p.name for p in self._initialized_phases],
            'components': list(self._components.keys()),
            'init_times': self._init_times.copy()
        }


# ============================================================
# MODULE EXPORTS
# ============================================================

__all__ = [
    'InitPhase',
    'LifecycleManager',
    'InitializationError',
    'ShutdownError',
]
