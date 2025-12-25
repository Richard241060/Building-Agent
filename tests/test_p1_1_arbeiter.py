# Test P1.1: Arbeiter Modul

import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

print("=" * 70)
print("TEST P1.1: ARBEITER MODUL")
print("=" * 70)

# TEST 1: Imports
print("")
print("[TEST 1] Imports & Initialization")
print("-" * 40)

try:
    from ba_components.modules import (
        ArbeiterModul, ToolDefinition, ToolResult,
        ToolRegistry, create_example_tools
    )
    from ba_components.core import (
        Config, get_logger, StateManager,
        MemoryCache, PerformanceTracker
    )
    print("  [OK] Imports erfolgreich")
except Exception as e:
    print("  [FAIL] Import: " + str(e))
    sys.exit(1)

# Create dependencies
config_data = {
    'tools': {'timeout': 30, 'max_retries': 3},
    'logging': {'level': 'ERROR'}  # Quiet for tests
}
config = Config(config_data)
logger = get_logger(__name__)
state_mgr = StateManager()
cache = MemoryCache(max_size=10, default_ttl=60)
perf_tracker = PerformanceTracker()

# Create Arbeiter
arbeiter = ArbeiterModul(config, logger, state_mgr, cache, perf_tracker)
assert arbeiter is not None
print("  [OK] ArbeiterModul erstellt")

# TEST 2: Tool Registry
print("")
print("[TEST 2] Tool Registry")
print("-" * 40)

# Register example tools
example_tools = create_example_tools()
for tool in example_tools:
    arbeiter.register_tool(tool)

assert len(arbeiter.list_tools()) == 3
print("  [OK] 3 Tools registriert")

tools_list = arbeiter.list_tools(category='utility')
assert len(tools_list) == 1
assert tools_list[0]['id'] == 'echo'
print("  [OK] Category filter: utility -> 1 tool")

# TEST 3: Tool Execution
print("")
print("[TEST 3] Tool Execution")
print("-" * 40)

# Execute echo tool
result = arbeiter.execute_tool('echo', {'message': 'Hello World'})
assert result.success == True
assert result.output == 'Echo: Hello World'
print("  [OK] Echo tool: success")

# Execute add tool
result = arbeiter.execute_tool('add', {'a': 5, 'b': 3})
assert result.success == True
assert result.output == 8
print("  [OK] Add tool: 5 + 3 = 8")

# TEST 4: Caching
print("")
print("[TEST 4] Tool Caching")
print("-" * 40)

# First execution (cache miss)
result1 = arbeiter.execute_tool('add', {'a': 10, 'b': 20}, use_cache=True)
assert result1.success == True
assert result1.cached == False
print("  [OK] First call: cache miss")

# Second execution (cache hit)
result2 = arbeiter.execute_tool('add', {'a': 10, 'b': 20}, use_cache=True)
assert result2.success == True
assert result2.cached == True
print("  [OK] Second call: cache hit")

stats = arbeiter.get_stats()
assert stats['cache_hits'] >= 1
print("  [OK] Cache hits: " + str(stats['cache_hits']))

# TEST 5: Task Context Integration
print("")
print("[TEST 5] Task Context Integration")
print("-" * 40)

# Create task context
task_ctx = state_mgr.create_task_context("Test tool execution")
task_id = task_ctx.task_id

# Execute tool with task context
result = arbeiter.execute_tool('echo', {'message': 'Task test'}, task_id=task_id)
assert result.success == True
print("  [OK] Tool executed with task_id")

# Check task context has result
retrieved_ctx = state_mgr.get_task_context(task_id)
assert len(retrieved_ctx.tool_results) >= 1
print("  [OK] Result stored in task context")

# Cleanup
state_mgr.clear_task_context(task_id)

# TEST 6: Error Handling
print("")
print("[TEST 6] Error Handling")
print("-" * 40)

# Non-existent tool
from ba_components.core import ToolNotFoundError
try:
    result = arbeiter.execute_tool('nonexistent', {})
    print("  [FAIL] Should have raised ToolNotFoundError")
except ToolNotFoundError:
    print("  [OK] ToolNotFoundError raised for missing tool")

# Tool with error
def failing_tool():
    raise ValueError("Intentional failure")

failing_tool_def = ToolDefinition(
    id='failing',
    name='Failing Tool',
    description='Always fails',
    parameters={},
    handler=failing_tool,
    category='test',
    retry_on_failure=False
)
arbeiter.register_tool(failing_tool_def)

result = arbeiter.execute_tool('failing', {})
assert result.success == False
assert result.error is not None
print("  [OK] Failed tool returns error result")

# TEST 7: Statistics
print("")
print("[TEST 7] Statistics")
print("-" * 40)

stats = arbeiter.get_stats()
assert stats['total_executions'] > 0
assert stats['successful_executions'] > 0
assert stats['registered_tools'] >= 4
print("  [OK] Total executions: " + str(stats['total_executions']))
print("  [OK] Successful: " + str(stats['successful_executions']))
print("  [OK] Failed: " + str(stats['failed_executions']))
print("  [OK] Cache hit rate: " + str(round(stats['cache_hit_rate'], 2)))

# TEST 8: Performance Tracking
print("")
print("[TEST 8] Performance Tracking")
print("-" * 40)

# Execute tool to generate metrics
arbeiter.execute_tool('add', {'a': 1, 'b': 1})

metrics = perf_tracker.get_metrics('tool_add')
assert len(metrics) > 0
print("  [OK] Performance metrics collected")

avg_duration = perf_tracker.get_average('tool_add')
assert avg_duration >= 0
print("  [OK] Average duration: " + str(round(avg_duration, 4)) + "s")

# SUMMARY
print("")
print("=" * 70)
print("*** ALLE 8 TESTS BESTANDEN ***")
print("=" * 70)
print("")
print("P1.1 Arbeiter Modul - COMPLETE:")
print("  [OK] Imports & Initialization")
print("  [OK] Tool Registry")
print("  [OK] Tool Execution")
print("  [OK] Tool Caching")
print("  [OK] Task Context Integration")
print("  [OK] Error Handling")
print("  [OK] Statistics")
print("  [OK] Performance Tracking")
print("")
print("NAECHSTER SCHRITT:")
print("  P1.2: Analyzer Modul")
print("  P1.3: Coder Modul")
print("  P1.4: Meister V3")
print("")

sys.exit(0)
