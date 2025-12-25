"""
BA Core - Versioning & Compatibility

Provides semantic versioning and compatibility checking:
- Version: Semantic version parsing and comparison
- CompatibilityChecker: Check if versions are compatible
- MigrationManager: Handle data migrations between versions

Design Principles:
- Semantic Versioning (Major.Minor.Patch)
- Breaking changes = Major version bump
- New features = Minor version bump
- Bug fixes = Patch version bump

Usage:
    from ba_components.core.version import Version, is_compatible
    
    # Parse version
    v1 = Version("1.2.3")
    v2 = Version("1.3.0")
    
    # Compare
    if v2 > v1:
        print("v2 is newer")
    
    # Check compatibility
    if v1.is_compatible_with(v2):
        print("Can upgrade without breaking changes")
    
    # Get current BA version
    from ba_components.core.version import BA_VERSION
    print(f"BA Version: {BA_VERSION}")
"""

from typing import Optional, List, Dict, Any, Callable
from dataclasses import dataclass, field
from enum import Enum
import re
import logging

logger = logging.getLogger(__name__)


# ═════════════════════════════════════════════════════════════
# BA VERSION
# ═════════════════════════════════════════════════════════════

BA_VERSION = "1.0.0"
BA_VERSION_DATE = "2025-12-22"


# ═════════════════════════════════════════════════════════════
# VERSION CLASS
# ═════════════════════════════════════════════════════════════

class Version:
    """
    Semantic Version representation.
    
    Format: Major.Minor.Patch[-PreRelease][+Build]
    
    Examples:
        - "1.0.0"
        - "2.1.3"
        - "1.0.0-alpha"
        - "1.0.0-beta.1"
        - "1.0.0+build.123"
    
    Comparison:
        - Major: Breaking changes (incompatible API)
        - Minor: New features (backward compatible)
        - Patch: Bug fixes (backward compatible)
    """
    
    # Regex for semantic versioning
    SEMVER_PATTERN = re.compile(
        r'^(?P<major>\d+)\.(?P<minor>\d+)\.(?P<patch>\d+)'
        r'(?:-(?P<prerelease>[0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*))?'
        r'(?:\+(?P<build>[0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*))?$'
    )
    
    def __init__(self, version_string: str):
        """
        Parse version string.
        
        Args:
            version_string: Version in format "Major.Minor.Patch"
            
        Raises:
            ValueError: If version string is invalid
        """
        match = self.SEMVER_PATTERN.match(version_string.strip())
        if not match:
            raise ValueError(f"Invalid version format: {version_string}")
        
        self.major: int = int(match.group('major'))
        self.minor: int = int(match.group('minor'))
        self.patch: int = int(match.group('patch'))
        self.prerelease: Optional[str] = match.group('prerelease')
        self.build: Optional[str] = match.group('build')
        self._original: str = version_string
    
    @classmethod
    def from_tuple(cls, version_tuple: tuple) -> 'Version':
        """Create Version from tuple (major, minor, patch)."""
        if len(version_tuple) < 3:
            raise ValueError("Version tuple must have at least 3 elements")
        return cls(f"{version_tuple[0]}.{version_tuple[1]}.{version_tuple[2]}")
    
    def to_tuple(self) -> tuple:
        """Return version as tuple (major, minor, patch)."""
        return (self.major, self.minor, self.patch)
    
    def __str__(self) -> str:
        """Return version string."""
        result = f"{self.major}.{self.minor}.{self.patch}"
        if self.prerelease:
            result += f"-{self.prerelease}"
        if self.build:
            result += f"+{self.build}"
        return result
    
    def __repr__(self) -> str:
        return f"Version('{self}')"
    
    def __eq__(self, other: object) -> bool:
        if not isinstance(other, Version):
            return NotImplemented
        return self.to_tuple() == other.to_tuple()
    
    def __lt__(self, other: 'Version') -> bool:
        if not isinstance(other, Version):
            return NotImplemented
        return self.to_tuple() < other.to_tuple()
    
    def __le__(self, other: 'Version') -> bool:
        return self == other or self < other
    
    def __gt__(self, other: 'Version') -> bool:
        if not isinstance(other, Version):
            return NotImplemented
        return self.to_tuple() > other.to_tuple()
    
    def __ge__(self, other: 'Version') -> bool:
        return self == other or self > other
    
    def __hash__(self) -> int:
        return hash(self.to_tuple())
    
    def is_compatible_with(self, other: 'Version') -> bool:
        """
        Check if this version is compatible with another.
        
        Compatibility rules:
        - Same major version = compatible (minor/patch can differ)
        - Different major version = incompatible
        - Version 0.x.x = always potentially incompatible (development)
        
        Args:
            other: Version to check compatibility with
            
        Returns:
            True if versions are compatible
        """
        # Development versions (0.x.x) are always potentially incompatible
        if self.major == 0 or other.major == 0:
            return self.major == other.major and self.minor == other.minor
        
        # Same major version = compatible
        return self.major == other.major
    
    def is_upgrade_from(self, other: 'Version') -> bool:
        """Check if this version is an upgrade from another."""
        return self > other
    
    def is_breaking_change_from(self, other: 'Version') -> bool:
        """Check if upgrading from other to this is a breaking change."""
        return self.major > other.major
    
    def bump_major(self) -> 'Version':
        """Return new version with major bumped."""
        return Version(f"{self.major + 1}.0.0")
    
    def bump_minor(self) -> 'Version':
        """Return new version with minor bumped."""
        return Version(f"{self.major}.{self.minor + 1}.0")
    
    def bump_patch(self) -> 'Version':
        """Return new version with patch bumped."""
        return Version(f"{self.major}.{self.minor}.{self.patch + 1}")


# ═════════════════════════════════════════════════════════════
# COMPATIBILITY CHECKER
# ═════════════════════════════════════════════════════════════

class CompatibilityLevel(Enum):
    """Level of compatibility between versions."""
    IDENTICAL = "identical"           # Same version
    PATCH_COMPATIBLE = "patch"        # Only patch differs
    MINOR_COMPATIBLE = "minor"        # Minor differs, backward compatible
    MAJOR_INCOMPATIBLE = "major"      # Major differs, breaking changes
    UNKNOWN = "unknown"               # Cannot determine


@dataclass
class CompatibilityResult:
    """Result of compatibility check."""
    compatible: bool
    level: CompatibilityLevel
    source_version: Version
    target_version: Version
    migration_required: bool = False
    migration_path: List[str] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)


class CompatibilityChecker:
    """
    Check compatibility between versions.
    
    Usage:
        checker = CompatibilityChecker()
        result = checker.check("1.0.0", "1.2.0")
        if result.compatible:
            print("Safe to upgrade")
    """
    
    def check(
        self, 
        source: str | Version, 
        target: str | Version
    ) -> CompatibilityResult:
        """
        Check compatibility between two versions.
        
        Args:
            source: Current version
            target: Target version
            
        Returns:
            CompatibilityResult with details
        """
        # Parse versions
        src = source if isinstance(source, Version) else Version(source)
        tgt = target if isinstance(target, Version) else Version(target)
        
        # Identical
        if src == tgt:
            return CompatibilityResult(
                compatible=True,
                level=CompatibilityLevel.IDENTICAL,
                source_version=src,
                target_version=tgt
            )
        
        # Same major and minor (patch only)
        if src.major == tgt.major and src.minor == tgt.minor:
            return CompatibilityResult(
                compatible=True,
                level=CompatibilityLevel.PATCH_COMPATIBLE,
                source_version=src,
                target_version=tgt
            )
        
        # Same major (minor differs)
        if src.major == tgt.major:
            warnings = []
            if tgt < src:
                warnings.append("Downgrade detected - some features may be unavailable")
            return CompatibilityResult(
                compatible=True,
                level=CompatibilityLevel.MINOR_COMPATIBLE,
                source_version=src,
                target_version=tgt,
                warnings=warnings
            )
        
        # Different major (breaking changes)
        return CompatibilityResult(
            compatible=False,
            level=CompatibilityLevel.MAJOR_INCOMPATIBLE,
            source_version=src,
            target_version=tgt,
            migration_required=True,
            warnings=[
                f"Major version change: {src.major} -> {tgt.major}",
                "Breaking changes expected - migration required"
            ]
        )


# ═════════════════════════════════════════════════════════════
# MIGRATION MANAGER
# ═════════════════════════════════════════════════════════════

@dataclass
class Migration:
    """Represents a single migration step."""
    from_version: str
    to_version: str
    description: str
    migrate_fn: Callable[[Dict[str, Any]], Dict[str, Any]]
    rollback_fn: Optional[Callable[[Dict[str, Any]], Dict[str, Any]]] = None


class MigrationManager:
    """
    Manage data migrations between versions.
    
    Usage:
        manager = MigrationManager()
        
        # Register migrations
        manager.register(Migration(
            from_version="1.0.0",
            to_version="1.1.0",
            description="Add new field",
            migrate_fn=lambda data: {**data, 'new_field': 'default'}
        ))
        
        # Run migrations
        new_data = manager.migrate(old_data, "1.0.0", "1.1.0")
    """
    
    def __init__(self):
        self._migrations: Dict[str, Migration] = {}
    
    def register(self, migration: Migration) -> None:
        """Register a migration."""
        key = f"{migration.from_version}->{migration.to_version}"
        self._migrations[key] = migration
        logger.debug(f"Registered migration: {key}")
    
    def get_migration_path(
        self, 
        from_version: str, 
        to_version: str
    ) -> List[Migration]:
        """
        Get list of migrations needed to go from one version to another.
        
        Args:
            from_version: Starting version
            to_version: Target version
            
        Returns:
            List of migrations in order
        """
        # Simple direct path lookup for now
        key = f"{from_version}->{to_version}"
        if key in self._migrations:
            return [self._migrations[key]]
        
        # TODO: Implement path finding for multi-step migrations
        return []
    
    def migrate(
        self, 
        data: Dict[str, Any], 
        from_version: str, 
        to_version: str
    ) -> Dict[str, Any]:
        """
        Migrate data from one version to another.
        
        Args:
            data: Data to migrate
            from_version: Current version of data
            to_version: Target version
            
        Returns:
            Migrated data
            
        Raises:
            ValueError: If no migration path exists
        """
        migrations = self.get_migration_path(from_version, to_version)
        
        if not migrations and from_version != to_version:
            raise ValueError(
                f"No migration path from {from_version} to {to_version}"
            )
        
        result = data.copy()
        for migration in migrations:
            logger.info(f"Running migration: {migration.description}")
            result = migration.migrate_fn(result)
        
        return result
    
    def can_migrate(self, from_version: str, to_version: str) -> bool:
        """Check if migration is possible."""
        if from_version == to_version:
            return True
        return len(self.get_migration_path(from_version, to_version)) > 0


# ═════════════════════════════════════════════════════════════
# HELPER FUNCTIONS
# ═════════════════════════════════════════════════════════════

def is_compatible(version1: str, version2: str) -> bool:
    """
    Quick check if two versions are compatible.
    
    Args:
        version1: First version string
        version2: Second version string
        
    Returns:
        True if versions are compatible
    """
    v1 = Version(version1)
    v2 = Version(version2)
    return v1.is_compatible_with(v2)


def get_ba_version() -> Version:
    """Get current BA version as Version object."""
    return Version(BA_VERSION)


def check_minimum_version(required: str) -> bool:
    """
    Check if current BA version meets minimum requirement.
    
    Args:
        required: Minimum required version
        
    Returns:
        True if current version >= required
    """
    current = get_ba_version()
    required_v = Version(required)
    return current >= required_v


# ═════════════════════════════════════════════════════════════
# MODULE EXPORTS
# ═════════════════════════════════════════════════════════════

__all__ = [
    # Constants
    'BA_VERSION',
    'BA_VERSION_DATE',
    
    # Classes
    'Version',
    'CompatibilityLevel',
    'CompatibilityResult',
    'CompatibilityChecker',
    'Migration',
    'MigrationManager',
    
    # Functions
    'is_compatible',
    'get_ba_version',
    'check_minimum_version',
]
