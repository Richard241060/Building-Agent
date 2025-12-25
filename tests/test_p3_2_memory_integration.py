# Test P3.2: Memory Integration

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

print("=" * 70)
print("TEST P3.2: MEMORY INTEGRATION")
print("=" * 70)

# TEST 1: Imports
print("")
print("[TEST 1] Imports")
print("-" * 40)

try:
    from ba_components.services import (
        MemoryMixin,
        KontaktMemoryMixin,
        MeisterMemoryMixin,
        ArbeiterMemoryMixin,
        AnalyzerMemoryMixin,
        CoderMemoryMixin,
        reset_memory_service,
    )
    print("  [OK] Imports erfolgreich")
except Exception as e:
    print(f"  [FAIL] Import: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

# Reset Memory für sauberen Test
reset_memory_service()

# TEST 2: MemoryMixin - Basic Usage
print("")
print("[TEST 2] MemoryMixin - Basic Usage")
print("-" * 40)

class TestModule(MemoryMixin):
    def __init__(self):
        self.init_memory("TestModule")

test_mod = TestModule()
assert test_mod.has_memory() == True
assert test_mod._module_name == "TestModule"
print("  [OK] MemoryMixin initialisiert")

# TEST 3: Conversation Memory via Mixin
print("")
print("[TEST 3] Conversation Memory via Mixin")
print("-" * 40)

result = test_mod.memory_add_message("user", "Hallo von TestModule")
assert result == True

result = test_mod.memory_add_message("assistant", "Hi zurück!")
assert result == True

history = test_mod.memory_get_history(limit=10)
assert len(history) == 2
assert history[0]['metadata']['source_module'] == "TestModule"
print(f"  [OK] {len(history)} Nachrichten mit Modul-Tag")

# TEST 4: Working Memory via Mixin (mit Prefix)
print("")
print("[TEST 4] Working Memory via Mixin (mit Prefix)")
print("-" * 40)

test_mod.memory_set("my_key", "my_value")
test_mod.memory_set("config", {"debug": True})

value = test_mod.memory_get("my_key")
assert value == "my_value"

config = test_mod.memory_get("config")
assert config["debug"] == True

# Prüfe dass Key mit Prefix gespeichert wird
assert test_mod.memory_has("my_key") == True
assert test_mod.memory_has("nonexistent") == False
print("  [OK] Working Memory mit Modul-Prefix")

# TEST 5: Global Working Memory (ohne Prefix)
print("")
print("[TEST 5] Global Working Memory (ohne Prefix)")
print("-" * 40)

test_mod.memory_set_global("shared_data", {"shared": True})
value = test_mod.memory_get_global("shared_data")
assert value["shared"] == True
print("  [OK] Global Working Memory funktioniert")

# TEST 6: Modul-Isolation
print("")
print("[TEST 6] Modul-Isolation")
print("-" * 40)

class AnotherModule(MemoryMixin):
    def __init__(self):
        self.init_memory("AnotherModule")

another = AnotherModule()
another.memory_set("my_key", "different_value")

# Gleicher Key, aber verschiedene Werte wegen Prefix
assert test_mod.memory_get("my_key") == "my_value"
assert another.memory_get("my_key") == "different_value"
print("  [OK] Module sind isoliert")

# TEST 7: KontaktMemoryMixin
print("")
print("[TEST 7] KontaktMemoryMixin")
print("-" * 40)

class MockKontakt(KontaktMemoryMixin):
    pass

kontakt = MockKontakt()
kontakt.init_memory()

kontakt.add_user_message("User sagt Hallo")
kontakt.add_assistant_message("Kontakt antwortet")

context = kontakt.get_dialog_context(max_turns=5)
assert len(context) >= 2
print(f"  [OK] Kontakt Dialog: {len(context)} Nachrichten")

# TEST 8: MeisterMemoryMixin
print("")
print("[TEST 8] MeisterMemoryMixin")
print("-" * 40)

class MockMeister(MeisterMemoryMixin):
    pass

meister = MockMeister()
meister.init_memory()

meister.set_current_task("task_001", {"action": "analyze", "target": "main.py"})
task = meister.get_current_task()
assert task["action"] == "analyze"

meister.add_task_result("analyzer", {"files": 5})
meister.add_task_result("coder", {"lines": 100})

results = meister.get_task_results()
assert "analyzer" in results
assert "coder" in results
print(f"  [OK] Meister Task: {results}")

# TEST 9: ArbeiterMemoryMixin
print("")
print("[TEST 9] ArbeiterMemoryMixin")
print("-" * 40)

class MockArbeiter(ArbeiterMemoryMixin):
    pass

arbeiter = MockArbeiter()
arbeiter.init_memory()

arbeiter.cache_tool_result("read_file", "hash123", {"content": "file content"})
cached = arbeiter.get_cached_result("read_file", "hash123")
assert cached["content"] == "file content"

not_cached = arbeiter.get_cached_result("read_file", "other_hash")
assert not_cached is None
print("  [OK] Arbeiter Tool-Cache funktioniert")

# TEST 10: AnalyzerMemoryMixin
print("")
print("[TEST 10] AnalyzerMemoryMixin")
print("-" * 40)

class MockAnalyzer(AnalyzerMemoryMixin):
    pass

analyzer = MockAnalyzer()
analyzer.init_memory()

# Ohne Long-term Memory nur Working Memory testen
analyzer.memory_set("last_analysis", {"file": "test.py", "complexity": 5})
analysis = analyzer.memory_get("last_analysis")
assert analysis["complexity"] == 5
print("  [OK] Analyzer Memory funktioniert")

# TEST 11: CoderMemoryMixin
print("")
print("[TEST 11] CoderMemoryMixin")
print("-" * 40)

class MockCoder(CoderMemoryMixin):
    pass

coder = MockCoder()
coder.init_memory()

coder.memory_set("current_language", "python")
lang = coder.memory_get("current_language")
assert lang == "python"
print("  [OK] Coder Memory funktioniert")

# TEST 12: Memory Context
print("")
print("[TEST 12] Memory Context")
print("-" * 40)

ctx = test_mod.memory_get_context(
    include_conversation=True,
    include_working=True
)
assert 'conversation' in ctx
assert 'working' in ctx
print(f"  [OK] Context Keys: {list(ctx.keys())}")

# TEST 13: Memory Delete
print("")
print("[TEST 13] Memory Delete")
print("-" * 40)

test_mod.memory_set("to_delete", "temp_value")
assert test_mod.memory_has("to_delete") == True

deleted = test_mod.memory_delete("to_delete")
assert deleted == True
assert test_mod.memory_has("to_delete") == False
print("  [OK] Memory Delete funktioniert")

# TEST 14: Meister Clear Task
print("")
print("[TEST 14] Meister Clear Task")
print("-" * 40)

meister.clear_task()
task = meister.get_current_task()
assert task is None
results = meister.get_task_results()
assert results == {}
print("  [OK] Meister Task cleared")

# TEST 15: Shared Memory Service
print("")
print("[TEST 15] Shared Memory Service")
print("-" * 40)

# Alle Module teilen den gleichen MemoryService
assert test_mod.memory is kontakt.memory
assert kontakt.memory is meister.memory
assert meister.memory is arbeiter.memory
print("  [OK] Alle Module nutzen gleichen MemoryService (Singleton)")

# TEST 16: LLM Context Format
print("")
print("[TEST 16] LLM Context Format")
print("-" * 40)

llm_ctx = test_mod.memory_get_llm_context(max_tokens=1000)
assert isinstance(llm_ctx, list)
for msg in llm_ctx:
    assert 'role' in msg
    assert 'content' in msg
print(f"  [OK] LLM Context: {len(llm_ctx)} Nachrichten im richtigen Format")

# SUMMARY
print("")
print("=" * 70)
print("*** ALLE 16 TESTS BESTANDEN ***")
print("=" * 70)
print("")
print("P3.2 Memory Integration - COMPLETE:")
print("  [OK] MemoryMixin (Base)")
print("  [OK] KontaktMemoryMixin (Conversation)")
print("  [OK] MeisterMemoryMixin (Task Context)")
print("  [OK] ArbeiterMemoryMixin (Tool Cache)")
print("  [OK] AnalyzerMemoryMixin (Code Analysis)")
print("  [OK] CoderMemoryMixin (Code Snippets)")
print("  [OK] Modul-Isolation (Prefixed Keys)")
print("  [OK] Shared MemoryService (Singleton)")
print("")

sys.exit(0)
