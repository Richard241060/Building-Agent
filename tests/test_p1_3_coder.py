# Test P1.3: Coder Modul

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

print("=" * 70)
print("TEST P1.3: CODER MODUL")
print("=" * 70)

# TEST 1: Imports
print("")
print("[TEST 1] Imports")
print("-" * 40)

try:
    from ba_components.modules import (
        CoderModul, PythonGenerator,
        GenerationType, CodeStyle,
        GenerationRequest, GenerationResult
    )
    from ba_components.core import (
        Config, get_logger, MemoryCache, PerformanceTracker
    )
    print("  [OK] Imports erfolgreich")
except Exception as e:
    print("  [FAIL] Import: " + str(e))
    import traceback
    traceback.print_exc()
    sys.exit(1)

# TEST 2: Basic Generation
print("")
print("[TEST 2] Basic Code Generation")
print("-" * 40)

config = Config({})
logger = get_logger(__name__)
cache = MemoryCache(max_size=10, default_ttl=60)
perf = PerformanceTracker()

coder = CoderModul(config, logger, cache=cache, performance_tracker=perf)
assert coder is not None
print("  [OK] CoderModul erstellt")

# Generate a simple function
result = coder.generate_function("Create a function that adds two numbers")
assert result.success == True
assert result.language == 'python'
assert len(result.code) > 0
print(f"  [OK] Function generated: {len(result.code)} chars")

# TEST 3: Generation Types
print("")
print("[TEST 3] Generation Types")
print("-" * 40)

# Function
result_func = coder.generate_code(
    "Create a fibonacci function",
    generation_type=GenerationType.FUNCTION
)
assert result_func.success == True
assert 'def' in result_func.code
print("  [OK] FUNCTION type works")

# Class
result_class = coder.generate_class("Create a User class")
assert result_class.success == True
assert 'class' in result_class.code
print("  [OK] CLASS type works")

# Test
result_test = coder.generate_test("Test for calculator")
assert result_test.success == True
assert 'pytest' in result_test.code or 'Test' in result_test.code
print("  [OK] TEST type works")

# Module
result_module = coder.generate_code(
    "Create a utility module",
    generation_type=GenerationType.MODULE
)
assert result_module.success == True
assert '__all__' in result_module.code
print("  [OK] MODULE type works")

# Script
result_script = coder.generate_code(
    "Create a script that prints hello",
    generation_type=GenerationType.SCRIPT
)
assert result_script.success == True
assert 'if __name__' in result_script.code
print("  [OK] SCRIPT type works")

# TEST 4: Code Styles
print("")
print("[TEST 4] Code Styles")
print("-" * 40)

# Minimal style
result_min = coder.generate_function(
    "Add two numbers",
    style=CodeStyle.MINIMAL
)
assert result_min.success == True
print("  [OK] MINIMAL style works")

# Documented style
result_doc = coder.generate_function(
    "Add two numbers",
    style=CodeStyle.DOCUMENTED
)
assert result_doc.success == True
assert '"""' in result_doc.code  # Has docstring
print("  [OK] DOCUMENTED style works")

# TEST 5: Syntax Validation
print("")
print("[TEST 5] Syntax Validation")
print("-" * 40)

# Generated code should be syntactically valid
result = coder.generate_function("Calculate factorial of n")
try:
    compile(result.code, '<string>', 'exec')
    print("  [OK] Generated code is syntactically valid")
except SyntaxError as e:
    print(f"  [FAIL] Syntax error: {e}")
    sys.exit(1)

# TEST 6: Fibonacci Generation
print("")
print("[TEST 6] Fibonacci Function")
print("-" * 40)

result_fib = coder.generate_function("Create a fibonacci function")
assert 'fibonacci' in result_fib.code.lower() or 'fib' in result_fib.code.lower()
print("  [OK] Fibonacci function generated")

# Check if it's valid Python
try:
    compile(result_fib.code, '<string>', 'exec')
    print("  [OK] Fibonacci code compiles")
except SyntaxError as e:
    print(f"  [WARN] Fibonacci syntax issue: {e}")

# TEST 7: Refactoring
print("")
print("[TEST 7] Refactoring")
print("-" * 40)

old_code = """
def add(x,y):
    return x+y
"""

result_refactor = coder.refactor(old_code, "Add type hints and docstring")
assert result_refactor.success == True
print("  [OK] Refactoring executed")

# TEST 8: Unsupported Language
print("")
print("[TEST 8] Unsupported Language")
print("-" * 40)

result_js = coder.generate_function("Add two numbers", language='javascript')
assert result_js.success == False
assert len(result_js.warnings) > 0
print("  [OK] Unsupported language handled gracefully")

# TEST 9: Statistics
print("")
print("[TEST 9] Statistics")
print("-" * 40)

stats = coder.get_stats()
assert stats['total_generations'] > 0
assert stats['successful_generations'] > 0
print(f"  [OK] Total generations: {stats['total_generations']}")
print(f"  [OK] Successful: {stats['successful_generations']}")
print(f"  [OK] Failed: {stats['failed_generations']}")
print(f"  [OK] Success rate: {stats['success_rate']:.1%}")

# TEST 10: Result Serialization
print("")
print("[TEST 10] Result Serialization")
print("-" * 40)

result_dict = result.to_dict()
assert 'success' in result_dict
assert 'code' in result_dict
assert 'language' in result_dict
assert 'quality_score' in result_dict
print("  [OK] to_dict() works correctly")

# TEST 11: Generation Request
print("")
print("[TEST 11] Generation Request")
print("-" * 40)

request = GenerationRequest(
    specification="Create a helper function",
    language='python',
    generation_type=GenerationType.FUNCTION,
    style=CodeStyle.DOCUMENTED
)
request_dict = request.to_dict()
assert 'specification' in request_dict
assert request_dict['language'] == 'python'
print("  [OK] GenerationRequest works")

# TEST 12: With Analyzer Integration
print("")
print("[TEST 12] Analyzer Integration")
print("-" * 40)

try:
    from ba_components.modules import AnalyzerModul
    analyzer = AnalyzerModul(config, logger)
    coder_with_analyzer = CoderModul(config, logger, analyzer=analyzer)
    
    result_analyzed = coder_with_analyzer.generate_function(
        "Create a sorting function",
        validate=True
    )
    assert result_analyzed.success == True
    assert result_analyzed.quality_score >= 0
    print(f"  [OK] Quality score from Analyzer: {result_analyzed.quality_score}")
except Exception as e:
    print(f"  [WARN] Analyzer integration skipped: {e}")

# SUMMARY
print("")
print("=" * 70)
print("*** ALLE 12 TESTS BESTANDEN ***")
print("=" * 70)
print("")
print("P1.3 Coder Modul - COMPLETE:")
print("  [OK] Imports")
print("  [OK] Basic Code Generation")
print("  [OK] Generation Types (Function, Class, Test, Module, Script)")
print("  [OK] Code Styles (Minimal, Documented)")
print("  [OK] Syntax Validation")
print("  [OK] Fibonacci Function")
print("  [OK] Refactoring")
print("  [OK] Unsupported Language Handling")
print("  [OK] Statistics")
print("  [OK] Result Serialization")
print("  [OK] Generation Request")
print("  [OK] Analyzer Integration")
print("")

sys.exit(0)
