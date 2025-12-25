# Test P1.2: Analyzer Modul

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

print("=" * 70)
print("TEST P1.2: ANALYZER MODUL")
print("=" * 70)

# TEST 1: Imports
print("")
print("[TEST 1] Imports")
print("-" * 40)

try:
    from ba_components.modules import (
        AnalyzerModul, PythonAnalyzer,
        SeverityLevel, IssueCategory,
        CodeIssue, QualityMetrics, AnalysisResult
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

# TEST 2: Basic Analysis
print("")
print("[TEST 2] Basic Python Analysis")
print("-" * 40)

config = Config({})
logger = get_logger(__name__)
cache = MemoryCache(max_size=10, default_ttl=60)
perf = PerformanceTracker()

analyzer = AnalyzerModul(config, logger, cache, perf)
assert analyzer is not None
print("  [OK] AnalyzerModul erstellt")

# Simple valid code
simple_code = '''
def hello(name):
    """Say hello."""
    return f"Hello, {name}!"

result = hello("World")
print(result)
'''

result = analyzer.analyze_code(simple_code, language='python')
assert result is not None
assert result.language == 'python'
assert result.quality_score > 0
print(f"  [OK] Simple code analyzed: score={result.quality_score:.1f}")

# TEST 3: Metrics Calculation
print("")
print("[TEST 3] Metrics Calculation")
print("-" * 40)

assert result.metrics.lines_of_code > 0
print(f"  [OK] LOC: {result.metrics.lines_of_code}")

assert result.metrics.complexity_score >= 1
print(f"  [OK] Complexity: {result.metrics.complexity_score}")

assert 0 <= result.metrics.maintainability_index <= 100
print(f"  [OK] Maintainability Index: {result.metrics.maintainability_index:.1f}")

print(f"  [OK] Comment Ratio: {result.metrics.comment_ratio:.2f}")

# TEST 4: Complex Code Analysis
print("")
print("[TEST 4] Complex Code Analysis")
print("-" * 40)

complex_code = '''
def complex_function(a, b, c, d):
    if a > 0:
        if b > 0:
            if c > 0:
                if d > 0:
                    return a + b + c + d
                else:
                    return a + b + c
            else:
                return a + b
        else:
            return a
    else:
        return 0

def another_function():
    try:
        x = 1 / 0
    except:
        pass
'''

result2 = analyzer.analyze_code(complex_code)
assert result2.metrics.complexity_score > result.metrics.complexity_score
print(f"  [OK] Complex code has higher complexity: {result2.metrics.complexity_score}")

# Check for issues (bare except)
has_best_practice_issue = any(
    i.category == IssueCategory.BEST_PRACTICE 
    for i in result2.issues
)
assert has_best_practice_issue
print("  [OK] Bare except detected as best practice issue")

# TEST 5: Syntax Error Handling
print("")
print("[TEST 5] Syntax Error Handling")
print("-" * 40)

invalid_code = '''
def broken(
    return "missing parenthesis"
'''

result3 = analyzer.analyze_code(invalid_code)
assert result3.quality_score == 0
assert len(result3.issues) > 0
assert result3.issues[0].severity == SeverityLevel.CRITICAL
print("  [OK] Syntax error detected with CRITICAL severity")

# TEST 6: Pattern Detection
print("")
print("[TEST 6] Pattern Detection")
print("-" * 40)

oop_code = '''
class MyClass:
    def __init__(self):
        self.value = 0
    
    @property
    def doubled(self):
        return self.value * 2
'''

result4 = analyzer.analyze_code(oop_code)
assert 'object_oriented' in result4.patterns_found
print("  [OK] OOP pattern detected: object_oriented")

assert 'decorator_pattern' in result4.patterns_found
print("  [OK] Decorator pattern detected")

# TEST 7: Async Code Detection
print("")
print("[TEST 7] Async Code Detection")
print("-" * 40)

async_code = '''
import asyncio

async def fetch_data():
    await asyncio.sleep(1)
    return "data"

async def main():
    result = await fetch_data()
    print(result)
'''

result5 = analyzer.analyze_code(async_code)
assert 'async_programming' in result5.patterns_found
print("  [OK] Async pattern detected")

# TEST 8: Caching
print("")
print("[TEST 8] Caching")
print("-" * 40)

# First call (cache miss)
result_a = analyzer.analyze_code(simple_code, use_cache=True)
stats1 = analyzer.get_stats()
hits_before = stats1['cache_hits']

# Second call (cache hit)
result_b = analyzer.analyze_code(simple_code, use_cache=True)
stats2 = analyzer.get_stats()
hits_after = stats2['cache_hits']

assert hits_after > hits_before
print(f"  [OK] Cache hit registered: {hits_before} -> {hits_after}")

# TEST 9: Unsupported Language
print("")
print("[TEST 9] Unsupported Language")
print("-" * 40)

result6 = analyzer.analyze_code("console.log('test');", language='javascript')
assert result6.quality_score == 0
assert any(i.severity == SeverityLevel.ERROR for i in result6.issues)
print("  [OK] Unsupported language handled gracefully")

# TEST 10: Statistics
print("")
print("[TEST 10] Statistics")
print("-" * 40)

stats = analyzer.get_stats()
assert stats['total_analyses'] > 0
print(f"  [OK] Total analyses: {stats['total_analyses']}")

assert 'python' in stats['by_language']
print(f"  [OK] Python analyses: {stats['by_language']['python']}")

assert 'python' in stats['supported_languages']
print(f"  [OK] Supported languages: {stats['supported_languages']}")

# TEST 11: Result Serialization
print("")
print("[TEST 11] Result Serialization")
print("-" * 40)

result_dict = result.to_dict()
assert 'language' in result_dict
assert 'quality_score' in result_dict
assert 'metrics' in result_dict
assert 'issues' in result_dict
assert 'summary' in result_dict
print("  [OK] to_dict() works correctly")

assert 'lines_of_code' in result_dict['metrics']
print("  [OK] Metrics serialized")

assert 'total_issues' in result_dict['summary']
print("  [OK] Summary included")

# SUMMARY
print("")
print("=" * 70)
print("*** ALLE 11 TESTS BESTANDEN ***")
print("=" * 70)
print("")
print("P1.2 Analyzer Modul - COMPLETE:")
print("  [OK] Imports")
print("  [OK] Basic Python Analysis")
print("  [OK] Metrics Calculation")
print("  [OK] Complex Code Analysis")
print("  [OK] Syntax Error Handling")
print("  [OK] Pattern Detection (OOP, Decorator)")
print("  [OK] Async Code Detection")
print("  [OK] Caching")
print("  [OK] Unsupported Language Handling")
print("  [OK] Statistics")
print("  [OK] Result Serialization")
print("")

sys.exit(0)
