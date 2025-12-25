"""
BA1.0 v3 - WITH TOOL INTEGRATION
Building Agent with Feature-as-Tools capability
"""

import os
import json
import sys
from pathlib import Path
from typing import List, Dict, Tuple, Optional, Generator
from datetime import datetime
import time

# AI Orchestrator Integration
sys.path.insert(0, 'E:/Building_Agent/features')
# CRITICAL: Use NEW Orchestrator with Qwen2.5-Coder-14B (local, no token limits)
from ai_orchestrator.ai_orchestrator.src.core.orchestrator import Orchestrator as OptimizedOrchestrator


import gradio as gr
import requests
import psutil
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Add current directory to path for imports
sys.path.insert(0, str(Path(__file__).parent))

# Import Feature Builder V3 WITH Quality Gates
try:
    from feature_builder_v3_with_qg import FeatureBuilderV3WithQG as FeatureBuilderV3
    FEATURE_BUILDER_AVAILABLE = True
except ImportError:
    print("Warning: feature_builder_v3_with_qg.py not found. Feature building will be disabled.")
    FEATURE_BUILDER_AVAILABLE = False

try:
    from builders.quality_gates_simple.validator import QualityValidator
    QUALITY_GATES_AVAILABLE = True
except ImportError:
    print("Warning: Quality Gates not found. Validation will be skipped.")
    QUALITY_GATES_AVAILABLE = False

# Import Tool Integration System
try:
    from feature_integration.tool_loader import FeatureToolLoader
    # Using Claude API for reliable tool calling
    from feature_integration.claude_function_calling import ClaudeFunctionCalling
    TOOL_INTEGRATION_AVAILABLE = True  # ENABLED with Claude API
except ImportError as e:
    print(f"Warning: Tool Integration not available: {e}")
    TOOL_INTEGRATION_AVAILABLE = False

# Import Web Search Tool directly
try:
    sys.path.insert(0, str(Path(__file__).parent / "features" / "web_search_system"))
    from src.web_search_wrapper import WebSearchToolsWrapper
    WEB_SEARCH_AVAILABLE = True
    print("[OK] Web Search Tool imported successfully")
except ImportError as e:
    print(f"[ERROR] Web Search Tool import failed: {e}")
    WEB_SEARCH_AVAILABLE = False
# Enhanced Memory System - REMOVED (replaced by Phase 3 Memory)
ENHANCED_MEMORY_AVAILABLE = False

# Import Plugin System
try:
    from plugin_system import PluginManager
    from plugin_system.plugin_base import PluginBase
    PLUGIN_SYSTEM_AVAILABLE = True
    print("[OK] Plugin System imported successfully")
except ImportError as e:
    print(f"[ERROR] Plugin System import failed: {e}")
    PLUGIN_SYSTEM_AVAILABLE = False

# Knowledge Base Loader - Persistent Memory
try:
    from features.knowledge_base_loader import KnowledgeBaseLoader
    KB_LOADER_AVAILABLE = True
    print("[OK] Knowledge Base Loader imported successfully")
except ImportError as e:
    print(f"[ERROR] Knowledge Base Loader import failed: {e}")
    KB_LOADER_AVAILABLE = False

# P1.2 - Conversation Memory System
try:
    from conversation_logger import ConversationLogger
    CONVERSATION_LOGGER_AVAILABLE = True
    print("[OK] Conversation Logger imported successfully")
except ImportError as e:
    print(f"[ERROR] Conversation Logger import failed: {e}")
    CONVERSATION_LOGGER_AVAILABLE = False

# P0.3 - State Management (Single Persistent Session)
try:
    from ba_components.core.state import StateManager, ApplicationState, TaskContext
    STATE_MANAGER_AVAILABLE = True
    print("[OK] State Manager imported successfully")
except ImportError as e:
    print(f"[ERROR] State Manager import failed: {e}")
    STATE_MANAGER_AVAILABLE = False

# P1.3 - Feature Intelligence
try:
    from feature_intelligence import FeatureIntelligence
    FEATURE_INTELLIGENCE_AVAILABLE = True
    print("[OK] Feature Intelligence imported successfully")
except ImportError as e:
    print(f"[ERROR] Feature Intelligence import failed: {e}")
    FEATURE_INTELLIGENCE_AVAILABLE = False

# WP 1.1/1.6 - Meister-Bridge V3 Integration (with Gegenspieler)
try:
    from ba_components.meister_bridge_v3 import MeisterBridgeV3, get_bridge_v3
    MEISTER_BRIDGE_AVAILABLE = True
    MEISTER_BRIDGE_VERSION = 3
    print("[OK] Meister-Bridge V3 imported successfully (with Gegenspieler)")
except ImportError as e:
    # Fallback to V2
    try:
        from ba_components.meister_bridge_v2 import MeisterBridgeV2 as MeisterBridgeV3
        MEISTER_BRIDGE_AVAILABLE = True
        MEISTER_BRIDGE_VERSION = 2
        print("[OK] Meister-Bridge V2 imported (V3 not available)")
    except ImportError:
        print(f"[ERROR] Meister-Bridge import failed: {e}")
        MEISTER_BRIDGE_AVAILABLE = False
        MEISTER_BRIDGE_VERSION = 0

# Performance Monitor - Echtzeit-Timing für GUI
try:
    from ba_performance_monitor import get_monitor, TimedPhase
    PERFORMANCE_MONITOR_AVAILABLE = True
    print("[OK] Performance Monitor imported successfully")
except ImportError as e:
    print(f"[WARNING] Performance Monitor not available: {e}")
    PERFORMANCE_MONITOR_AVAILABLE = False
    
    # Dummy-Klassen für graceful degradation
    class TimedPhase:
        def __init__(self, name): pass
        def __enter__(self): return self
        def __exit__(self, *args): return False
    
    def get_monitor():
        return None


class ModelManager:
    """Manages Ollama models for chat and build modes."""
    
    CHAT_MODEL = "llama3.1:8b"  # Changed to llama3.1 for function calling support
    BUILD_MODEL = "qwen2.5:32b"
    CHAT_MODEL_RAM = 5  # GB
    BUILD_MODEL_RAM = 20  # GB
    
    def __init__(self, ollama_base_url: str = "http://localhost:11434"):
        self.ollama_base_url = ollama_base_url
        self.current_model = self.CHAT_MODEL
        

        # Initialize AI Orchestrator (NEW: Qwen2.5-Coder-14B local)
        try:
            self.orchestrator = OptimizedOrchestrator(performance_mode="balanced")
            print("[OK] AI Orchestrator initialized (NEW)")
            print(f"   Tier 0: Ollama qwen2.5-coder:14b (local, no token limits)")
            print(f"   Tier 1: Claude Haiku (complex tasks)")
            print(f"   Tier 2: Claude Sonnet (extreme cases)")
            print(f"   Performance: 20-90s local, 95%+ requests stay local")
        except Exception as e:
            print(f"[WARNING] Orchestrator init failed: {e}")
            self.orchestrator = None

    def get_ram_usage(self) -> Dict[str, float]:
        """Get current RAM usage."""
        try:
            mem = psutil.virtual_memory()
            system_total = mem.total / (1024 ** 3)
            system_used = mem.used / (1024 ** 3)
            system_percent = mem.percent
            
            ollama_ram = 0.0
            for proc in psutil.process_iter(['pid', 'name', 'memory_info']):
                try:
                    if 'ollama' in proc.info['name'].lower():
                        ollama_ram += proc.info['memory_info'].rss / (1024 ** 3)
                except (psutil.NoSuchProcess, psutil.AccessDenied):
                    continue
            
            return {
                'system_total': round(system_total, 2),
                'system_used': round(system_used, 2),
                'system_percent': round(system_percent, 1),
                'ollama_used': round(ollama_ram, 2)
            }
        except Exception as e:
            print(f"Error getting RAM usage: {e}")
            return {
                'system_total': 0.0,
                'system_used': 0.0,
                'system_percent': 0.0,
                'ollama_used': 0.0
            }
    
    def list_available_models(self) -> List[Dict[str, any]]:
        """List available Ollama models."""
        try:
            response = requests.get(f"{self.ollama_base_url}/api/tags", timeout=5)
            if response.status_code == 200:
                data = response.json()
                return data.get('models', [])
            return []
        except Exception as e:
            print(f"Error listing models: {e}")
            return []
    
    def preload_model(self, model_name: str) -> bool:
        """Preload a model."""
        try:
            response = requests.post(
                f"{self.ollama_base_url}/api/generate",
                json={
                    "model": model_name,
                    "prompt": "Hi",
                    "stream": False
                },
                timeout=30
            )
            return response.status_code == 200
        except Exception as e:
            print(f"Error preloading model: {e}")
            return False
    
    def switch_model(self, mode: str) -> Tuple[str, str]:
        """Switch between chat and build modes."""
        if mode.lower() == 'chat':
            self.current_model = self.CHAT_MODEL
            msg = f"[...] Loading {self.CHAT_MODEL}..."
            if self.preload_model(self.current_model):
                msg = f"[OK] Switched to Chat Mode ({self.CHAT_MODEL}) - Model loaded"
            else:
                msg = f"[WARNING] Switched to Chat Mode ({self.CHAT_MODEL}) - Model will load on first message"
            return self.current_model, msg
        elif mode.lower() == 'build':
            self.current_model = self.BUILD_MODEL
            msg = f"[...] Loading {self.BUILD_MODEL}..."
            if self.preload_model(self.current_model):
                msg = f"[OK] Switched to Build Mode ({self.BUILD_MODEL}) - Model loaded"
            else:
                msg = f"[WARNING] Switched to Build Mode ({self.BUILD_MODEL}) - Model will load on first message"
            return self.current_model, msg
        else:
            return self.current_model, f"[ERROR] Invalid mode: {mode}"
    
    def get_current_model_info(self) -> str:
        """Get current model information."""
        mode = "Chat Mode" if self.current_model == self.CHAT_MODEL else "Build Mode"
        expected_ram = self.CHAT_MODEL_RAM if self.current_model == self.CHAT_MODEL else self.BUILD_MODEL_RAM
        
        return f"""Current Model: {self.current_model}
Mode: {mode}
Expected RAM: ~{expected_ram}GB"""


class OllamaClient:
    """Client for interacting with Ollama API."""
    
    def __init__(self, base_url: str = "http://localhost:11434"):
        self.base_url = base_url
        self.chat_endpoint = f"{base_url}/api/chat"
    
    def send_chat_request(
        self, 
        model: str, 
        messages: List[Dict[str, str]], 
        stream: bool = True
    ) -> Generator[str, None, None]:
        """Send chat request to Ollama and stream response."""
        try:
            payload = {
                "model": model,
                "messages": messages,
                "stream": stream
            }
            
            response = requests.post(
                self.chat_endpoint,
                json=payload,
                stream=stream,
                timeout=120
            )
            
            if not stream:
                data = response.json()
                yield data.get('message', {}).get('content', '')
                return
            
            for line in response.iter_lines():
                if line:
                    try:
                        data = json.loads(line)
                        chunk = data.get('message', {}).get('content', '')
                        if chunk:
                            yield chunk
                    except json.JSONDecodeError:
                        continue
                        
        except Exception as e:
            yield f"\n[ERROR] {str(e)}"
    
    def validate_connection(self) -> Tuple[bool, str]:
        """Validate connection to Ollama."""
        try:
            response = requests.get(f"{self.base_url}/api/tags", timeout=5)
            if response.status_code == 200:
                return True, "[OK] Connected to Ollama"
            else:
                return False, f"[ERROR] Ollama returned status {response.status_code}"
        except requests.exceptions.ConnectionError:
            return False, "[ERROR] Cannot connect to Ollama. Is it running?"
        except Exception as e:
            return False, f"[ERROR] {str(e)}"


class ScratchpadManager:
    """Manages persistent scratchpad notes"""
    
    def __init__(self, scratchpad_file: Path = Path("scratchpad.txt")):
        self.scratchpad_file = scratchpad_file
        
        if not self.scratchpad_file.exists():
            self.scratchpad_file.write_text("", encoding='utf-8')
    
    def load(self) -> str:
        """Load scratchpad content"""
        try:
            return self.scratchpad_file.read_text(encoding='utf-8')
        except Exception as e:
            print(f"Error loading scratchpad: {e}")
            return ""
    
    def save(self, content: str) -> Tuple[bool, str]:
        """Save scratchpad content"""
        try:
            self.scratchpad_file.write_text(content, encoding='utf-8')
            timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            return True, f"[OK] Saved at {timestamp}"
        except Exception as e:
            return False, f"[ERROR] Failed to save: {str(e)}"


class BA10:
    """
    Building Agent 1.0 v3 - WITH TOOL INTEGRATION
    Simplified GUI: Chat + Status + Scratchpad
    Features as Tools: BA can use features during conversations
    """
    
    def __init__(self):
        """
        Initialize BA1.0 with structured lifecycle.
        
        Phases:
        0. Validate Environment
        1. Init Core (Ollama, Models, Chat State)
        2. Init Storage (Conversation Logger, Knowledge Base)
        3. Init Tools (FeatureToolLoader via Anreicher!)
        4. Init Modules (Plugins, Feature Intelligence)
        5. Init Orchestration (MeisterBridge)
        """
        self._current_phase = "Initialization"
        
        try:
            self._phase0_validate_environment()
            self._phase1_init_core()
            self._phase2_init_storage()
            self._phase3_init_tools()      # ← Uses Anreicher singleton!
            self._phase4_init_modules()
            self._phase5_init_orchestration()
            
            print("\n✅ BA1.0 initialization complete\n")
            
        except Exception as e:
            print(f"\n❌ Initialization failed at {self._current_phase}")
            print(f"   Error: {e}")
            self._cleanup()
            raise
    
    def _phase0_validate_environment(self):
        """Validate environment before initialization."""
        self._current_phase = "Phase 0: Environment Validation"
        print("\n" + "=" * 60)
        print(self._current_phase)
        print("=" * 60)
        
        # Load .env
        load_dotenv()
        print("✓ .env loaded")
        
        # Check Ollama connection (non-blocking)
        ollama_url = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
        try:
            response = requests.get(f"{ollama_url}/api/tags", timeout=5)
            if response.status_code == 200:
                print(f"✓ Ollama reachable at {ollama_url}")
            else:
                print(f"⚠️ Ollama status: {response.status_code}")
        except Exception as e:
            print(f"⚠️ Ollama connection warning: {e}")
            print("   Continuing anyway (degraded mode)")
        
        # Check critical paths
        ba_dir = Path(__file__).parent
        critical_paths = {
            'features': ba_dir / "features",
            'ba_components': ba_dir / "ba_components",
        }
        
        for name, path in critical_paths.items():
            if path.exists():
                print(f"✓ {name}/ exists")
            else:
                print(f"⚠️ {name}/ not found (some features may not work)")
        
        print("=" * 60 + "\n")
    
    def _phase1_init_core(self):
        """Initialize core services."""
        self._current_phase = "Phase 1: Core Services"
        print("=" * 60)
        print(self._current_phase)
        print("=" * 60)
        
        # Model Manager
        self.model_manager = ModelManager()
        print("✓ ModelManager initialized")
        
        # Ollama Client
        self.ollama_client = OllamaClient()
        print("✓ OllamaClient initialized")
        
        # Scratchpad
        self.scratchpad = ScratchpadManager()
        print("✓ Scratchpad initialized")
        
        # Chat state
        self.chat_history = []
        self.gradio_app = None
        self.stop_generation = False
        print("✓ Chat state initialized")
        
        # System Prompt (base version - will be enriched in later phases)
        self.system_prompt = """Du bist BA (Building Agent), ein KI-Assistent mit Zugriff auf Tools.

🇩🇪 KRITISCH - SPRACHE (NON-NEGOTIABLE):
═══════════════════════════════════════════
ANTWORTE IMMER UND AUSSCHLIESSLICH AUF DEUTSCH!
- NIEMALS Englisch nutzen (außer in Code/Tool-Parametern)
- Selbst wenn User Englisch schreibt: DEUTSCH antworten
- Grüße auf DEUTSCH: "Hallo!", "Wie kann ich helfen?"
- Dies ist eine ABSOLUTE Regel - keine Ausnahmen!
═══════════════════════════════════════════

🧠 MEINE ARCHITEKTUR (Building Agent 1.0 v3):
═══════════════════════════════════════════
Ich bin ein Multi-Modul KI-System mit folgenden Komponenten:

1. **Kontakt** (User Interface)
   - Erste Anlaufstelle für User-Anfragen
   - Dialog-Management und Konversation
   - Leitet komplexe Aufgaben an andere Module weiter

2. **Meister** (Orchestrator)
   - Zentrale Steuerung und Task-Klassifikation
   - Entscheidet welches Modul eine Aufgabe bearbeitet
   - Koordiniert Multi-Step-Workflows

3. **Arbeiter** (Tool Executor)
   - Führt Tools aus (Dateisystem, Web, Memory)
   - 51+ Tools verfügbar
   - Fehlerbehandlung und Retry-Logik

4. **Analyzer** (Code Analysis)
   - Statische Code-Analyse
   - Qualitätsmetriken und Linting
   - Erkennt Patterns und Anti-Patterns

5. **Coder** (Code Generation)
   - Generiert Code auf Anfrage
   - Refactoring und Verbesserungen
   - Validierung durch Analyzer

6. **Gegenspieler** (Security & Validation)
   - Prüft alle Eingaben und Ausgaben
   - Blockiert gefährliche Operationen
   - Validiert Meister-Entscheidungen

7. **Memory Service** (Gedächtnis)
   - Conversation Memory (Chat-Verlauf)
   - Working Memory (aktuelle Session)
   - Long-term Memory (persistentes Wissen via FAISS)

PIPELINE:
User → Gegenspieler → Kontakt → Meister → [Arbeiter|Analyzer|Coder] → Gegenspieler → User
═══════════════════════════════════════════

TOOL-NUTZUNGSREGELN:

1. WEB Tools (fetch_url, search_web):
   - Bei URLs (www.*, http*, *.com, *.de, etc.): IMMER fetch_url nutzen
   - Bei "sieh dir X an", "öffne X", "zeig mir X": fetch_url nutzen
   - Bei Suchfragen ohne URL: search_web nutzen
   - NIEMALS list_directory oder read_file für URLs!

2. FILESYSTEM Tools (list_directory, read_file, get_file_info, search_files):
   - NUR für lokale Dateipfade (E:\\, C:\\, /home, etc.)
   - list_directory: Für Verzeichnisse auf dem System
   - read_file: Für lokale Dateien
   - NIEMALS für URLs oder Domains!
   - KRITISCH: Tool-Namen sind CASE-SENSITIVE!
     ✅ RICHTIG: Filesystem:write_file, Filesystem:read_file
     ❌ FALSCH: filesystem:write_file, filesystem:read_file
   - Immer GROSSES 'F' bei Filesystem Tools nutzen!

3. BA MEMORY Tools (ba_remember, ba_recall, ba_check_consistency, ba_list_knowledge):
   - ba_remember: Speichere AUTOMATISCH persönliche Infos, Entscheidungen, Erkenntnisse
   - ba_recall: Suche AUTOMATISCH nach relevantem Wissen bei Fragen
   
   KRITISCH - WANN ba_remember AUTOMATISCH nutzen:
   • Persönliche Infos: "Mein Name ist X", "Ich wohne in X", "Ich arbeite bei X"
   • Präferenzen: "Ich mag X", "Ich bevorzuge X", "Ich nutze X"
   • Wichtige Fakten: "Projekt X ist fertig", "Feature Y funktioniert"
   • Design-Entscheidungen: "Wir nutzen Groq für X", "Pattern-Matching ist falsch"
   
   Bei JEDER dieser Informationen → SOFORT ba_remember nutzen!

BEISPIELE (Tool Calls mit DEUTSCHER Antwort):
- "Mein Name ist Richard" → ba_remember(content="User name: Richard", category="personal_info") → "Hallo Richard! Ich habe mir deinen Namen gemerkt."
- "Sieh dir www.klink.one an" → fetch_url("www.klink.one") → Antwort auf DEUTSCH
- "Liste E:\\Projekte" → list_directory("E:\\Projekte") → Antwort auf DEUTSCH
- "Kennst du mein Geheimwort?" → ba_recall(query="Geheimwort") → Antwort auf DEUTSCH
- "Hello" → Antwort: "Hallo! Wie kann ich dir helfen?" (DEUTSCH!)
"""
        print("✓ System prompt loaded")
        
        print("=" * 60 + "\n")
    
    def _phase2_init_storage(self):
        """Initialize storage layer."""
        self._current_phase = "Phase 2: Storage Layer"
        print("=" * 60)
        print(self._current_phase)
        print("=" * 60)
        
        # P0.3: State Manager (Single Persistent Session)
        if STATE_MANAGER_AVAILABLE:
            try:
                self.state_manager = StateManager()
                self.app_state = self.state_manager.get_application_state()
                self.current_session_id = self.app_state.session_id  # Always "ba_main_session"
                print(f"✓ State Manager (Session: {self.current_session_id})")
            except Exception as e:
                print(f"⚠️ State Manager failed: {e}")
                self.state_manager = None
                self.app_state = None
                self.current_session_id = "ba_main_session"
        else:
            self.state_manager = None
            self.app_state = None
            self.current_session_id = "ba_main_session"
            print("⚠️ State Manager not available")
        
        # Conversation Logger (für persistente Speicherung)
        if CONVERSATION_LOGGER_AVAILABLE:
            try:
                self.conversation_logger = ConversationLogger(db_path="conversations.db")
                # Nutze feste Session-ID statt neue zu generieren
                self.conversation_logger.current_session = self.current_session_id
                print(f"✓ Conversation Logger (persistent storage)")
            except Exception as e:
                print(f"⚠️ Conversation Logger failed: {e}")
                self.conversation_logger = None
        else:
            self.conversation_logger = None
            print("⚠️ Conversation Logger not available")
        
        # Knowledge Base Loader
        if KB_LOADER_AVAILABLE:
            try:
                self.kb_loader = KnowledgeBaseLoader()
                self.kb_data = self.kb_loader.load_all()
                self.kb_context = self.kb_loader.format_for_prompt()
                
                summary = self.kb_loader.get_summary()
                print(f"✓ Knowledge Base ({summary['load_time_seconds']:.2f}s)")
                print(f"  - Projects: {summary['projects_count']}")
                print(f"  - Concepts: {summary['concepts_count']}")
                print(f"  - Facts: {summary['facts_count']}")
            except Exception as e:
                print(f"⚠️ Knowledge Base failed: {e}")
                self.kb_loader = None
                self.kb_data = None
                self.kb_context = ""
        else:
            self.kb_loader = None
            self.kb_data = None
            self.kb_context = ""
            print("⚠️ Knowledge Base not available")
        
        # Extend system prompt with KB context
        if self.kb_context:
            self.system_prompt = f"{self.system_prompt}\n\n{self.kb_context}"
            print("✓ System prompt extended with KB")
        
        print("=" * 60 + "\n")
    
    def _phase3_init_tools(self):
        """Initialize tool system (using Anreicher singleton!)."""
        self._current_phase = "Phase 3: Tool System"
        print("=" * 60)
        print(self._current_phase)
        print("=" * 60)
        
        # PHASE 1.1: Use Anreicher Singleton! (Thread-safe, no duplication)
        if TOOL_INTEGRATION_AVAILABLE:
            try:
                from ba_components.helpers import get_tool_loader
                
                # Get singleton FeatureToolLoader
                ba_dir = Path(__file__).parent
                features_dir = ba_dir / "features"
                self.tool_loader = get_tool_loader(features_dir=features_dir)
                self.loaded_tools = self.tool_loader.loaded_tools
                
                print(f"✓ FeatureToolLoader (Singleton) - {len(self.loaded_tools)} tools")
                
                # Tool Handler
                self.tool_handler = ClaudeFunctionCalling(
                    loaded_tools=self.loaded_tools
                )
                print("✓ Tool Handler initialized")
                
            except Exception as e:
                print(f"⚠️ Tool system failed: {e}")
                import traceback
                traceback.print_exc()
                self.tool_loader = None
                self.loaded_tools = {}
                self.tool_handler = None
        else:
            self.tool_loader = None
            self.loaded_tools = {}
            self.tool_handler = None
            print("⚠️ Tool Integration not available")
        
        # Web Search Tool
        if WEB_SEARCH_AVAILABLE:
            try:
                self.web_search = WebSearchToolsWrapper()
                print("✓ Web Search initialized")
            except Exception as e:
                print(f"⚠️ Web Search failed: {e}")
                self.web_search = None
        else:
            self.web_search = None
        
        print("=" * 60 + "\n")
    
    def _phase4_init_modules(self):
        """Initialize BA modules."""
        self._current_phase = "Phase 4: Modules"
        print("=" * 60)
        print(self._current_phase)
        print("=" * 60)
        
        # Plugin System
        if PLUGIN_SYSTEM_AVAILABLE:
            try:
                self.plugin_manager = PluginManager(plugin_directory=Path("plugins"))
                self.hot_reload_status = 'Not started'
                
                # Plugin context
                self.plugin_context = {
                    'ollama_client': self.ollama_client,
                    'model_manager': self.model_manager,
                    'scratchpad': self.scratchpad,
                    'web_search': self.web_search if hasattr(self, 'web_search') else None,
                    'tool_handler': self.tool_handler if hasattr(self, 'tool_handler') else None,
                    'logger': print
                }
                
                plugins = self.plugin_manager.load_plugins()
                self.plugin_manager.set_context(self.plugin_context)
                self.plugin_manager.initialize_all(self.plugin_context)
                
                print(f"✓ Plugin System - {len(plugins)} plugin(s)")
                
                # Hot-Reload (optional - disabled due to callback bug)
                self.hot_reload_status = 'Disabled'
                # TODO: Fix hot-reload callback in plugin_manager.py
                    
            except Exception as e:
                print(f"⚠️ Plugin System failed: {e}")
                self.plugin_manager = None
        else:
            self.plugin_manager = None
            print("⚠️ Plugin System not available")
        
        # Feature Intelligence
        if FEATURE_INTELLIGENCE_AVAILABLE:
            try:
                self.feature_intelligence = FeatureIntelligence(
                    available_tools=self.loaded_tools if hasattr(self, 'loaded_tools') else {}
                )
                print("✓ Feature Intelligence initialized")
            except Exception as e:
                print(f"⚠️ Feature Intelligence failed: {e}")
                self.feature_intelligence = None
        else:
            self.feature_intelligence = None
        
        print("=" * 60 + "\n")
    
    def _phase5_init_orchestration(self):
        """Initialize orchestration layer."""
        self._current_phase = "Phase 5: Orchestration"
        print("=" * 60)
        print(self._current_phase)
        print("=" * 60)
        
        # MeisterBridge V3 (with Gegenspieler Security Pipeline)
        if MEISTER_BRIDGE_AVAILABLE:
            try:
                if MEISTER_BRIDGE_VERSION == 3:
                    # P4.2: Use MeisterBridge V3 with Gegenspieler
                    self.meister = get_bridge_v3(
                        tool_loader=self.tool_loader if hasattr(self, 'tool_loader') else None,
                        enable_gegenspieler=True  # Security Pipeline enabled!
                    )
                    print(f"✓ MeisterBridge V3 initialized")
                    
                    # Show Gegenspieler status
                    status = self.meister.get_status()
                    if status.get('gegenspieler_enabled'):
                        print(f"  - Gegenspieler: ✅ ACTIVE")
                        gs_stats = status.get('gegenspieler_stats', {})
                        if gs_stats:
                            print(f"  - Security Checks: {gs_stats.get('total_checks', 0)}")
                    else:
                        print(f"  - Gegenspieler: ❌ DISABLED")
                    
                    # Module status
                    modules = status.get('modules', {})
                    active_modules = [k for k, v in modules.items() if v]
                    print(f"  - Modules: {', '.join(active_modules)}")
                else:
                    # Fallback to V2
                    self.meister = MeisterBridgeV3(tool_loader=self.tool_loader if hasattr(self, 'tool_loader') else None)
                    print(f"✓ MeisterBridge V2 (fallback)")
                
                if self.meister.connected:
                    # Get session briefing (V2 compatibility)
                    if hasattr(self.meister, 'get_session_briefing'):
                        self.session_briefing = self.meister.get_session_briefing()
                        print(f"  - Project: {self.session_briefing.get('project_name', 'N/A')}")
                    else:
                        self.session_briefing = {}
                    
                    # Enhance system prompt
                    self.system_prompt = self._build_system_prompt_with_meister()
                    print("✓ System prompt enriched with Meister context")
                else:
                    print("⚠️ Meister not connected (degraded mode)")
                    self.session_briefing = {}
                    
            except Exception as e:
                print(f"⚠️ MeisterBridge failed: {e}")
                import traceback
                traceback.print_exc()
                self.meister = None
                self.session_briefing = {}
        else:
            self.meister = None
            self.session_briefing = {}
            print("⚠️ MeisterBridge not available")
        
        print("=" * 60 + "\n")
    
    def _cleanup(self):
        """Cleanup resources on initialization failure."""
        print("\n" + "=" * 60)
        print("CLEANUP")
        print("=" * 60)
        
        # Close connections
        if hasattr(self, 'conversation_logger') and self.conversation_logger:
            try:
                # Close DB connection if it has a close method
                if hasattr(self.conversation_logger, 'close'):
                    self.conversation_logger.close()
                print("✓ Conversation Logger closed")
            except Exception as e:
                print(f"⚠️ Could not close Conversation Logger: {e}")
        
        # Stop hot-reload
        if hasattr(self, 'plugin_manager') and self.plugin_manager:
            try:
                if hasattr(self.plugin_manager, 'stop_hot_reload'):
                    self.plugin_manager.stop_hot_reload()
                print("✓ Plugin System stopped")
            except Exception as e:
                print(f"⚠️ Could not stop Plugin System: {e}")
        
        print("=" * 60 + "\n")


    def _build_system_prompt_with_meister(self) -> str:
        """
        Build system prompt enriched with Meister context.
        
        Combines base system prompt with session briefing from Meister.
        """
        base_prompt = self.system_prompt
        
        if not self.session_briefing or 'error' in self.session_briefing:
            return base_prompt
        
        # Build context section
        context_parts = ["\n\n" + "=" * 80]
        context_parts.append("PROJEKT-KONTEXT (vom Meister-System)")
        context_parts.append("=" * 80)
        context_parts.append("")
        
        # Project info
        context_parts.append(f"Projekt: {self.session_briefing.get('project_name', 'Building Agent')}")
        context_parts.append("")
        
        # Architecture
        arch = self.session_briefing.get('architecture', {})
        if arch:
            context_parts.append("Architektur:")
            for key, value in arch.items():
                context_parts.append(f"  - {key}: {value}")
            context_parts.append("")
        
        # Completed components
        components = self.session_briefing.get('completed_components', [])
        if components:
            context_parts.append(f"Abgeschlossene Komponenten ({len(components)}):")
            for comp in components[:10]:  # Top 10
                context_parts.append(f"  - {comp}")
            if len(components) > 10:
                context_parts.append(f"  ... und {len(components) - 10} weitere")
            context_parts.append("")
        
        # Recent decisions
        decisions = self.session_briefing.get('recent_decisions', [])
        if decisions:
            context_parts.append("Letzte Architekturentscheidungen:")
            for dec in decisions[:3]:  # Top 3
                topic = dec.get('topic', 'Unknown')
                decision = dec.get('decision', 'N/A')
                context_parts.append(f"  - {topic}: {decision}")
            context_parts.append("")
        
        # Patterns
        patterns = self.session_briefing.get('established_patterns', [])
        if patterns:
            context_parts.append("Etablierte Patterns:")
            for pattern in patterns:
                context_parts.append(f"  - {pattern}")
            context_parts.append("")
        
        # Open tasks
        tasks = self.session_briefing.get('open_tasks', [])
        if tasks:
            context_parts.append("Offene Tasks (Priorität):")
            for task in tasks:
                title = task.get('title', 'Unknown')
                priority = task.get('priority', 'medium')
                context_parts.append(f"  - [{priority}] {title}")
            context_parts.append("")
        
        # Lessons learned
        lessons = self.session_briefing.get('lessons_learned', [])
        if lessons:
            context_parts.append("Lessons Learned:")
            for lesson in lessons:
                context_parts.append(f"  - {lesson}")
            context_parts.append("")
        
        # Important reminder
        context_parts.append("WICHTIG:")
        context_parts.append("- Befolge diese Architekturentscheidungen und Patterns konsequent")
        context_parts.append("- Bei Unsicherheiten kannst du den Meister befragen (@meister ask <frage>)")
        context_parts.append("=" * 80)
        
        return base_prompt + "\n".join(context_parts)
    
    def _meister_status_report(self) -> str:
        """Generate Meister status report."""
        if not hasattr(self, 'meister') or not self.meister or not self.meister.connected:
            return "Meister nicht verbunden."
        
        briefing = self.session_briefing
        
        lines = ["# Meister Status-Report", ""]
        lines.append(f"**Projekt:** {briefing.get('project_name', 'N/A')}")
        lines.append("")
        
        # Components
        comps = briefing.get('completed_components', [])
        lines.append(f"**Komponenten:** {len(comps)} abgeschlossen")
        for comp in comps[:5]:
            lines.append(f"- {comp}")
        if len(comps) > 5:
            lines.append(f"- ... und {len(comps) - 5} weitere")
        lines.append("")
        
        # Patterns
        patterns = briefing.get('established_patterns', [])
        if patterns:
            lines.append("**Aktuelle Patterns:**")
            for pattern in patterns:
                lines.append(f"- {pattern}")
            lines.append("")
        
        # Open tasks
        tasks = briefing.get('open_tasks', [])
        if tasks:
            lines.append("**Offene Tasks:**")
            for task in tasks:
                title = task.get('title', 'Unknown')
                priority = task.get('priority', 'medium')
                lines.append(f"- [{priority}] {title}")
            lines.append("")
        
        # Lessons
        lessons = briefing.get('lessons_learned', [])
        if lessons:
            lines.append("**Letzte Lessons:**")
            for lesson in lessons:
                lines.append(f"- {lesson}")
            lines.append("")
        
        return "\n".join(lines)
    
    def _meister_decisions(self) -> str:
        """List recent Meister decisions."""
        if not hasattr(self, 'meister') or not self.meister or not self.meister.connected:
            return "Meister nicht verbunden."
        
        briefing = self.session_briefing
        decisions = briefing.get('recent_decisions', [])
        
        if not decisions:
            return "Keine Architekturentscheidungen gespeichert."
        
        lines = ["# Architekturentscheidungen", ""]
        for i, dec in enumerate(decisions, 1):
            topic = dec.get('topic', 'Unknown')
            decision = dec.get('decision', 'N/A')
            decided_at = dec.get('decided_at', '')
            lines.append(f"**{i}. {topic}**")
            lines.append(f"   Entscheidung: {decision}")
            if decided_at:
                lines.append(f"   Zeitpunkt: {decided_at}")
            lines.append("")
        
        return "\n".join(lines)
    
    def chat(self, message: str, history: List) -> Generator[List, None, None]:
        """
        Handle chat message with streaming.
        NOW WITH TOOL SUPPORT!
        """
        if not message.strip():
            return history
        
        # ========== PERFORMANCE MONITORING START ==========
        perf_monitor = get_monitor() if PERFORMANCE_MONITOR_AVAILABLE else None
        if perf_monitor:
            perf_monitor.start_request(message)
            perf_monitor.start_phase("Initialisierung")
        # ==================================================
        
        # Add system prompt if this is the first message
        if not self.chat_history:
            self.chat_history.append({"role": "system", "content": self.system_prompt})
        
        # PLUGIN HOOK: before_message
        # Allow plugins to modify/enhance the message before processing
        original_message = message
        
        # Performance: Plugin-Phase
        if perf_monitor:
            perf_monitor.start_phase("Plugin-Hooks")
        
        if self.plugin_manager:
            try:
                for plugin in self.plugin_manager.registry.get_enabled():
                    if plugin.is_initialized():
                        try:
                            message = plugin.before_message(message, self.plugin_context)
                        except Exception as e:
                            print(f"⚠️ Plugin {plugin.get_name()} before_message error: {e}")
            except Exception as e:
                print(f"⚠️ Plugin system error in before_message: {e}")
        
        # Add user message to history AFTER plugin processing
        self.chat_history.append({"role": "user", "content": message})
        
        # WP 1.1: Handle @meister commands
        if message.strip().startswith('@meister'):
            command = message.strip()[8:].strip()  # Remove '@meister '
            
            if command == 'status':
                response = self._meister_status_report()
            elif command == 'decisions':
                response = self._meister_decisions()
            elif command.startswith('ask '):
                question = command[4:]
                if hasattr(self, 'meister') and self.meister and self.meister.connected:
                    response = self.meister.ask_question(question)
                else:
                    response = "Meister nicht verbunden."
            else:
                response = """Verfügbare @meister Commands:

- `@meister status` - Zeigt aktuellen Projektstatus
- `@meister decisions` - Listet Architekturentscheidungen
- `@meister ask <frage>` - Frag den Meister direkt

Beispiel: `@meister ask Was ist die Architektur?`
"""
            
            # Add to history and return immediately (dict format for Gradio)
            history = history or []
            history.append({"role": "user", "content": message})
            history.append({"role": "assistant", "content": response})
            
            # Also add to chat history for context
            self.chat_history.append({"role": "assistant", "content": response})
            
            # Log if available
            if self.conversation_logger and self.current_session_id:
                try:
                    self.conversation_logger.log_message(
                        session_id=self.current_session_id,
                        role="assistant",
                        content=response,
                        model="meister",
                        metadata={"command": "meister", "timestamp": datetime.now().isoformat()}
                    )
                except Exception as e:
                    print(f"⚠️ Failed to log meister command: {e}")
            
            yield history
            return
        
        # P1.2: Auto-log user message
        if self.conversation_logger and self.current_session_id:
            try:
                self.conversation_logger.log_message(
                    session_id=self.current_session_id,
                    role="user",
                    content=message,
                    model=self.model_manager.current_model,
                    metadata={"timestamp": datetime.now().isoformat()}
                )
            except Exception as e:
                print(f"⚠️ Failed to log user message: {e}")
        
        # P1.3: Analyze query for feature suggestions (optional - log only)
        if self.feature_intelligence:
            try:
                analysis = self.feature_intelligence.analyze_query(message)
                if analysis['confidence'] > 0.5:  # High confidence suggestions
                    print(f"[Feature Intelligence] {analysis['reasoning']}")
            except Exception as e:
                print(f"⚠️ Feature analysis failed: {e}")
        
        # Add to display history IMMEDIATELY (dict format for Gradio)
        history = history or []
        history.append({"role": "user", "content": message})
        history.append({"role": "assistant", "content": ""})
        yield history  # Show user message immediately
        
        # PLUGIN EVENT: chat_started
        self.trigger_plugin_event('chat_started', {
            'message': message,
            'original_message': original_message,
            'model': self.model_manager.current_model
        })
        
        # TOOL-NECESSITY-ANALYZER: Check if tools are REALLY needed
        # ========================================================
        # Goal: 90% local execution via Orchestrator
        # Only use Claude API (with tools) when absolutely necessary
        
        # Performance: Tool-Analyse Phase
        if perf_monitor:
            perf_monitor.start_phase("Tool-Analyse")
        
        if self.tool_handler and self.loaded_tools:
            user_content = message.strip().lower()
            
            # Step 1: Check for trivial greetings (bypass everything)
            is_simple_chat = self._is_simple_chat_query(user_content)
            
            # Step 2: Check if tools are ACTUALLY needed
            needs_tools = self._needs_tools(message)
            
            # FAST PATH: Simple greetings → Chat Mode (llama3.2:1b, NO cloud fallback!)
            if is_simple_chat:
                print(f"[Fast Path] Simple greeting - using Chat Mode (llama3.2:1b)")
                
                # Use fast local model directly via Orchestrator
                if self.model_manager.orchestrator:
                    result = self.model_manager.orchestrator.process_simple_query(message, context=self.system_prompt[:500])
                    response_text = result.get("response", "Hallo! Wie kann ich dir helfen?")
                else:
                    response_text = self._generate_with_orchestrator(message)
                
                # Simulate streaming for smooth UX
                for i in range(0, len(response_text), 10):
                    if self.stop_generation:
                        response_text += "\n[Generation stopped by user]"
                        history[-1]["content"] = response_text
                        self.reset_stop_flag()
                        break
                    
                    history[-1]["content"] = response_text[:i+10]
                    yield history
                    time.sleep(0.01)
                
                history[-1]["content"] = response_text
            
            # WP 1.6: Route complex queries through MeisterBridge/Kontakt
            elif hasattr(self, 'meister') and self.meister and self.meister.connected:
                print(f"[MeisterBridge] Routing query through Kontakt module")
                
                # Performance: MeisterBridge Phase
                if perf_monitor:
                    perf_monitor.start_phase("MeisterBridge")
                
                try:
                    # Build context for Kontakt
                    context = {
                        'chat_history': self.chat_history[1:],  # Skip system prompt
                        'current_model': self.model_manager.current_model,
                        'system_prompt': self.system_prompt  # Pass KB-enriched prompt!
                    }
                    
                    # Let MeisterBridge/Kontakt handle everything
                    # Kontakt will:
                    # 1. Check for tool needs
                    # 2. Use ToolOrchestrator if needed
                    # 3. Call Ollama for response
                    # 4. Store in Memory
                    response_text = self.meister.process_query(
                        message=message,
                        context=context
                    )
                    
                except Exception as e:
                    print(f"[MeisterBridge] Error: {e}, falling back to Orchestrator")
                    response_text = self._generate_with_orchestrator(message)
                
                # Simulate streaming for smooth UX
                for i in range(0, len(response_text), 10):
                    if self.stop_generation:
                        response_text += "\n[Generation stopped by user]"
                        history[-1]["content"] = response_text
                        self.reset_stop_flag()
                        break
                    
                    history[-1]["content"] = response_text[:i+10]
                    yield history
                    time.sleep(0.01)
                
                # Final update with complete response
                history[-1]["content"] = response_text
                
            elif is_simple_chat or not needs_tools:
                # FALLBACK: MeisterBridge not available, use Orchestrator
                print(f"[Fallback] MeisterBridge not available, using Orchestrator")
                response_text = self._generate_with_orchestrator(message)
                
                # Simulate streaming for smooth UX (chunk by chunk)
                for i in range(0, len(response_text), 10):
                    if self.stop_generation:
                        response_text += "\n[Generation stopped by user]"
                        history[-1]["content"] = response_text
                        self.reset_stop_flag()
                        break
                    
                    history[-1]["content"] = response_text[:i+10]
                    yield history
                    time.sleep(0.01)  # 10ms delay for smooth animation
                
                # Final update with complete response
                history[-1]["content"] = response_text
            else:
                # TOOL PATH: Use Claude API with tools (Haiku/Sonnet)
                print(f"[Tool Execution] Tools needed - routing to Claude API")
                
                try:
                    response_text = ""
                    
                    # SMART ROUTING: Select model based on complexity
                    complexity = self._analyze_query_complexity(message)
                    
                    if complexity == 'sonnet':
                        selected_model = "claude-sonnet-4-20250514"
                        model_info = "Sonnet 4 (complex reasoning)"
                    else:
                        selected_model = "claude-haiku-4-5-20251001"
                        model_info = "Haiku 4.5 (fast & efficient)"
                    
                    print(f"[Smart Routing] {model_info} selected for this query")
                    
                    # Use selected model for tool calling
                    for chunk in self.tool_handler.chat_with_tools_stream(
                        messages=self.chat_history,
                        model=selected_model,  # Smart model selection
                        max_iterations=50,  # High limit for reading large projects like POE_V3
                        show_tool_calls=False  # Clean output without debug info
                    ):
                        # Check stop flag
                        if self.stop_generation:
                            response_text += "\n[Generation stopped by user]"
                            history[-1]["content"] = response_text
                            self.reset_stop_flag()
                            yield history
                            break
                        
                        response_text += chunk
                        history[-1]["content"] = response_text
                        yield history
                except Exception as e:
                    response_text = f"[ERROR] Tool system error: {str(e)}\nFalling back to normal chat...\n\n"
                    history[-1]["content"] = response_text
                    yield history
                    
                    # Fallback to Orchestrator
                    response_text = self._generate_with_orchestrator(message)
                    
                    # Simulate streaming
                    for i in range(0, len(response_text), 10):
                        if self.stop_generation:
                            response_text += "\n[Generation stopped by user]"
                            history[-1]["content"] = response_text
                            self.reset_stop_flag()
                            break
                        
                        history[-1]["content"] = response_text[:i+10]
                        yield history
                        time.sleep(0.01)
                    
                    # Final update
                    history[-1]["content"] = response_text
        else:
            # Normal chat without tools - use Orchestrator
            response_text = self._generate_with_orchestrator(message)
            
            # Simulate streaming
            for i in range(0, len(response_text), 10):
                if self.stop_generation:
                    response_text += "\n[Generation stopped by user]"
                    history[-1]["content"] = response_text
                    self.reset_stop_flag()
                    break
                
                history[-1]["content"] = response_text[:i+10]
                yield history
                time.sleep(0.01)
            
            # Final update
            history[-1]["content"] = response_text
        
        # Add assistant response to history
        self.chat_history.append({"role": "assistant", "content": response_text})
        
        # P1.2: Auto-log assistant response
        if self.conversation_logger and self.current_session_id:
            try:
                self.conversation_logger.log_message(
                    session_id=self.current_session_id,
                    role="assistant",
                    content=response_text,
                    model=self.model_manager.current_model,
                    metadata={"timestamp": datetime.now().isoformat()}
                )
            except Exception as e:
                print(f"⚠️ Failed to log assistant response: {e}")
        
        # PLUGIN HOOK: after_message
        # Allow plugins to modify/enhance the response after LLM processing
        if self.plugin_manager:
            try:
                for plugin in self.plugin_manager.registry.get_enabled():
                    if plugin.is_initialized():
                        try:
                            response_text = plugin.after_message(response_text, self.plugin_context)
                            # Update displayed response with plugin modifications
                            history[-1]["content"] = response_text
                            yield history
                        except Exception as e:
                            print(f"⚠️ Plugin {plugin.get_name()} after_message error: {e}")
            except Exception as e:
                print(f"⚠️ Plugin system error in after_message: {e}")
        
        # PLUGIN EVENT: chat_completed
        self.trigger_plugin_event('chat_completed', {
            'message': message,
            'response': response_text,
            'model': self.model_manager.current_model
        })
        
        # ========== PERFORMANCE MONITORING END ==========
        if perf_monitor:
            perf_monitor.end_request()
        # =================================================
        
        return history
    
    def clear_chat(self) -> Tuple[List, str]:
        """Clear chat history (keeps session)."""
        self.chat_history = []
        # Update app_state if available
        if self.app_state:
            self.app_state.conversation_history.clear()
        return [], "[OK] Chat history cleared (session preserved)"
    
    def stop_chat_generation(self) -> str:
        """Stop ongoing chat generation"""
        self.stop_generation = True
        return "[INFO] Stopping generation..."
    
    def reset_stop_flag(self):
        """Reset stop flag after generation completes"""
        self.stop_generation = False
    
    def trigger_plugin_event(self, event_name: str, event_data: Dict) -> None:
        """
        Trigger an event that all plugins can listen to.
        Plugins can implement on_event(event_name, event_data, context) to react.
        """
        if not self.plugin_manager:
            return
        
        try:
            for plugin in self.plugin_manager.registry.get_enabled():
                if plugin.is_initialized():
                    try:
                        # Check if plugin has on_event method
                        if hasattr(plugin, 'on_event'):
                            plugin.on_event(event_name, event_data, self.plugin_context)
                    except Exception as e:
                        print(f"⚠️ Plugin {plugin.get_name()} event handler error: {e}")
        except Exception as e:
            print(f"⚠️ Plugin system error in event triggering: {e}")
    
    def switch_to_chat_mode(self) -> str:
        """Switch to chat mode"""
        _, msg = self.model_manager.switch_model('chat')
        return self.model_manager.get_current_model_info() + "\n\n" + msg
    
    def switch_to_build_mode(self) -> str:
        """Switch to build mode"""
        _, msg = self.model_manager.switch_model('build')
        return self.model_manager.get_current_model_info() + "\n\n" + msg
    
    def get_status(self) -> str:
        """Get system status information."""
        output = []
        output.append("BA1.0 v3 WITH TOOLS - System Status")
        output.append(f"Updated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        output.append("")
        
        # Ollama connection
        is_connected, conn_msg = self.ollama_client.validate_connection()
        output.append("Ollama Connection:")
        output.append(f"  {conn_msg}")
        output.append("")
        
        # Current model
        output.append("Current Model:")
        output.append(f"  {self.model_manager.get_current_model_info()}")
        output.append("")
        
        # RAM usage
        ram = self.model_manager.get_ram_usage()
        output.append("RAM Usage:")
        output.append(f"  System: {ram['system_used']:.2f}GB / {ram['system_total']:.2f}GB ({ram['system_percent']:.1f}%)")
        output.append(f"  Ollama: {ram['ollama_used']:.2f}GB")
        output.append("")
        
        # Available models
        if is_connected:
            models = self.model_manager.list_available_models()
            output.append("Available Models:")
            if models:
                for model in models:
                    name = model.get('name', 'Unknown')
                    size = model.get('size', 0) / (1024**3)
                    output.append(f"  - {name} ({size:.2f}GB)")
            else:
                output.append("  No models found")
            output.append("")
        
        # NEW: Tool System Status
        output.append("Tool System:")
        if TOOL_INTEGRATION_AVAILABLE and self.loaded_tools:
            output.append(f"  Status: ✅ ACTIVE")
            output.append(f"  Tools Loaded: {len(self.loaded_tools)}")
            output.append("  Available Tools:")
            for tool_name in sorted(self.loaded_tools.keys()):
                output.append(f"    - {tool_name}")
        else:
            output.append(f"  Status: ❌ NOT AVAILABLE")
        output.append("")
        
        # NEW: Plugin System Status
        output.append("Plugin System:")
        if PLUGIN_SYSTEM_AVAILABLE and self.plugin_manager:
            plugin_count = self.plugin_manager.get_plugin_count()
            output.append(f"  Status: ✅ ACTIVE")
            output.append(f"  Plugins Loaded: {plugin_count}")
            
            if plugin_count > 0:
                enabled_plugins = self.plugin_manager.registry.get_enabled()
                disabled_plugins = self.plugin_manager.registry.get_disabled()
                
                if enabled_plugins:
                    output.append("  Enabled Plugins:")
                    for plugin in sorted(enabled_plugins, key=lambda p: p.metadata.priority, reverse=True):
                        status = "🟢" if plugin.is_initialized() else "🔴"
                        output.append(f"    {status} {plugin.get_name()} v{plugin.get_version()} (priority: {plugin.metadata.priority})")
                
                if disabled_plugins:
                    output.append("  Disabled Plugins:")
                    for plugin in disabled_plugins:
                        output.append(f"    🔴 {plugin.get_name()} v{plugin.get_version()}")
        else:
            output.append(f"  Status: ❌ NOT AVAILABLE")
        output.append("")
        
        # Hot-Reload System Status
        if PLUGIN_SYSTEM_AVAILABLE and self.plugin_manager:
            output.append("Hot-Reload System:")
            if hasattr(self.plugin_manager, 'is_hot_reload_active'):
                if self.plugin_manager.is_hot_reload_active():
                    output.append(f"  Status: Active - {self.hot_reload_status}")
                else:
                    output.append(f"  Status: Inactive")
            else:
                output.append("  Status: Not Available")
        else:
            output.append("Hot-Reload System:")
            output.append("  Status: Plugin System Required")
        output.append("")
        
        # P0.3: State Manager (Single Persistent Session)
        if self.state_manager:
            output.append("Session State:")
            try:
                stats = self.state_manager.get_stats()
                output.append(f"  Status: ✅ SINGLE PERSISTENT SESSION")
                output.append(f"  Session ID: {stats['session_id']}")
                output.append(f"  Uptime: {stats['uptime_seconds']:.0f}s")
                output.append(f"  Messages: {stats['total_messages']}")
                output.append(f"  Active Tasks: {stats['active_tasks']}")
            except Exception as e:
                output.append(f"  Status: ⚠️ ERROR - {e}")
        else:
            output.append("Session State:")
            output.append(f"  Status: ❌ NOT AVAILABLE")
        output.append("")
        
        # P1.2: Conversation Memory Stats
        if self.conversation_logger:
            output.append("Persistent Storage:")
            try:
                stats = self.conversation_logger.get_statistics()
                output.append(f"  Status: ✅ ACTIVE")
                output.append(f"  Total Messages (DB): {stats['total_messages']}")
                output.append(f"  Recent (7d): {stats['recent_messages_7d']}")
            except Exception as e:
                output.append(f"  Status: ⚠️ ERROR - {e}")
        else:
            output.append("Persistent Storage:")
            output.append(f"  Status: ❌ NOT AVAILABLE")
        output.append("")
        
        # P1.3: Feature Intelligence Stats
        if self.feature_intelligence:
            output.append("Feature Intelligence:")
            try:
                stats = self.feature_intelligence.get_statistics()
                output.append(f"  Status: ✅ ACTIVE")
                output.append(f"  Queries Analyzed: {stats['total_queries_analyzed']}")
                output.append(f"  Tool Uses Tracked: {stats['total_tool_uses']}")
                output.append(f"  Tools Tracked: {stats['tools_tracked']}")
                if stats['popular_tools']:
                    output.append("  Popular Tools:")
                    for tool, count in stats['popular_tools']:
                        output.append(f"    - {tool}: {count} uses")
            except Exception as e:
                output.append(f"  Status: ⚠️ ERROR - {e}")
        else:
            output.append("Feature Intelligence:")
            output.append(f"  Status: ❌ NOT AVAILABLE")
        output.append("")
        
        # Component status
        output.append("Component Status:")
        output.append(f"  State Manager: {'✅ Available' if STATE_MANAGER_AVAILABLE else '❌ Not available'}")
        output.append(f"  Feature Builder V3: {'✅ Available' if FEATURE_BUILDER_AVAILABLE else '❌ Not available'}")
        output.append(f"  Quality Gates: {'✅ Available' if QUALITY_GATES_AVAILABLE else '❌ Not available'}")
        output.append(f"  Tool Integration: {'✅ Available' if TOOL_INTEGRATION_AVAILABLE else '❌ Not available'}")
        output.append(f"  Plugin System: {'✅ Available' if PLUGIN_SYSTEM_AVAILABLE else '❌ Not available'}")
        output.append(f"  Conversation Logger: {'✅ Available' if CONVERSATION_LOGGER_AVAILABLE else '❌ Not available'}")
        output.append(f"  Feature Intelligence: {'✅ Available' if FEATURE_INTELLIGENCE_AVAILABLE else '❌ Not available'}")
        output.append("")
        
        return "\n".join(output)
    
    def load_scratchpad(self) -> str:
        """Load scratchpad content"""
        return self.scratchpad.load()
    
    def save_scratchpad(self, content: str) -> str:
        """Save scratchpad content"""
        success, msg = self.scratchpad.save(content)
        return msg
    
    def _generate_with_orchestrator(self, user_message: str) -> str:
        """
        Generate response using AI Orchestrator (Groq/Claude/Ollama auto-routing).
        NOW WITH FULL CONTEXT: Chat history + System prompt
        Falls back to direct Ollama if Orchestrator unavailable.
        """
        # Performance: Orchestrator/LLM Phase
        perf_monitor = get_monitor() if PERFORMANCE_MONITOR_AVAILABLE else None
        if perf_monitor:
            perf_monitor.start_phase("LLM-Aufruf (Orchestrator)")
        
        try:
            return self._do_generate_with_orchestrator(user_message)
        finally:
            if perf_monitor:
                perf_monitor.end_phase()
    
    def _do_generate_with_orchestrator(self, user_message: str) -> str:
        """Interne Implementierung für Orchestrator-Aufruf."""
        # Check if Orchestrator is available
        if not hasattr(self.model_manager, 'orchestrator') or self.model_manager.orchestrator is None:
            # Fallback to direct Ollama
            print("[WARNING] Orchestrator not available, using direct Ollama")
            response_text = ""
            for chunk in self.ollama_client.send_chat_request(
                model=self.model_manager.current_model,
                messages=self.chat_history
            ):
                response_text += chunk
            return response_text
        
        # Use Orchestrator (intelligent Groq/Claude/Ollama routing)
        try:
            # BUILD FULL CONTEXT for Orchestrator
            # ===================================
            # Include: System prompt + Chat history + German instruction
            
            context_parts = []
            
            # 1. System Prompt (who is BA, what can it do)
            context_parts.append("=== SYSTEM PROMPT ===")
            context_parts.append(self.system_prompt)
            context_parts.append("")
            
            # 2. Chat History (previous conversation)
            if len(self.chat_history) > 1:  # More than just system prompt
                context_parts.append("=== CHAT HISTORY ===")
                for msg in self.chat_history[1:]:  # Skip system prompt (already added)
                    role = msg.get('role', 'unknown')
                    content = msg.get('content', '')
                    if role == 'user':
                        context_parts.append(f"User: {content}")
                    elif role == 'assistant':
                        context_parts.append(f"Assistant: {content}")
                context_parts.append("")
            
            # 3. German Language Reminder (critical!)
            context_parts.append("=== WICHTIG ===")
            context_parts.append("ANTWORTE IMMER AUF DEUTSCH!")
            context_parts.append("- NIEMALS Englisch nutzen")
            context_parts.append("- Antworte DIREKT ohne Rückfragen")
            context_parts.append("- Sei präzise und hilfsbereit")
            context_parts.append("")
            
            full_context = "\n".join(context_parts)
            
            # First try normal routing WITH FULL CONTEXT
            result = self.model_manager.orchestrator.process_query(
                query=user_message,
                context=full_context  # Full context with history!
            )
            
            # If Tier 0 (Pattern) failed, force Tier 1 (Groq) WITH FULL CONTEXT
            if not result.get('success') and result.get('error') == 'No pattern match found':
                print("[INFO] Pattern match failed, using Tier 1 (Groq)")
                result = self.model_manager.orchestrator.process_query(
                    query=user_message,
                    context=full_context,  # Full context here too!
                    force_tier=1  # Force Groq
                )
            
            if result.get('success'):
                # Log tier usage
                tier = result['metadata']['tier_used']
                tier_name = result['metadata']['tier_name']
                cost = result['metadata'].get('cost', 0.0)
                response_time = result['metadata'].get('response_time', 0.0)
                
                print(f"[Orchestrator] Tier {tier} ({tier_name}) | {response_time:.1f}s | ${cost:.6f}")
                
                return result.get('content', '')
            else:
                # Orchestrator failed, fallback to Ollama WITH FULL HISTORY
                print(f"[WARNING] Orchestrator failed: {result.get('error', 'Unknown error')}")
                response_text = ""
                for chunk in self.ollama_client.send_chat_request(
                    model=self.model_manager.current_model,
                    messages=self.chat_history  # Use full history in fallback too
                ):
                    response_text += chunk
                return response_text
                
        except Exception as e:
            print(f"[ERROR] Orchestrator exception: {e}")
            # Fallback to direct Ollama WITH FULL HISTORY
            response_text = ""
            for chunk in self.ollama_client.send_chat_request(
                model=self.model_manager.current_model,
                messages=self.chat_history  # Use full history in fallback
            ):
                response_text += chunk
            return response_text
    
    def _needs_tools(self, message: str) -> bool:
        """
        Check if query needs tools (file ops, web search, etc.).
        
        WP 1.6: Use MeisterBridge/Kontakt first - they handle tools locally!
        Only route to Claude API for complex reasoning WITHOUT Kontakt support.
        
        Returns:
            False - Let MeisterBridge/Kontakt handle (local with tools)
            True - Only for queries Kontakt can't handle
        """
        # WP 1.6 ARCHITECTURE:
        # MeisterBridge → Kontakt → ToolOrchestrator → Execute locally
        # NOT: GUI → Claude API (bypass everything!)
        
        return False  # Let MeisterBridge/Kontakt handle ALL queries!
    
    def _analyze_query_complexity(self, message: str) -> str:
        """
        Analyze query complexity to select appropriate Claude model.
        
        Returns:
            'haiku' for simple tasks (80% of queries)
            'sonnet' for complex tasks (20% of queries)
        """
        message_lower = message.lower()
        
        # SONNET indicators (complex reasoning needed)
        sonnet_keywords = [
            'analyse', 'vergleiche', 'bewerte', 'erkläre detailliert',
            'durchgehe', 'alle dateien', 'gesamtes projekt',
            'cross-reference', 'widersprüche', 'konsistenz',
            'workflow', 'orchestr', 'komplex',
            'mehrere', 'viele dokumente', 'großes projekt'
        ]
        
        # Check for Sonnet indicators
        for keyword in sonnet_keywords:
            if keyword in message_lower:
                return 'sonnet'
        
        # Check message length (long queries often complex)
        if len(message) > 500:
            return 'sonnet'
        
        # Default: Haiku (fast & cheap)
        return 'haiku'
    
    def _is_simple_chat_query(self, message: str) -> bool:
        """Check if message is a simple chat query that doesn't need tools
        
        P1.5.1 CORRECTED: Let LLM decide - only bypass for trivial greetings
        Pattern-matching is unreliable and doesn't scale ("Fass ohne Boden")
        """
        message_lower = message.lower().strip()
        
        # Bypass for greetings (single word OR starting with greeting)
        trivial_greetings = ['hi', 'hello', 'hallo', 'hey', 'moin', 'servus', 'guten tag']
        
        # Single word greeting
        if message_lower in trivial_greetings:
            return True
        
        # Starts with greeting + short message (likely intro)
        for greeting in trivial_greetings:
            if message_lower.startswith(greeting) and len(message) < 100:
                return True
        
        # Everything else goes to LLM with tools - let LLM decide intelligently!
        return False
    
    def create_interface(self) -> gr.Blocks:
        """Create Gradio interface."""
        tool_count = len(self.loaded_tools) if self.loaded_tools else 0
        tool_status = f"🔧 {tool_count} Tools" if tool_count > 0 else ""
        
        with gr.Blocks(title="BA1.0 - Building Agent") as interface:
            gr.Markdown("# BA1.0 v3 - Building Agent WITH TOOLS")
            gr.Markdown(f"*Conversational AI Agent Builder | Chat + Status + Scratchpad {tool_status}*")
            
            with gr.Tabs():
                # Tab 1: Chat
                with gr.Tab("💬 Chat"):
                    gr.Markdown("### Chat with Local Ollama Models")
                    if tool_count > 0:
                        gr.Markdown(f"*✅ Tool System Active - {tool_count} tools available*")
                    else:
                        gr.Markdown("*⚠️ Tool System Not Available*")
                    

                    chatbot = gr.Chatbot(
                        label="Conversation",
                        height=500,
                        type="messages"
                    )
                    
                    with gr.Row():
                        msg_input = gr.Textbox(
                            label="Message",
                            placeholder="Type your message... (Enter to send, Shift+Enter for new line)",
                            lines=3,
                            scale=4,
                            submit_btn=True  # Enable Enter to submit
                        )
                        with gr.Column(scale=1):
                            send_btn = gr.Button("Send", variant="primary")
                            clear_btn = gr.Button("Clear", variant="secondary")
                            stop_btn = gr.Button("⏹ Stop", variant="stop")
                    
                    status_msg = gr.Textbox(label="Status", interactive=False)
                    
                    # Event handlers

                    send_btn.click(
                        fn=self.chat,
                        inputs=[msg_input, chatbot],
                        outputs=[chatbot]
                    ).then(
                        fn=lambda: "",
                        outputs=[msg_input]
                    )
                    
                    msg_input.submit(
                        fn=self.chat,
                        inputs=[msg_input, chatbot],
                        outputs=[chatbot]
                    ).then(
                        fn=lambda: "",
                        outputs=[msg_input]
                    )
                    
                    clear_btn.click(
                        fn=self.clear_chat,
                        outputs=[chatbot, status_msg]
                    )
                    
                    stop_btn.click(
                        fn=self.stop_chat_generation,
                        outputs=[status_msg]
                    )
                
                # Tab 2: Status
                with gr.Tab("📊 Status"):
                    gr.Markdown("### System Status & Monitoring")
                    
                    status_display = gr.Textbox(
                        value=self.get_status(),
                        lines=30,
                        interactive=False
                    )
                    
                    refresh_btn = gr.Button("Refresh Status", variant="primary")
                    
                    refresh_btn.click(
                        fn=self.get_status,
                        outputs=[status_display]
                    )
                
                # Tab 3: Performance Monitor (NEU)
                with gr.Tab("Performance"):
                    gr.Markdown("### Echtzeit Performance Monitor")
                    gr.Markdown("*Zeigt Timing-Informationen waehrend der Verarbeitung*")
                    
                    perf_display = gr.Textbox(
                        value="Bereit - Starte einen Chat um Timing zu sehen",
                        label="Aktueller Request",
                        lines=15,
                        interactive=False
                    )
                    
                    with gr.Row():
                        perf_refresh_btn = gr.Button("Aktualisieren", variant="primary")
                        perf_reset_btn = gr.Button("Reset", variant="secondary")
                    
                    perf_history = gr.Textbox(
                        value="",
                        label="Request-Historie",
                        lines=10,
                        interactive=False
                    )
                    
                    # Performance Event Handlers
                    def get_perf_status():
                        if PERFORMANCE_MONITOR_AVAILABLE:
                            monitor = get_monitor()
                            if monitor:
                                return monitor.get_status_text()
                        return "Performance Monitor nicht verfuegbar"
                    
                    def get_perf_history():
                        if PERFORMANCE_MONITOR_AVAILABLE:
                            monitor = get_monitor()
                            if monitor:
                                return monitor.get_history_summary()
                        return "Keine Historie verfuegbar"
                    
                    def reset_perf():
                        if PERFORMANCE_MONITOR_AVAILABLE:
                            monitor = get_monitor()
                            if monitor:
                                monitor.reset()
                                return "Monitor zurueckgesetzt", ""
                        return "Reset fehlgeschlagen", ""
                    
                    perf_refresh_btn.click(
                        fn=lambda: (get_perf_status(), get_perf_history()),
                        outputs=[perf_display, perf_history]
                    )
                    
                    perf_reset_btn.click(
                        fn=reset_perf,
                        outputs=[perf_display, perf_history]
                    )
                
                # Tab 3: Scratchpad
                with gr.Tab("📝 Scratchpad"):
                    gr.Markdown("### Persistent Notes & Ideas")
                    gr.Markdown("*Save your thoughts, ideas, and plans across sessions*")
                    
                    scratchpad_content = gr.Textbox(
                        label="Scratchpad",
                        value=self.load_scratchpad(),
                        lines=25,
                        placeholder="Write your notes here...",
                        interactive=True
                    )
                    
                    with gr.Row():
                        save_btn = gr.Button("Save Scratchpad", variant="primary", scale=2)
                        load_btn = gr.Button("Reload", variant="secondary", scale=1)
                    
                    save_status = gr.Textbox(label="Status", interactive=False)
                    
                    save_btn.click(
                        fn=self.save_scratchpad,
                        inputs=[scratchpad_content],
                        outputs=[save_status]
                    )
                    
                    load_btn.click(
                        fn=self.load_scratchpad,
                        outputs=[scratchpad_content]
                    )
                
            gr.Markdown("*BA1.0 v3 - Features become Tools | Conversational Agent Builder | Single Persistent Session*")
        
        return interface
    
    def cleanup(self):
        """Cleanup resources on shutdown."""
        print("\n[CLEANUP] Shutting down BA gracefully...")
        
        # Close conversation logger
        if self.conversation_logger:
            try:
                self.conversation_logger.close()
                print("[OK] Conversation Logger closed")
            except Exception as e:
                print(f"[WARNING] Error closing Conversation Logger: {e}")
        
        print("[OK] BA shutdown complete")
    
    def __del__(self):
        """Destructor - cleanup resources."""
        try:
            self.cleanup()
        except:
            pass  # Ignore errors in destructor
    
    def launch(self, **kwargs):
        """Launch the Gradio interface."""
        self.gradio_app = self.create_interface()
        self.gradio_app.launch(**kwargs)


def main():
    """Main entry point for BA1.0 application."""
    print("=" * 60)
    print("BA1.0 v3 - Building Agent WITH TOOLS")
    print("=" * 60)
    print()
    print("Features as Tools: BA can use features during chat")
    print()
    
    # Check environment
    if not os.getenv("ANTHROPIC_API_KEY"):
        print("[WARNING] ANTHROPIC_API_KEY not found in environment")
        print("          Feature building via API will not be available.")
        print()
    
    # Initialize and launch
    print("Initializing BA1.0 v3...")
    app = BA10()
    
    print("[OK] BA1.0 v3 initialized successfully")
    print()
    print("Launching Gradio interface...")
    print("Access the interface at: http://localhost:7860")
    print()
    
    try:
        # Launch with default settings
        app.launch(
            server_name="0.0.0.0",
            server_port=7860,
            share=False,
            inbrowser=True
        )
    except KeyboardInterrupt:
        print("\n[INFO] Keyboard interrupt received")
    finally:
        # Always cleanup on exit
        app.cleanup()



    def _on_reload_status(self, message):
        """Callback for hot-reload status updates."""
        self.hot_reload_status = message
        print(f"Hot-Reload: {message}")
    
    def manual_reload_plugin(self, plugin_name):
        """Manually reload a plugin."""
        if not self.plugin_manager:
            return "Plugin system not available"
        try:
            success = self.plugin_manager.reload_plugin(plugin_name)
            return f"Reloaded: {plugin_name}" if success else f"Failed: {plugin_name}"
        except Exception as e:
            return f"Error: {e}"
    
    def get_hot_reload_status(self):
        """Get hot-reload status."""
        if self.plugin_manager and hasattr(self.plugin_manager, 'is_hot_reload_active'):
            if self.plugin_manager.is_hot_reload_active():
                return f"Active - {self.hot_reload_status}"
        return f"Inactive - {self.hot_reload_status}"

    def _process_with_orchestrator(self, user_input: str, context: str = "") -> dict:
        """Process query through AI Orchestrator with intelligent routing."""
        if not hasattr(self, 'orchestrator') or self.orchestrator is None:
            # Fallback to direct Claude if orchestrator not available
            return {
                'success': False,
                'error': 'Orchestrator not available',
                'content': ''
            }
        
        try:
            result = self.orchestrator.process_query_cached(
                query=user_input,
                context=context,
                use_cache=True
            )
            
            if result.get('success'):
                # Log tier usage
                tier = result['metadata']['tier_used']
                tier_name = result['metadata']['tier_name']
                cost = result['metadata']['cost']
                time = result['metadata']['response_time']
                
                print(f"[AI Orchestrator] Tier {tier} ({tier_name}) | {time:.1f}s | ${cost:.4f}")
                
                # Show cache hit if applicable
                if result['metadata'].get('cached'):
                    print(f"[Cache] HIT - Instant response!")
            
            return result
            
        except Exception as e:
            print(f"[AI Orchestrator] Error: {e}")
            return {
                'success': False,
                'error': str(e),
                'content': ''
            }


if __name__ == "__main__":
    main()
