# WP 1.6: Memory System Integration

**Date:** 2024-12-17  
**Priority:** HIGH  
**Status:** IN PROGRESS  
**Estimated:** 4-6 hours  

---

## Overview

Integrate BA Memory V2 into module system to enable:
- Persistent context across conversations
- Tool usage tracking
- Module memory (Kontakt remembers what it did!)
- Fix Kontakt hallucination (root cause solution)

---

## Prerequisites ✅

**Phase 1 Complete** (from 2025-11-30):
- ✅ Memory Foundation (`ba_memory_v2/`)
- ✅ Embeddings (MPNet, 768 dim)
- ✅ Chunking (Hybrid)
- ✅ Storage (FAISS + SQLite + Neo4j)
- ✅ Memory Manager (orchestration)
- ✅ 32/32 Tests PASSED

**Dependencies Installed:**
```bash
sentence-transformers==5.1.2
faiss-cpu==1.13.0
neo4j==6.0.3
```

---

## Implementation Phases

### Phase 2: Memory Tools (~2h)

**Goal:** Create 5 tools for module memory access

**Tools to create:**

```
E:\Building_Agent\ba_memory_v2\tools\
├── __init__.py
├── memory_store.py       # Store information
├── memory_search.py      # Semantic search
├── memory_graph_query.py # Neo4j queries (optional)
├── memory_list.py        # List collections/docs
└── memory_delete.py      # Safe deletion with audit
```

**Tool Specifications:**

#### 1. memory_store
```python
def memory_store(
    content: str,
    collection: str,
    metadata: Dict[str, Any],
    memory_manager: MemoryManager
) -> Dict[str, Any]:
    """
    Store information in memory.
    
    Args:
        content: Text to store
        collection: Collection name (e.g., 'kontakt_actions')
        metadata: Dict with context (module, tool_used, timestamp, etc.)
        memory_manager: MemoryManager instance
    
    Returns:
        {
            'success': True/False,
            'doc_id': '...',
            'message': '...'
        }
    """
```

**Example Usage:**
```python
memory_store(
    content="User asked about weather. Used Brave Search successfully. Result: 4°C in München.",
    collection="kontakt_actions",
    metadata={
        'module': 'kontakt',
        'tool_used': 'brave_search',
        'query': 'weather München',
        'success': True,
        'timestamp': '2024-12-17 23:20:00'
    }
)
```

#### 2. memory_search
```python
def memory_search(
    query: str,
    collection: str = None,
    limit: int = 10,
    metadata_filter: Dict = None,
    memory_manager: MemoryManager
) -> List[Dict]:
    """
    Search memory semantically.
    
    Args:
        query: Search query
        collection: Optional collection filter
        limit: Max results
        metadata_filter: Filter by metadata (e.g., {'tool_used': 'brave_search'})
        memory_manager: MemoryManager instance
    
    Returns:
        [
            {
                'doc_id': '...',
                'content': '...',
                'metadata': {...},
                'score': 0.95,
                'timestamp': '...'
            },
            ...
        ]
    """
```

**Example Usage:**
```python
# What did I do recently?
memory_search(
    query="recent actions",
    collection="kontakt_actions",
    limit=5
)

# Did I use Brave Search before?
memory_search(
    query="web search",
    metadata_filter={'tool_used': 'brave_search'},
    limit=10
)
```

#### 3. memory_graph_query (Optional - requires Neo4j)
```python
def memory_graph_query(
    cypher_query: str,
    parameters: Dict = None,
    memory_manager: MemoryManager
) -> List[Dict]:
    """
    Execute Neo4j Cypher query.
    
    Args:
        cypher_query: Cypher query string
        parameters: Query parameters
        memory_manager: MemoryManager instance
    
    Returns:
        Query results
    """
```

**Example Usage:**
```python
# What modules used Brave Search?
memory_graph_query(
    cypher_query="""
        MATCH (m:Module)-[:USED]->(t:Tool {name: 'Brave Search'})
        RETURN m.name as module, count(*) as usage_count
        ORDER BY usage_count DESC
    """
)
```

#### 4. memory_list
```python
def memory_list(
    list_type: str = 'collections',  # 'collections' or 'documents'
    collection: str = None,
    memory_manager: MemoryManager
) -> Dict:
    """
    List collections or documents.
    
    Args:
        list_type: What to list
        collection: If list_type='documents', which collection
        memory_manager: MemoryManager instance
    
    Returns:
        {
            'type': 'collections' or 'documents',
            'items': [...],
            'count': N
        }
    """
```

#### 5. memory_delete
```python
def memory_delete(
    doc_id: str = None,
    collection: str = None,
    confirm: bool = False,
    memory_manager: MemoryManager
) -> Dict:
    """
    Delete document(s) from memory.
    
    Args:
        doc_id: Specific document to delete
        collection: Delete entire collection (requires confirm=True)
        confirm: Safety confirmation
        memory_manager: MemoryManager instance
    
    Returns:
        {
            'success': True/False,
            'deleted_count': N,
            'message': '...'
        }
    """
```

---

### Phase 3: Module Integration (~2h)

**Goal:** Integrate Memory into Kontakt and MeisterBridge

#### Step 1: MeisterBridge Initialization
**File:** `ba_components/meister_bridge_v2.py`

```python
from ba_memory_v2.core.memory_manager import MemoryManager

class MeisterBridgeV2:
    def __init__(self, config_path=None):
        # ... existing init ...
        
        # NEW: Initialize Memory Manager
        self.memory_manager = MemoryManager()
        print("[OK] Memory Manager initialized")
        
        # Pass to modules
        self.kontakt = create_kontakt_module(
            tool_orchestrator=self.tool_orchestrator,
            memory_manager=self.memory_manager  # NEW!
        )
```

#### Step 2: Kontakt Memory Integration
**File:** `ba_components/modules/kontakt.py`

**Changes:**

1. **Add memory parameter:**
```python
class KontaktModul:
    def __init__(
        self,
        model: str = "llama3.1:8b",
        fallback_model: str = "qwen2.5:7b",
        tool_orchestrator: Optional[Any] = None,
        memory_manager: Optional[Any] = None  # NEW!
    ):
        self.memory_manager = memory_manager
        if memory_manager:
            print(f"[Kontakt] Memory: ENABLED")
```

2. **Retrieve context before execution:**
```python
def execute(self, task, context, constraints=None):
    # NEW: Retrieve recent memory
    if self.memory_manager:
        recent_actions = self._retrieve_recent_context(task)
        context['recent_memory'] = recent_actions
    
    # ... existing execution logic ...
```

3. **Store actions after execution:**
```python
def execute(self, task, context, constraints=None):
    # ... generate response ...
    
    # NEW: Store what happened
    if self.memory_manager:
        self._store_action(task, result)
    
    return result
```

4. **Helper methods:**
```python
def _retrieve_recent_context(self, task: str) -> List[Dict]:
    """
    Retrieve recent relevant context from memory.
    """
    try:
        results = self.memory_manager.search(
            query=task,
            collection="kontakt_actions",
            limit=5
        )
        
        return results
    except Exception as e:
        print(f"[Kontakt] Memory retrieval failed: {e}")
        return []

def _store_action(self, task: str, result: Dict):
    """
    Store action in memory.
    """
    try:
        content = f"Task: {task}\n"
        content += f"Success: {result['success']}\n"
        content += f"Tool Used: {result['metadata'].get('tool_used', 'None')}\n"
        content += f"Model: {result['metadata'].get('model', 'Unknown')}\n"
        
        self.memory_manager.store_document(
            content=content,
            collection="kontakt_actions",
            metadata={
                'module': 'kontakt',
                'task': task[:100],  # Truncate long tasks
                'tool_used': result['metadata'].get('tool_used'),
                'model': result['metadata'].get('model'),
                'success': result['success'],
                'timestamp': datetime.now().isoformat()
            }
        )
    except Exception as e:
        print(f"[Kontakt] Memory storage failed: {e}")
```

5. **Enhance system prompt with memory:**
```python
def _build_system_prompt(self, context, constraints, tool_result=None):
    parts = []
    
    # ... existing prompt parts ...
    
    # NEW: Add recent memory
    if context.get('recent_memory'):
        parts.append("=== DEIN GEDÄCHTNIS (letzte Aktionen) ===")
        for memory in context['recent_memory'][:3]:
            parts.append(f"- {memory['content']}")
        parts.append("")
    
    # ... rest of prompt ...
```

---

### Phase 4: Testing (~1h)

**Test Suite:** `test_wp_1_6_module_memory.py`

**Tests:**

1. **Memory Store Test:**
```python
def test_memory_store():
    """Test storing actions in memory."""
    memory = MemoryManager()
    
    doc_id = memory.store_document(
        content="Test action",
        collection="test",
        metadata={'module': 'kontakt'}
    )
    
    assert doc_id is not None
```

2. **Memory Search Test:**
```python
def test_memory_search():
    """Test searching memory."""
    memory = MemoryManager()
    
    # Store
    memory.store_document("Brave Search used", "test", {'tool': 'brave'})
    
    # Search
    results = memory.search("brave search", collection="test")
    
    assert len(results) > 0
```

3. **Kontakt Memory Integration Test:**
```python
def test_kontakt_with_memory():
    """Test Kontakt stores and retrieves from memory."""
    memory = MemoryManager()
    kontakt = create_kontakt_module(memory_manager=memory)
    
    # First message
    result1 = kontakt.execute("Wie ist das Wetter?", {})
    
    # Second message - should have memory of first
    result2 = kontakt.execute("Welche Fähigkeiten hast du?", {})
    
    # Check that second message knows about first
    assert "wetter" in result2['result'].lower() or "search" in result2['result'].lower()
```

4. **Multi-Turn Hallucination Test:**
```python
def test_no_hallucination():
    """Test that Kontakt doesn't say 'no access' after using tools."""
    memory = MemoryManager()
    orchestrator = get_tool_orchestrator()
    kontakt = create_kontakt_module(
        tool_orchestrator=orchestrator,
        memory_manager=memory
    )
    
    # Message 1: Use Brave Search
    result1 = kontakt.execute("Wie ist das Wetter in München?", {})
    assert result1['metadata']['tool_used'] == 'brave_search'
    
    # Message 2: Ask about capabilities
    result2 = kontakt.execute("Was kannst du machen?", {})
    
    # Should NOT say "kein Zugriff"
    response = result2['result'].lower()
    assert "kein zugriff" not in response
    assert "keinen zugriff" not in response
    
    # SHOULD mention web search capability
    assert "search" in response or "web" in response or "brave" in response
```

---

### Phase 5: Documentation (~30 min)

**Documents to create:**

1. **WP_1_6_SUMMARY.md** - Complete documentation
2. **MEMORY_API.md** - API reference for modules
3. **Update IMPLEMENTATION_LOG.md** - Add WP 1.6 entry

---

## Success Criteria

**WP 1.6 is complete when:**

- ✅ Memory Manager initialized in MeisterBridge
- ✅ Kontakt stores actions after execution
- ✅ Kontakt retrieves context before execution
- ✅ System prompt enhanced with recent memory
- ✅ All tests passing (including hallucination test)
- ✅ Multi-turn conversations work correctly
- ✅ No more "Ich habe keinen Zugriff" lies
- ✅ Documentation complete

---

## Expected Behavior After WP 1.6

### Scenario 1: Weather Query with Memory
```
User: "Wie wird das Wetter morgen in Mannheim?"

Kontakt:
1. Retrieves recent_memory: [] (empty, first query)
2. Detects tool needed: web_search_brave
3. Executes Brave Search
4. Stores action in memory:
   - "User asked about weather"
   - "Used Brave Search successfully"
   - tool_used: brave_search_brave
5. Responds: "Nach Informationen von wetter.com..."

Memory now contains this action! ✅
```

### Scenario 2: Follow-up Query with Memory
```
User: "Welche Fähigkeiten hast du?"

Kontakt:
1. Retrieves recent_memory:
   - "User asked about weather"
   - "Used Brave Search successfully"
2. Builds system prompt WITH memory:
   === DEIN GEDÄCHTNIS ===
   - User asked about weather
   - Used Brave Search successfully
3. Responds: "Ich kann im Web suchen (Brave Search) - 
   ich habe das gerade für deine Wetter-Frage gemacht!"

NO MORE HALLUCINATION! ✅
```

### Scenario 3: Complex Multi-Turn
```
Turn 1: "Wer ist Bundeskanzler?"
        → Brave Search → "Friedrich Merz"
        → Memory: ✅ Stored

Turn 2: "Wie ist das Wetter in Berlin?"
        → Brave Search → "5°C, bewölkt"
        → Memory: ✅ Stored

Turn 3: "Was hast du in den letzten Minuten gemacht?"
        → Retrieves memory → Lists both actions
        → "Ich habe für dich nach dem Bundeskanzler gesucht
            (Friedrich Merz) und dann nach dem Wetter in Berlin
            (5°C, bewölkt). Beide Male habe ich Brave Search genutzt."

PERFECT MEMORY! ✅
```

---

## Rollback Plan

**If Memory causes issues:**

1. **Disable Memory in MeisterBridge:**
```python
# In meister_bridge_v2.py
self.memory_manager = None  # Disable
```

2. **Kontakt works without memory:**
```python
# In kontakt.py - already handles None:
if self.memory_manager:
    # Use memory
else:
    # Work without memory (like before)
```

3. **Remove Memory init:**
```bash
git checkout ba_components/meister_bridge_v2.py
git checkout ba_components/modules/kontakt.py
```

---

## Timeline

**Phase 2: Memory Tools** - 2 hours
**Phase 3: Module Integration** - 2 hours
**Phase 4: Testing** - 1 hour
**Phase 5: Documentation** - 30 minutes

**Total:** ~5.5 hours (within estimate!)

---

## Next Session Start

```bash
# 1. Check Memory Foundation
E:\Building_Agent\run_test_wp_1_6_foundation.bat

# 2. If OK, start Phase 2
# Create memory tools...

# 3. Integrate in modules
# Modify meister_bridge_v2.py & kontakt.py...

# 4. Test
# Run multi-turn conversation tests...

# 5. Celebrate! 🎉
# Kontakt finally has REAL memory!
```

---

**Status:** READY TO START  
**Foundation:** ✅ TESTED & WORKING  
**Next:** Build Memory Tools (Phase 2)
