"""
BA Gegenspieler Package

Der Gegenspieler ist der Kommunikationswächter des Systems.
Er "hält den Meister in Schach" und prüft alle Kommunikation.

Components:
- GegenspielerModul: Hauptklasse mit 4 Check-Points
- Validators: InputValidator, IntentValidator, PermissionValidator, HallucinationValidator
- ConflictResolver: Löst Konflikte zwischen Meister und Gegenspieler

Usage:
    from ba_components.gegenspieler import GegenspielerModul
    
    gegenspieler = GegenspielerModul(config, logger)
    result = gegenspieler.check_user_input("User message")
"""

from .validators import (
    ValidationAction,
    RiskLevel,
    ValidationResult,
    InputValidator,
    IntentValidator,
    PermissionValidator,
    HallucinationValidator,
)

from .conflict_resolver import (
    ConflictType,
    ResolutionStrategy,
    ConflictResolution,
    ConflictResolver,
)

from .gegenspieler import (
    CheckPoint,
    GegenspielerModul,
)


__version__ = '1.0.0'

__all__ = [
    # Validators
    'ValidationAction',
    'RiskLevel',
    'ValidationResult',
    'InputValidator',
    'IntentValidator',
    'PermissionValidator',
    'HallucinationValidator',
    
    # Conflict Resolver
    'ConflictType',
    'ResolutionStrategy',
    'ConflictResolution',
    'ConflictResolver',
    
    # Main Module
    'CheckPoint',
    'GegenspielerModul',
]
