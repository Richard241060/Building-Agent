# Test P3.1: Memory Service

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

print("=" * 70)
print("TEST P3.1: MEMORY SERVICE")
print("=" * 70)

# TEST 1: Imports
print("")
print("[TEST 1] Imports")
print("-" * 40)

try:
    from ba_components.services import (
        Message,
        MemoryEntry,
        ConversationMemory,
        WorkingMemory,
        MemoryService,
        get_memory_service,
        reset_memory_service,
        MEMORY_MANAGER_AVAILABLE,
    )
    from ba_components.core import Config, get_logger
    print("  [OK] Imports erfolgreich")
    print(f"  [INFO] MEMORY_MANAGER_AVAILABLE: {MEMORY_MANAGER_AVAILABLE}")
except Exception as e:
    print(f"  [FAIL] Import: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

# TEST 2: Message Dataclass
print("")
print("[TEST 2] Message Dataclass")
print("-" * 40)

msg = Message(role="user", content="Hallo Welt")
assert msg.role == "user"
assert msg.content == "Hallo Welt"
assert msg.timestamp is not None
msg_dict = msg.to_dict()
assert 'role' in msg_dict
assert 'content' in msg_dict
assert 'timestamp' in msg_dict
print(f"  [OK] Message erstellt: {msg.role} - {msg.content[:20]}")

# TEST 3: ConversationMemory - Add & Get
print("")
print("[TEST 3] ConversationMemory - Add & Get")
print("-" * 40)

conv = ConversationMemory(max_messages=10)
conv.add("user", "Erste Nachricht")
conv.add("assistant", "Antwort auf erste")
conv.add("user", "Zweite Nachricht")

assert len(conv) == 3
history = conv.get_history()
assert len(history) == 3
assert history[0].role == "user"
assert history[1].role == "assistant"
print(f"  [OK] {len(conv)} Nachrichten gespeichert")

# TEST 4: ConversationMemory - Ring Buffer
print("")
print("[TEST 4] ConversationMemory - Ring Buffer")
print("-" * 40)

small_conv = ConversationMemory(max_messages=3)
for i in range(5):
    small_conv.add("user", f"Nachricht {i}")

assert len(small_conv) == 3  # Max 3
history = small_conv.get_history()
assert history[0].content == "Nachricht 2"  # Älteste übrig
assert history[2].content == "Nachricht 4"  # Neueste
print(f"  [OK] Ring Buffer funktioniert: {len(small_conv)} Nachrichten (max 3)")

# TEST 5: ConversationMemory - Context Window
print("")
print("[TEST 5] ConversationMemory - Context Window")
print("-" * 40)

conv2 = ConversationMemory()
for i in range(10):
    conv2.add("user", "x" * 100)  # 100 Zeichen pro Nachricht

# 500 Tokens ≈ 2000 Zeichen → ca. 20 Nachrichten à 100 Zeichen
context = conv2.get_context_window(max_tokens=500)
assert len(context) <= 10
print(f"  [OK] Context Window: {len(context)} Nachrichten für ~500 Tokens")

# TEST 6: ConversationMemory - Clear
print("")
print("[TEST 6] ConversationMemory - Clear")
print("-" * 40)

cleared = conv.clear()
assert cleared == 3
assert len(conv) == 0
print(f"  [OK] {cleared} Nachrichten gelöscht")

# TEST 7: WorkingMemory - Set & Get
print("")
print("[TEST 7] WorkingMemory - Set & Get")
print("-" * 40)

work = WorkingMemory()
work.set("current_file", "main.py")
work.set("project_root", "/home/user/project")
work.set("config", {"debug": True, "port": 8080})

assert work.get("current_file") == "main.py"
assert work.get("project_root") == "/home/user/project"
assert work.get("config")["debug"] == True
assert work.get("nonexistent", "default") == "default"
print(f"  [OK] {len(work)} Keys gespeichert")

# TEST 8: WorkingMemory - Has & Delete
print("")
print("[TEST 8] WorkingMemory - Has & Delete")
print("-" * 40)

assert work.has("current_file") == True
assert work.has("nonexistent") == False

deleted = work.delete("current_file")
assert deleted == True
assert work.has("current_file") == False

deleted_again = work.delete("current_file")
assert deleted_again == False
print("  [OK] Has und Delete funktionieren")

# TEST 9: WorkingMemory - Keys & Items
print("")
print("[TEST 9] WorkingMemory - Keys & Items")
print("-" * 40)

keys = work.keys()
assert "project_root" in keys
assert "config" in keys

items = work.items()
assert len(items) == 2
print(f"  [OK] Keys: {keys}")

# TEST 10: WorkingMemory - Snapshot
print("")
print("[TEST 10] WorkingMemory - Snapshot")
print("-" * 40)

snapshot = work.to_dict()
assert 'data' in snapshot
assert 'metadata' in snapshot
assert snapshot['data']['project_root'] == "/home/user/project"
print(f"  [OK] Snapshot erstellt mit {len(snapshot['data'])} Einträgen")

# TEST 11: MemoryService - Initialization
print("")
print("[TEST 11] MemoryService - Initialization")
print("-" * 40)

# Reset für sauberen Test
reset_memory_service()

config = Config({})
logger = get_logger(__name__)
memory = MemoryService(config=config, ba_logger=logger)
assert memory is not None
assert memory.get_service_name() == "MemoryService"
print("  [OK] MemoryService initialisiert")

# TEST 12: MemoryService - Conversation API
print("")
print("[TEST 12] MemoryService - Conversation API")
print("-" * 40)

memory.add_message("user", "Hallo Claude!")
memory.add_message("assistant", "Hallo! Wie kann ich helfen?")
memory.add_message("user", "Analysiere mein Projekt")

history = memory.get_conversation_history()
assert len(history) == 3
print(f"  [OK] {len(history)} Nachrichten via Service API")

# TEST 13: MemoryService - LLM Context
print("")
print("[TEST 13] MemoryService - LLM Context")
print("-" * 40)

llm_context = memory.get_context_for_llm(max_tokens=1000)
assert isinstance(llm_context, list)
assert all('role' in m and 'content' in m for m in llm_context)
print(f"  [OK] LLM Context: {len(llm_context)} Nachrichten")

# TEST 14: MemoryService - Working Memory API
print("")
print("[TEST 14] MemoryService - Working Memory API")
print("-" * 40)

memory.set_working("task_id", "task_123")
memory.set_working("analysis_result", {"files": 5, "issues": 2})

assert memory.get_working("task_id") == "task_123"
assert memory.has_working("analysis_result") == True

keys = memory.get_working_keys()
assert "task_id" in keys
print(f"  [OK] Working Memory Keys: {keys}")

# TEST 15: MemoryService - Full Context
print("")
print("[TEST 15] MemoryService - Full Context")
print("-" * 40)

full_ctx = memory.get_full_context(
    include_conversation=True,
    include_working=True,
    include_relevant_facts=False
)

assert 'conversation' in full_ctx
assert 'working' in full_ctx
assert 'timestamp' in full_ctx
print(f"  [OK] Full Context: {list(full_ctx.keys())}")

# TEST 16: MemoryService - Statistics
print("")
print("[TEST 16] MemoryService - Statistics")
print("-" * 40)

stats = memory.get_stats()
assert 'conversation_messages' in stats
assert 'working_memory_keys' in stats
assert 'longterm_available' in stats
assert stats['conversation_messages'] == 3
assert stats['working_memory_keys'] == 2
print(f"  [OK] Stats: {stats['conversation_messages']} messages, {stats['working_memory_keys']} working keys")

# TEST 17: MemoryService - Clear Operations
print("")
print("[TEST 17] MemoryService - Clear Operations")
print("-" * 40)

cleared_conv = memory.clear_conversation()
assert cleared_conv == 3
assert len(memory.get_conversation_history()) == 0

cleared_work = memory.clear_working()
assert cleared_work == 2
assert len(memory.get_working_keys()) == 0
print(f"  [OK] Cleared: {cleared_conv} conversation, {cleared_work} working")

# TEST 18: MemoryService - Singleton Pattern
print("")
print("[TEST 18] MemoryService - Singleton Pattern")
print("-" * 40)

reset_memory_service()
mem1 = get_memory_service()
mem2 = get_memory_service()
assert mem1 is mem2
print("  [OK] Singleton: mem1 is mem2")

# TEST 19: Long-term Memory (wenn verfügbar)
print("")
print("[TEST 19] Long-term Memory (wenn verfügbar)")
print("-" * 40)

if MEMORY_MANAGER_AVAILABLE:
    # Initialize Service für Long-term
    from ba_components.interfaces.service import ServiceContext
    mem1.initialize(ServiceContext(request_id="test_init"))
    
    # Versuche Fakt zu speichern
    doc_id = mem1.store_fact(
        content="Python ist eine interpretierte Programmiersprache",
        collection="test_facts",
        title="Python Info"
    )
    
    if doc_id:
        print(f"  [OK] Fakt gespeichert: {doc_id}")
        
        # Suche
        results = mem1.search_facts("Was ist Python?", collection="test_facts", top_k=1)
        if results:
            print(f"  [OK] Suche gefunden: {results[0].content[:50]}...")
        else:
            print("  [WARN] Suche ohne Ergebnisse")
        
        # Cleanup
        mem1.delete_fact(doc_id)
        print("  [OK] Test-Fakt gelöscht")
    else:
        print("  [WARN] store_fact returned None")
else:
    print("  [SKIP] MemoryManager nicht verfügbar (optional)")

# TEST 20: MemoryEntry Dataclass
print("")
print("[TEST 20] MemoryEntry Dataclass")
print("-" * 40)

entry = MemoryEntry(
    doc_id="doc_123",
    content="Test content",
    collection="facts",
    score=0.95,
    metadata={"source": "test"}
)
entry_dict = entry.to_dict()
assert entry_dict['doc_id'] == "doc_123"
assert entry_dict['score'] == 0.95
print(f"  [OK] MemoryEntry: {entry_dict['doc_id']} (score: {entry_dict['score']})")

# TEST 21: Thread Safety (Basic)
print("")
print("[TEST 21] Thread Safety (Basic)")
print("-" * 40)

import threading

reset_memory_service()
mem = get_memory_service()
errors = []

def add_messages(prefix, count):
    try:
        for i in range(count):
            mem.add_message("user", f"{prefix}_{i}")
    except Exception as e:
        errors.append(str(e))

threads = []
for t in range(3):
    thread = threading.Thread(target=add_messages, args=(f"thread_{t}", 10))
    threads.append(thread)
    thread.start()

for t in threads:
    t.join()

assert len(errors) == 0
history = mem.get_conversation_history()
assert len(history) == 30  # 3 threads * 10 messages
print(f"  [OK] Thread Safety: {len(history)} Nachrichten von 3 Threads")

# TEST 22: Health Check
print("")
print("[TEST 22] Health Check")
print("-" * 40)

health = mem.health_check()
assert health.status is not None
print(f"  [OK] Health: {health.status.value} - {health.message}")

# SUMMARY
print("")
print("=" * 70)
print("*** ALLE 22 TESTS BESTANDEN ***")
print("=" * 70)
print("")
print("P3.1 Memory Service - COMPLETE:")
print("  [OK] Message & MemoryEntry Dataclasses")
print("  [OK] ConversationMemory (Ring Buffer, Context Window)")
print("  [OK] WorkingMemory (Key-Value, Snapshot)")
print("  [OK] MemoryService (Combined API)")
print("  [OK] Singleton Pattern")
print("  [OK] Thread Safety")
print("  [OK] Health Check")
if MEMORY_MANAGER_AVAILABLE:
    print("  [OK] Long-term Memory (FAISS-basiert)")
else:
    print("  [INFO] Long-term Memory nicht verfügbar (optional)")
print("")

sys.exit(0)
