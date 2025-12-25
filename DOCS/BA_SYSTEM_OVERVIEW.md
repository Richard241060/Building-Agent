# BA (Building Agent) - System Overview

**Date:** 2024-12-18  
**Purpose:** Complete documentation of BA architecture and functionality  
**Audience:** Next Claude instance / Developer  

---

## 🎯 What is BA?

**Building Agent (BA)** is Richard's AI assistant system designed for:
- Conversational AI interactions
- Feature building and code generation
- Tool integration (Web Search, File Operations, Memory)
- Multi-model orchestration (Ollama, Groq, Claude)
- Project continuity and knowledge management

**Core Philosophy:** "Not fast, but planned and stable"

---

## 🏗️ Architecture Overview

### Three-Layer Stack

```
┌─────────────────────────────────────────────┐
│  USER INTERFACE (Gradio)                    │
│  ba1_0_v3_with_tools.py                     │
└─────────────────────────────────────────────┘
                    ↓
┌─────────────────────────────────────────────┐
│  ORCHESTRATION LAYER                        │
│  - MeisterBridge V2                         │
│  - Module System (Kontakt, Coder, etc.)    │
│  - Tool Orchestrator                        │
│  - AI Router (Hybrid Engine)                │
└─────────────────────────────────────────────┘
                    ↓
┌─────────────────────────────────────────────┐
│  FOUNDATION LAYER                           │
│  - Memory V2 (WP 1.6)                      │
│  - Tools (Brave Search, Windows-MCP)       │
│  - Models (Ollama, Groq, Claude)           │
│  - Storage (SQLite, FAISS, Neo4j)          │
└─────────────────────────────────────────────┘
```

---

## 📂 Directory Structure

```
E:\Building_Agent\
├── ba1_0_v3_with_tools.py          # Main GUI application
├── START_BA_313.bat                # Startup script
├── .env                            # API keys & config
│
├── ba_components/                  # Core Components (WP 1.0-1.6)
│   ├── meister_bridge_v2.py       # Orchestrator Bridge
│   ├── decision/                   # Routing Engine
│   │   ├── hybrid_engine.py       # Rule + LLM Oracle
│   │   ├── rule_engine.py         # Pattern-based routing
│   │   └── llm_oracle.py          # LLM-based decisions
│   ├── modules/                    # Specialized Modules
│   │   ├── kontakt.py             # Conversational module (WP 1.3)
│   │   ├── coder.py               # Code generation
│   │   └── analyzer.py            # Analysis tasks
│   ├── tools/                      # Tool Orchestrator (WP 1.4)
│   │   └── tool_orchestrator.py
│   └── interfaces/                 # Abstract interfaces
│
├── ba_memory_v2/                   # Memory System (WP 1.6)
│   ├── core/
│   │   ├── config.py              # Configuration
│   │   └── memory_manager.py      # Main manager
│   ├── tools/                      # Memory Tools
│   │   ├── memory_store.py
│   │   ├── memory_search.py
│   │   ├── memory_list.py
│   │   ├── memory_delete.py
│   │   └── memory_graph_query.py
│   ├── embeddings/                 # MPNet 768-dim
│   ├── chunking/                   # Hybrid chunker
│   └── storage/                    # FAISS + SQLite + Neo4j
│
├── features/                       # Feature Tools
│   ├── web_search_system/         # Brave Search (WP 1.4)
│   ├── ai_orchestrator/           # Multi-model routing
│   └── meister_poc/               # Meister system
│
├── plugins/                        # Plugin System
│   └── demo_plugin/
│
├── DOCS/                          # Documentation
│   ├── WP_1_3_SUMMARY.md         # Kontakt Integration
│   ├── WP_1_4_SUMMARY.md         # Tool System
│   └── WP_1_6_SUMMARY.md         # Memory Integration
│
├── tests/                         # Test Suites
│   ├── test_wp_1_6_integration.py
│   └── run_test_wp_1_6_integration.bat
│
└── IMPLEMENTATION_LOG.md          # Complete history
```

---

## 🧩 Key Components

### 1. MeisterBridge V2 (Orchestrator)

**File:** `ba_components/meister_bridge_v2.py`

**Purpose:** Central orchestration layer connecting all modules

**Responsibilities:**
- Module initialization (Kontakt, Coder, Analyzer)
- Tool orchestrator setup
- Memory manager initialization
- Decision engine (hybrid routing)
- Context management

**Status:** ✅ PRODUCTION READY

---

### 2. Kontakt Module (WP 1.3 + 1.6)

**File:** `ba_components/modules/kontakt.py`

**Purpose:** Primary conversational interface

**Capabilities:**
- Natural dialogue in German
- Tool detection and usage
- Web search (Brave API)
- File operations (Windows-MCP)
- Memory integration (stores actions, retrieves context)

**Key Features (WP 1.6):**
- `_check_and_use_tools()` - Detects tool needs
- `_retrieve_recent_context()` - Loads from memory
- `_store_action()` - Saves to memory
- System prompt includes recent memory

**Models:**
- Primary: llama3.1:8b (Ollama)
- Fallback: qwen2.5:7b (Ollama)

**Status:** ✅ PRODUCTION READY with Memory

---

### 3. Tool Orchestrator (WP 1.4)

**File:** `ba_components/tools/tool_orchestrator.py`

**Purpose:** Manages tool selection and execution

**Available Tools:**
1. **web_search_brave** - Brave Search API
2. **Windows-MCP Tools** - 11 tools for Windows operations:
   - App-Tool (launch, resize, switch)
   - Powershell-Tool (execute commands)
   - State-Tool (desktop state)
   - Click-Tool (UI interactions)
   - Type-Tool (keyboard input)
   - Scroll-Tool (navigation)
   - Drag-Tool (drag & drop)
   - Move-Tool (cursor movement)
   - Shortcut-Tool (keyboard shortcuts)
   - Wait-Tool (delays)
   - Scrape-Tool (web scraping)

**Tool Registry:** `tool_registry.yaml`

**Status:** ✅ PRODUCTION READY

---

### 4. Memory System V2 (WP 1.6)

**Location:** `ba_memory_v2/`

**Purpose:** Persistent context across conversations

**Architecture:**
- **Embeddings:** MPNet (768-dim)
- **Chunking:** Hybrid (500 tokens, 50 overlap)
- **Storage:** 
  - FAISS (vector search)
  - SQLite (metadata)
  - Neo4j (graph, optional)

**Tools for Modules:**
```python
from ba_memory_v2.tools import (
    memory_store,    # Store information
    memory_search,   # Semantic search
    memory_list,     # List collections
    memory_delete,   # Safe deletion
    memory_graph_query  # Neo4j queries
)
```

**Collections:**
- `kontakt_actions` - Kontakt module actions
- `coder_sessions` - Coder module sessions (future)
- `test` - Test documents

**Storage Location:** `E:\Building_Agent\ba_memory_v2\data\`
- memory.faiss - Vector index
- memory.db - SQLite metadata

**Status:** ✅ PRODUCTION READY

**Critical Achievement:** Solves hallucination where Kontakt claims "no access" after using tools!

---

### 5. Decision Engine (Hybrid)

**File:** `ba_components/decision/hybrid_engine.py`

**Purpose:** Intelligent routing between modules

**Strategy:**
```
80% - Rule Engine (fast, deterministic)
20% - LLM Oracle (intelligent, adaptive)
```

**Process:**
1. Try rule engine first
2. If confidence >= 0.7 → use rule
3. If confidence < 0.7 → consult LLM Oracle
4. Fallback to rule if Oracle fails

**Configuration:** `meister_config.yaml`

**Status:** ✅ IMPLEMENTED

---

### 6. AI Orchestrator (Multi-Model)

**Location:** `features/ai_orchestrator/`

**Purpose:** Cost-optimized multi-model routing

**Tiers:**
- **Tier 0:** Pattern matching (instant, free)
- **Tier 1:** Groq (fast, cheap)
- **Tier 2:** Claude Haiku (moderate)
- **Tier 3:** Claude Sonnet (expensive)

**Performance:** 95%+ requests stay local/cheap

**Status:** ✅ IMPLEMENTED

---

## 🔧 Configuration Files

### .env (API Keys)
```bash
# Ollama (Local)
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=qwen2.5:7b

# Groq API (Fast Cloud)
GROQ_API_KEY=GROQ_API_KEY_REMOVED

# Anthropic API (Premium)
ANTHROPIC_API_KEY=ANTHROPIC_API_KEY_REMOVED_exi8Bq_0l3ERcY-ViMCLLG28fj2kyw-g4eX5gAA

# Brave Search API
BRAVE_API_KEY=BSA7b8Kv7HgMpfAaq-hx4wRxbwZe9hm
```

### meister_config.yaml
```yaml
llm_consultation:
  enabled: true
  threshold: 0.7
  model: phi3:mini

routing_rules:
  - pattern: "kontakt|chat|gespräch"
    module: contact
    confidence: 0.9
  # ... more rules
```

### tool_registry.yaml
```yaml
tools:
  - id: web_search_brave
    name: Brave Search
    enabled: true
  - id: windows_mcp
    name: Windows MCP Tools
    enabled: true
```

---

## 🚀 Startup Sequence

### 1. Start BA
```cmd
E:\Building_Agent\START_BA_313.bat
```

### 2. Initialization Order
```
1. Load .env variables
2. Initialize Ollama client
3. Load MeisterBridge V2
   ├─ Initialize MemoryManager
   ├─ Initialize ToolOrchestrator
   ├─ Initialize Decision Engine
   ├─ Load Modules (Kontakt, Coder, Analyzer)
   └─ Pass memory_manager to modules
4. Start Gradio UI on http://localhost:7860
5. Plugin system (if enabled)
6. Ready for interaction!
```

### 3. Expected Terminal Output
```
======================================================================
STARTING BA1.0 V3 WITH MEMORY/RAG SYSTEM (PYTHON 3.13)
======================================================================

[ModulRegistry] Loaded 5 modules
INFO:ba_memory_v2.core.memory_manager:Initializing Memory Manager...
INFO:ba_memory_v2.embeddings.mpnet_embedder:Initializing MPNet embedder on device: cpu
INFO:sentence_transformers.SentenceTransformer:Load pretrained SentenceTransformer: sentence-transformers/all-mpnet-base-v2
INFO:ba_memory_v2.embeddings.mpnet_embedder:Model loaded successfully. Embedding dimensions: 768
INFO:ba_memory_v2.chunking.hybrid_chunker:Initialized HybridChunker (size=500, overlap=50)
INFO:ba_memory_v2.storage.faiss_store:Initialized FAISS store with 768 dimensions
INFO:ba_memory_v2.storage.sqlite_store:Initialized SQLite store at E:\Building_Agent\ba_memory_v2\data\memory.db
INFO:ba_memory_v2.core.memory_manager:Neo4j connection successful
INFO:ba_memory_v2.core.memory_manager:Memory Manager initialized successfully
[OK] Memory Manager initialized
[Kontakt] Initialized with model: llama3.1:8b
[Kontakt] Tool orchestrator: ENABLED
[Kontakt] Memory: ENABLED
[OK] MeisterBridge v2 connected

Running on local URL: http://127.0.0.1:7860
```

---

## 📊 Message Flow

### Normal Chat (without tools)
```
User: "Hallo!"
  ↓
GUI (ba1_0_v3_with_tools.py)
  ↓
MeisterBridge.process()
  ↓
Decision Engine (Hybrid)
  ↓
Kontakt.execute()
  ├─ Memory.retrieve()  # Load context
  ├─ Ollama (llama3.1:8b)
  └─ Memory.store()     # Save action
  ↓
Response: "Hallo! Wie kann ich helfen?"
```

### Chat with Tools
```
User: "Wie ist das Wetter in München?"
  ↓
GUI
  ↓
MeisterBridge.process()
  ↓
Decision Engine
  ↓
Kontakt.execute()
  ├─ Memory.retrieve()      # Load past actions
  ├─ Detects tool need (web search)
  ├─ ToolOrchestrator.execute()
  │   └─ Brave Search API
  ├─ Ollama response with tool result
  └─ Memory.store()         # Save: "Used Brave Search"
  ↓
Response: "Nach Brave Search: 4°C, bewölkt"
```

### Follow-up (Memory-Aware)
```
User: "Was kannst du machen?"
  ↓
GUI
  ↓
MeisterBridge.process()
  ↓
Kontakt.execute()
  ├─ Memory.retrieve()
  │   └─ Finds: "Used Brave Search for weather"
  ├─ System prompt enhanced with memory
  ├─ Ollama response
  └─ Memory.store()
  ↓
Response: "Ich kann Web-Suche (Brave) - 
           habe das gerade für Wetter genutzt!"

NO HALLUCINATION! ✅
```

---

## 🐛 Known Issues

### CRITICAL: Orchestration Bug (Found 2024-12-18)

**Location:** `ba1_0_v3_with_tools.py` line ~1600

**Problem:** GUI bypasses MeisterBridge/Kontakt and routes ALL tool queries to Claude API

**Current Code:**
```python
def _needs_tools(self, message: str) -> bool:
    return True  # Always route to Claude API
```

**Impact:**
- MeisterBridge/Kontakt never used for tools
- Memory system not utilized
- Expensive Claude API calls instead of local execution
- Keywords in Kontakt (ordner, liste, etc.) never checked

**Status:** 🔴 CRITICAL - FIXED but NOT TESTED

**Fix Applied:**
```python
def _needs_tools(self, message: str) -> bool:
    return False  # Let MeisterBridge/Kontakt handle ALL queries!
```

**Next Step:** Test with cache cleared!

**Additional Issue:** MeisterBridge not integrated in ba1_0_v3_with_tools.py chat flow
- Only used for @meister commands
- Normal chat goes: GUI → Orchestrator → Ollama (no MeisterBridge!)
- **Requires:** Separate work package to integrate MeisterBridge into main chat flow

---

## 🧪 Testing

### Test Suites

**WP 1.6 Integration Tests:**
```cmd
E:\Building_Agent\run_test_wp_1_6_integration.bat
```

**Expected:** 6/6 tests PASSED
- Imports
- Memory Manager
- MeisterBridge Memory
- Kontakt Store
- Kontakt Retrieve
- No Hallucination (CRITICAL!)

**Status:** ✅ ALL PASSED (2024-12-18)

### Live Testing

**Test Sequence:**
```
1. "Wie ist das Wetter in München?"
   → Should use tool (Brave/Windows-MCP)
   → Store in memory

2. "Welche Fähigkeiten hast du?"
   → Should reference memory
   → NO "Ich habe keinen Zugriff" hallucination!

3. "Was hast du gerade gemacht?"
   → Should list recent actions from memory
```

**Test Guide:** `DOCS/WP_1_6_TEST_GUIDE.md`

---

## 📚 Important Documentation

### Work Packages (Completed)
- **WP 1.3:** Kontakt Module Integration
- **WP 1.4:** Tool System (Brave Search, Windows-MCP)
- **WP 1.6:** Memory System Integration

### Summary Documents
- `DOCS/WP_1_3_SUMMARY.md` - Kontakt details
- `DOCS/WP_1_4_SUMMARY.md` - Tool system
- `DOCS/WP_1_6_SUMMARY.md` - Memory system (COMPLETE)
- `DOCS/WP_1_6_TEST_GUIDE.md` - Testing guide

### Implementation Log
- `IMPLEMENTATION_LOG.md` - Complete development history

### Transcripts (Recent Sessions)
- `/mnt/transcripts/2025-12-17-22-52-43-wp16-memory-system-integration.txt`
- `/mnt/transcripts/2025-12-17-22-30-46-kontakt-hallucination-hotfix.txt`
- Previous sessions in journal.txt

---

## 🔮 Future Work

### Pending Work Packages
- **WP 1.4 Phase 2B:** Windows-MCP Tools integration (~3h)
- **WP 1.5:** Specialized Modules (~6h)
- **WP 1.7:** Memory for other modules (Coder, Analyzer)
- **WP 1.8:** Memory analytics (Neo4j graphs)
- **WP 2.0:** Universal memory system

### Architectural Improvements
- Integrate MeisterBridge into main chat flow (currently only @meister)
- Shared helper functions for memory (DRY principle)
- Cross-module memory queries
- Tool usage analytics

---

## 🚨 Important Notes

### For Next Claude Instance

1. **ALWAYS check transcripts first:**
   - `/mnt/transcripts/` directory
   - `journal.txt` for catalog

2. **Read WP summaries before coding:**
   - DOCS/WP_*_SUMMARY.md files
   - Contain critical context and decisions

3. **Test after changes:**
   - Clear Python cache: `clear_python_cache.bat`
   - Run integration tests
   - Live test in GUI

4. **Memory system is CRITICAL:**
   - Kontakt depends on it
   - Don't break memory_manager initialization!
   - Storage in ba_memory_v2/data/

5. **Philosophy:**
   - "Not fast, but planned and stable"
   - Systematic work packages
   - Comprehensive testing
   - No quick fixes without understanding root cause

---

## 💡 Quick Commands

```bash
# Start BA
E:\Building_Agent\START_BA_313.bat

# Clear Python cache
E:\Building_Agent\clear_python_cache.bat

# Run WP 1.6 tests
E:\Building_Agent\run_test_wp_1_6_integration.bat

# Check Memory status
python -c "from ba_memory_v2.core.memory_manager import MemoryManager; m = MemoryManager(); print(m.health_check())"

# List collections
python -c "from ba_memory_v2.core.memory_manager import MemoryManager; m = MemoryManager(); print(m.get_collections())"
```

---

**Version:** 1.0  
**Last Updated:** 2024-12-18  
**Status:** Complete system overview for handover
