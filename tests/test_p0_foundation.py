# Test P0: Foundation Components (V2 - Single Session)

import sys
import time
import threading
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

print("=" * 70)
print("TEST P0: FOUNDATION COMPONENTS (V2)")
print("=" * 70)

# TEST 1
print("")
print("[TEST 1] Exception Hierarchy")
print("-" * 40)

try:
    from ba_components.core import (
        BAException, RecoverableError, TransientError,
        NonRecoverableError, ErrorHandler, ToolNotFoundError,
        is_recoverable, get_error_category,
    )
    print("  [OK] Imports erfolgreich")
except Exception as e:
    print("  [FAIL] Import: " + str(e))
    sys.exit(1)

try:
    raise ToolNotFoundError("test_tool")
except RecoverableError as e:
    print("  [OK] ToolNotFoundError ist RecoverableError")
    assert is_recoverable(e)
    print("  [OK] is_recoverable() funktioniert")
    assert get_error_category(e) == 'tool_error'
    print("  [OK] get_error_category() = tool_error")

transient = TransientError("Network timeout", retry_after=2.0)
assert transient.retry_after == 2.0
print("  [OK] TransientError.retry_after = 2.0s")

result = ErrorHandler.handle(transient)
assert result['recoverable'] == True
assert result['action'] == 'retry'
print("  [OK] ErrorHandler.handle() action=retry")

print("")
print("[PASS] TEST 1: Exception Hierarchy OK!")

# TEST 2
print("")
print("[TEST 2] Thread-Safe Patterns")
print("-" * 40)

from ba_components.core import ThreadSafeSingleton, ThreadSafeRegistry, ThreadSafeCounter
print("  [OK] Imports erfolgreich")

creation_count = 0
def create_instance():
    global creation_count
    creation_count += 1
    return {"id": creation_count}

singleton = ThreadSafeSingleton(create_instance)
instances = []

def get_instance():
    instances.append(singleton.get())

threads = [threading.Thread(target=get_instance) for _ in range(10)]
for t in threads: t.start()
for t in threads: t.join()

assert creation_count == 1
assert all(inst is instances[0] for inst in instances)
print("  [OK] ThreadSafeSingleton: 1x bei 10 Threads")

registry = ThreadSafeRegistry()
registry.register("tool1", {"name": "search"})
registry.register("tool2", {"name": "write"})
assert len(registry) == 2
print("  [OK] ThreadSafeRegistry: 2 Items")

counter = ThreadSafeCounter()
def inc(): 
    for _ in range(100): counter.increment("req")
threads = [threading.Thread(target=inc) for _ in range(10)]
for t in threads: t.start()
for t in threads: t.join()
assert counter.get("req") == 1000
print("  [OK] ThreadSafeCounter: 1000")

print("")
print("[PASS] TEST 2: Thread-Safe Patterns OK!")

# TEST 3
print("")
print("[TEST 3] Lifecycle Management")
print("-" * 40)

from ba_components.core import LifecycleManager, InitPhase
print("  [OK] Imports erfolgreich")

manager = LifecycleManager()
init_order = []

manager.register(InitPhase.CORE, 'config', lambda c: init_order.append('config') or {'debug': True})
manager.register(InitPhase.CORE, 'logger', lambda c: init_order.append('logger') or {'level': 'INFO'})
manager.register(InitPhase.STORAGE, 'database', lambda c: init_order.append('database') or {'config': c['config']})
manager.register(InitPhase.TOOLS, 'tools', lambda c: init_order.append('tools') or {'db': c['database']})

components = manager.initialize_all()

assert init_order == ['config', 'logger', 'database', 'tools']
print("  [OK] Reihenfolge: config -> logger -> database -> tools")
assert components['database']['config']['debug'] == True
print("  [OK] Dependency Injection funktioniert")

manager.shutdown()
print("  [OK] Shutdown erfolgreich")

print("")
print("[PASS] TEST 3: Lifecycle Management OK!")

# TEST 4 - UPDATED FOR SINGLE SESSION
print("")
print("[TEST 4] State Management (Single Persistent Session)")
print("-" * 40)

from ba_components.core import StateManager, TaskStatus
print("  [OK] Imports erfolgreich")

state_mgr = StateManager()

# Test 4.1: Single Application State
app_state = state_mgr.get_application_state()
assert app_state.session_id == "ba_main_session"
print("  [OK] Application State: ba_main_session")

# Test 4.2: Conversation History (persistent)
app_state.add_message("user", "Hallo")
app_state.add_message("assistant", "Hi")
assert len(app_state.conversation_history) == 2
print("  [OK] Conversation History: 2 Nachrichten")

# Test 4.3: Get same instance (singleton behavior)
app_state2 = state_mgr.get_application_state()
assert app_state2 is app_state
assert len(app_state2.conversation_history) == 2
print("  [OK] Gleiche Instanz: Singleton funktioniert")

# Test 4.4: Task Contexts (multiple, isolated)
task1 = state_mgr.create_task_context("Query 1")
task2 = state_mgr.create_task_context("Query 2")
assert task1.task_id != task2.task_id
print("  [OK] 2 Tasks mit unterschiedlichen IDs")

# Test 4.5: Task Isolation
task1.mark_running()
task1.add_tool_result("tool1", {"ok": True})
task1.set_data("key1", "value1")

task2.mark_running()
task2.set_data("key2", "value2")

assert task1.get_data("key1") == "value1"
assert task1.get_data("key2") is None
assert task2.get_data("key2") == "value2"
assert task2.get_data("key1") is None
print("  [OK] Task Isolation: Getrennte Contexts")

# Test 4.6: Task Lifecycle
task1.mark_completed()
assert task1.status == TaskStatus.COMPLETED
print("  [OK] Task Status: COMPLETED")

# Test 4.7: Task Cleanup
state_mgr.clear_task_context(task1.task_id)
assert state_mgr.get_task_context(task1.task_id) is None
print("  [OK] Task Context geloescht")

# Test 4.8: Conversation persists after task cleanup
assert len(app_state.conversation_history) == 2
print("  [OK] Conversation bleibt nach Task-Cleanup erhalten")

# Test 4.9: Global Context
app_state.set_global_context("project", "BA_V3")
assert app_state.get_global_context("project") == "BA_V3"
print("  [OK] Global Context funktioniert")

# Test 4.10: Stats
stats = state_mgr.get_stats()
assert stats['session_id'] == "ba_main_session"
assert stats['total_messages'] == 2
print("  [OK] Stats: session_id + message count")

print("")
print("[PASS] TEST 4: State Management (Single Session) OK!")

# SUMMARY
print("")
print("=" * 70)
print("*** ALLE 4 TESTS BESTANDEN ***")
print("=" * 70)
print("")
print("Phase 0 Foundation (Teil 1) - V2:")
print("  P0.1 [OK] Exception Hierarchy + ErrorHandler")
print("  P0.2 [OK] Lifecycle Management")
print("  P0.3 [OK] State Management (SINGLE SESSION)")
print("  P0.4 [OK] Thread-Safe Patterns")
print("")
print("WICHTIG: P0.3 jetzt mit Single Persistent Session!")
print("  - Nur EINE ApplicationState (ba_main_session)")
print("  - Conversation History nie geloescht")
print("  - TaskContexts pro Task (temporary)")
print("  - Thread-safe fuer Gradio Multi-Tab")
print("")
