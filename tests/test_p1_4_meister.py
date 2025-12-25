# Test P1.4: Meister Modul

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

print("=" * 70)
print("TEST P1.4: MEISTER MODUL")
print("=" * 70)

# TEST 1: Imports
print("")
print("[TEST 1] Imports")
print("-" * 40)

try:
    from ba_components.modules import (
        MeisterModul, TaskClassifier,
        TaskType, DelegationTarget,
        TaskRequest, TaskResult,
        WorkflowStep, WorkflowEngine
    )
    from ba_components.core import (
        Config, get_logger, PerformanceTracker
    )
    print("  [OK] Imports erfolgreich")
except Exception as e:
    print("  [FAIL] Import: " + str(e))
    import traceback
    traceback.print_exc()
    sys.exit(1)

# TEST 2: Task Classification
print("")
print("[TEST 2] Task Classification")
print("-" * 40)

classifier = TaskClassifier()

# Analyze tasks
task_type = classifier.classify("Analyze this code for quality")
assert task_type == TaskType.ANALYZE
print("  [OK] 'Analyze' classified correctly")

# Generate tasks
task_type = classifier.classify("Create a new function")
assert task_type == TaskType.GENERATE
print("  [OK] 'Generate' classified correctly")

# Refactor tasks
task_type = classifier.classify("Refactor and improve this code")
assert task_type == TaskType.REFACTOR
print("  [OK] 'Refactor' classified correctly")

# Execute tasks
task_type = classifier.classify("Run the build script")
assert task_type == TaskType.EXECUTE
print("  [OK] 'Execute' classified correctly")

# Composite tasks
task_type = classifier.classify("Analyze the code and then generate tests")
assert task_type == TaskType.COMPOSITE
print("  [OK] 'Composite' classified correctly")

# TEST 3: Delegation Targets
print("")
print("[TEST 3] Delegation Targets")
print("-" * 40)

target = classifier.get_delegation_target(TaskType.ANALYZE)
assert target == DelegationTarget.ANALYZER
print("  [OK] ANALYZE -> ANALYZER")

target = classifier.get_delegation_target(TaskType.GENERATE)
assert target == DelegationTarget.CODER
print("  [OK] GENERATE -> CODER")

target = classifier.get_delegation_target(TaskType.EXECUTE)
assert target == DelegationTarget.ARBEITER
print("  [OK] EXECUTE -> ARBEITER")

target = classifier.get_delegation_target(TaskType.COMPOSITE)
assert target == DelegationTarget.SELF
print("  [OK] COMPOSITE -> SELF")

# TEST 4: Meister Initialization
print("")
print("[TEST 4] Meister Initialization")
print("-" * 40)

config = Config({})
logger = get_logger(__name__)
perf = PerformanceTracker()

meister = MeisterModul(config, logger, performance_tracker=perf)
assert meister is not None
print("  [OK] MeisterModul erstellt")

# TEST 5: Module Registration
print("")
print("[TEST 5] Module Registration")
print("-" * 40)

# Create mock modules
class MockAnalyzer:
    def analyze_code(self, code, language='python'):
        return {'quality_score': 85.0, 'issues': []}

class MockCoder:
    def generate_code(self, spec):
        return type('Result', (), {'success': True, 'code': 'def test(): pass'})()
    def generate_function(self, spec):
        return self.generate_code(spec)
    def refactor(self, code, spec):
        return type('Result', (), {'success': True, 'code': code})()

class MockArbeiter:
    def execute_tool(self, tool_name, params):
        return {'tool': tool_name, 'result': 'executed'}

meister.register_module('analyzer', MockAnalyzer())
meister.register_module('coder', MockCoder())
meister.register_module('arbeiter', MockArbeiter())

modules = meister.get_registered_modules()
assert 'analyzer' in modules
assert 'coder' in modules
assert 'arbeiter' in modules
print(f"  [OK] Registered modules: {modules}")

# TEST 6: Task Classification via Meister
print("")
print("[TEST 6] Task Classification via Meister")
print("-" * 40)

classification = meister.classify_task("Analyze this code")
assert classification['task_type'] == 'analyze'
assert classification['target'] == 'analyzer'
assert classification['available'] == True
print(f"  [OK] Classification: {classification}")

# TEST 7: Orchestration - Analyze
print("")
print("[TEST 7] Orchestration - Analyze")
print("-" * 40)

result = meister.orchestrate(
    task="Analyze this code",
    context={'code': 'def hello(): pass', 'language': 'python'}
)
assert result.success == True
assert 'analyzer' in result.delegated_to
assert result.task_type == TaskType.ANALYZE
print(f"  [OK] Analyze task: success={result.success}")
print(f"  [OK] Delegated to: {result.delegated_to}")

# TEST 8: Orchestration - Generate
print("")
print("[TEST 8] Orchestration - Generate")
print("-" * 40)

result = meister.orchestrate(
    task="Create a new helper function",
    context={}
)
assert result.success == True
assert 'coder' in result.delegated_to
assert result.task_type == TaskType.GENERATE
print(f"  [OK] Generate task: success={result.success}")

# TEST 9: Orchestration - Execute
print("")
print("[TEST 9] Orchestration - Execute")
print("-" * 40)

result = meister.orchestrate(
    task="Run the test tool",
    context={'tool': 'test_runner', 'params': {}}
)
assert result.success == True
assert 'arbeiter' in result.delegated_to
print(f"  [OK] Execute task: success={result.success}")

# TEST 10: Orchestration - Composite
print("")
print("[TEST 10] Orchestration - Composite")
print("-" * 40)

result = meister.orchestrate(
    task="Analyze the code and create tests",
    context={'code': 'def hello(): pass'}
)
assert result.task_type == TaskType.COMPOSITE
assert len(result.delegated_to) >= 1
print(f"  [OK] Composite task: delegated to {result.delegated_to}")
print(f"  [OK] Steps: {len(result.steps)}")

# TEST 11: Statistics
print("")
print("[TEST 11] Statistics")
print("-" * 40)

stats = meister.get_stats()
assert stats['total_tasks'] >= 4
assert stats['successful_tasks'] >= 4
print(f"  [OK] Total tasks: {stats['total_tasks']}")
print(f"  [OK] Successful: {stats['successful_tasks']}")
print(f"  [OK] Success rate: {stats['success_rate']:.1%}")

# TEST 12: TaskRequest/TaskResult Serialization
print("")
print("[TEST 12] Serialization")
print("-" * 40)

request = TaskRequest(
    task="Test task",
    task_type=TaskType.ANALYZE,
    context={'key': 'value'},
    priority=7
)
req_dict = request.to_dict()
assert 'task' in req_dict
assert req_dict['priority'] == 7
print("  [OK] TaskRequest.to_dict() works")

result_dict = result.to_dict()
assert 'success' in result_dict
assert 'duration_ms' in result_dict
print("  [OK] TaskResult.to_dict() works")

# TEST 13: German Keywords
print("")
print("[TEST 13] German Keywords")
print("-" * 40)

task_type = classifier.classify("Analysiere diesen Code")
assert task_type == TaskType.ANALYZE
print("  [OK] 'Analysiere' -> ANALYZE")

task_type = classifier.classify("Erstelle eine neue Funktion")
assert task_type == TaskType.GENERATE
print("  [OK] 'Erstelle' -> GENERATE")

task_type = classifier.classify("Verbessere den Code")
assert task_type == TaskType.REFACTOR
print("  [OK] 'Verbessere' -> REFACTOR")

# SUMMARY
print("")
print("=" * 70)
print("*** ALLE 13 TESTS BESTANDEN ***")
print("=" * 70)
print("")
print("P1.4 Meister Modul - COMPLETE:")
print("  [OK] Imports")
print("  [OK] Task Classification (EN + DE)")
print("  [OK] Delegation Targets")
print("  [OK] Meister Initialization")
print("  [OK] Module Registration")
print("  [OK] Task Classification via Meister")
print("  [OK] Orchestration - Analyze")
print("  [OK] Orchestration - Generate")
print("  [OK] Orchestration - Execute")
print("  [OK] Orchestration - Composite")
print("  [OK] Statistics")
print("  [OK] Serialization")
print("  [OK] German Keywords")
print("")

sys.exit(0)
