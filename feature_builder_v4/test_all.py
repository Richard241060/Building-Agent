"""Run all Feature Builder V4 tests."""

import pytest
import sys

if __name__ == "__main__":
    print("=" * 70)
    print("FEATURE BUILDER V4 - COMPLETE TEST SUITE")
    print("=" * 70)
    print()
    
    # Run Phase 1 tests
    print("Running Phase 1 tests (Core)...")
    result1 = pytest.main([
        "test_core.py",
        "-v",
        "--tb=short"
    ])
    
    print()
    
    # Run Phase 2 tests
    print("Running Phase 2 tests (Integration)...")
    result2 = pytest.main([
        "test_integration.py",
        "-v",
        "--tb=short"
    ])
    
    print()
    print("=" * 70)
    if result1 == 0 and result2 == 0:
        print("✅ ALL TESTS PASSED")
    else:
        print("❌ SOME TESTS FAILED")
    print("=" * 70)
    
    sys.exit(max(result1, result2))
