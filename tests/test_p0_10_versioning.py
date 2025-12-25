# Test P0.10: Versioning & Compatibility

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

print("=" * 70)
print("TEST P0.10: VERSIONING & COMPATIBILITY")
print("=" * 70)

# TEST 1: Imports
print("")
print("[TEST 1] Imports")
print("-" * 40)

try:
    from ba_components.core.version import (
        Version, BA_VERSION, BA_VERSION_DATE,
        CompatibilityLevel, CompatibilityResult, CompatibilityChecker,
        Migration, MigrationManager,
        is_compatible, get_ba_version, check_minimum_version
    )
    print("  [OK] Imports erfolgreich")
except Exception as e:
    print("  [FAIL] Import: " + str(e))
    sys.exit(1)

# TEST 2: Version Parsing
print("")
print("[TEST 2] Version Parsing")
print("-" * 40)

v1 = Version("1.0.0")
assert v1.major == 1
assert v1.minor == 0
assert v1.patch == 0
print("  [OK] 1.0.0 parsed: major=1, minor=0, patch=0")

v2 = Version("2.3.4")
assert v2.major == 2
assert v2.minor == 3
assert v2.patch == 4
print("  [OK] 2.3.4 parsed: major=2, minor=3, patch=4")

v3 = Version("1.0.0-alpha")
assert v3.prerelease == "alpha"
print("  [OK] 1.0.0-alpha: prerelease=alpha")

v4 = Version("1.0.0+build.123")
assert v4.build == "build.123"
print("  [OK] 1.0.0+build.123: build=build.123")

# Invalid version
try:
    Version("invalid")
    print("  [FAIL] Should have raised ValueError")
except ValueError:
    print("  [OK] ValueError for invalid version")

# TEST 3: Version Comparison
print("")
print("[TEST 3] Version Comparison")
print("-" * 40)

v_1_0_0 = Version("1.0.0")
v_1_0_1 = Version("1.0.1")
v_1_1_0 = Version("1.1.0")
v_2_0_0 = Version("2.0.0")

assert v_1_0_0 < v_1_0_1
print("  [OK] 1.0.0 < 1.0.1")

assert v_1_0_1 < v_1_1_0
print("  [OK] 1.0.1 < 1.1.0")

assert v_1_1_0 < v_2_0_0
print("  [OK] 1.1.0 < 2.0.0")

assert v_1_0_0 == Version("1.0.0")
print("  [OK] 1.0.0 == 1.0.0")

assert v_2_0_0 > v_1_0_0
print("  [OK] 2.0.0 > 1.0.0")

# TEST 4: Version Compatibility
print("")
print("[TEST 4] Version Compatibility")
print("-" * 40)

assert v_1_0_0.is_compatible_with(v_1_0_1)
print("  [OK] 1.0.0 compatible with 1.0.1 (same major)")

assert v_1_0_0.is_compatible_with(v_1_1_0)
print("  [OK] 1.0.0 compatible with 1.1.0 (same major)")

assert not v_1_0_0.is_compatible_with(v_2_0_0)
print("  [OK] 1.0.0 NOT compatible with 2.0.0 (different major)")

# Development versions (0.x.x)
v_0_1_0 = Version("0.1.0")
v_0_1_1 = Version("0.1.1")
v_0_2_0 = Version("0.2.0")

assert v_0_1_0.is_compatible_with(v_0_1_1)
print("  [OK] 0.1.0 compatible with 0.1.1 (dev, same minor)")

assert not v_0_1_0.is_compatible_with(v_0_2_0)
print("  [OK] 0.1.0 NOT compatible with 0.2.0 (dev, different minor)")

# TEST 5: Version Bumping
print("")
print("[TEST 5] Version Bumping")
print("-" * 40)

v = Version("1.2.3")

v_bumped_patch = v.bump_patch()
assert str(v_bumped_patch) == "1.2.4"
print("  [OK] 1.2.3 bump_patch -> 1.2.4")

v_bumped_minor = v.bump_minor()
assert str(v_bumped_minor) == "1.3.0"
print("  [OK] 1.2.3 bump_minor -> 1.3.0")

v_bumped_major = v.bump_major()
assert str(v_bumped_major) == "2.0.0"
print("  [OK] 1.2.3 bump_major -> 2.0.0")

# TEST 6: Compatibility Checker
print("")
print("[TEST 6] Compatibility Checker")
print("-" * 40)

checker = CompatibilityChecker()

result = checker.check("1.0.0", "1.0.0")
assert result.compatible == True
assert result.level == CompatibilityLevel.IDENTICAL
print("  [OK] 1.0.0 -> 1.0.0: IDENTICAL")

result = checker.check("1.0.0", "1.0.5")
assert result.compatible == True
assert result.level == CompatibilityLevel.PATCH_COMPATIBLE
print("  [OK] 1.0.0 -> 1.0.5: PATCH_COMPATIBLE")

result = checker.check("1.0.0", "1.2.0")
assert result.compatible == True
assert result.level == CompatibilityLevel.MINOR_COMPATIBLE
print("  [OK] 1.0.0 -> 1.2.0: MINOR_COMPATIBLE")

result = checker.check("1.0.0", "2.0.0")
assert result.compatible == False
assert result.level == CompatibilityLevel.MAJOR_INCOMPATIBLE
assert result.migration_required == True
print("  [OK] 1.0.0 -> 2.0.0: MAJOR_INCOMPATIBLE, migration_required")

# TEST 7: Migration Manager
print("")
print("[TEST 7] Migration Manager")
print("-" * 40)

manager = MigrationManager()

# Register a migration
def migrate_1_to_2(data):
    return {**data, 'new_field': 'added_in_v2'}

manager.register(Migration(
    from_version="1.0.0",
    to_version="2.0.0",
    description="Add new_field for v2",
    migrate_fn=migrate_1_to_2
))

assert manager.can_migrate("1.0.0", "2.0.0") == True
print("  [OK] can_migrate 1.0.0 -> 2.0.0: True")

assert manager.can_migrate("1.0.0", "3.0.0") == False
print("  [OK] can_migrate 1.0.0 -> 3.0.0: False (no path)")

# Run migration
old_data = {'name': 'test', 'value': 42}
new_data = manager.migrate(old_data, "1.0.0", "2.0.0")
assert new_data['new_field'] == 'added_in_v2'
assert new_data['name'] == 'test'
print("  [OK] Migration executed: new_field added")

# TEST 8: Helper Functions
print("")
print("[TEST 8] Helper Functions")
print("-" * 40)

assert is_compatible("1.0.0", "1.5.0") == True
print("  [OK] is_compatible(1.0.0, 1.5.0) = True")

assert is_compatible("1.0.0", "2.0.0") == False
print("  [OK] is_compatible(1.0.0, 2.0.0) = False")

ba_v = get_ba_version()
assert ba_v.major >= 1
print(f"  [OK] get_ba_version() = {ba_v}")

assert check_minimum_version("1.0.0") == True
print("  [OK] check_minimum_version(1.0.0) = True")

# TEST 9: BA Version Constants
print("")
print("[TEST 9] BA Version Constants")
print("-" * 40)

assert BA_VERSION is not None
assert len(BA_VERSION) > 0
print(f"  [OK] BA_VERSION = {BA_VERSION}")

assert BA_VERSION_DATE is not None
print(f"  [OK] BA_VERSION_DATE = {BA_VERSION_DATE}")

# SUMMARY
print("")
print("=" * 70)
print("*** ALLE 9 TESTS BESTANDEN ***")
print("=" * 70)
print("")
print("P0.10 Versioning - COMPLETE:")
print("  [OK] Imports")
print("  [OK] Version Parsing")
print("  [OK] Version Comparison")
print("  [OK] Version Compatibility")
print("  [OK] Version Bumping")
print("  [OK] Compatibility Checker")
print("  [OK] Migration Manager")
print("  [OK] Helper Functions")
print("  [OK] BA Version Constants")
print("")

sys.exit(0)
