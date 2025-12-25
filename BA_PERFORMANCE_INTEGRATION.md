# BA Performance Monitor - Integrations-Dokumentation

**Letzte Aktualisierung:** 2024-12-23

## Überblick

Der Performance Monitor zeigt in Echtzeit:
- **Stoppuhr**: Gesamtdauer des aktuellen Requests
- **Phase**: Welche Komponente gerade arbeitet
- **Phase-Dauer**: Wie lange die aktuelle Phase bereits läuft
- **Historie**: Statistiken über vergangene Requests

## Dateien

```
E:\Building_Agent\
├── ba_performance_monitor.py      # Kern-Monitor (Singleton)
├── ba_gui_performance_panel.py    # GUI-Komponenten (optional)
└── BA_PERFORMANCE_INTEGRATION.md  # Diese Dokumentation
```

## Architektur: Request-Routing

```
User-Nachricht
     │
     ▼
┌─────────────────────────────────────────────────────────┐
│  is_simple_chat()?                                      │
│  (Triviale Grüße: "Hallo", "Hi", "Hey", etc.)          │
└─────────────────────────────────────────────────────────┘
     │                              │
     │ JA                           │ NEIN
     ▼                              ▼
┌─────────────────┐      ┌─────────────────────────────────┐
│ FAST PATH       │      │ STANDARD PATH                   │
│                 │      │                                 │
│ llama3.2:1b     │      │ MeisterBridge → Kontakt         │
│ <3 Sekunden     │      │ (llama3.1:8b)                   │
│ $0.00           │      │                                 │
│                 │      │ Bei komplexen Aufgaben:         │
│ Orchestrator.   │      │ → Orchestrator Tier 0-2         │
│ process_simple_ │      │   (qwen2.5-coder:14b → Haiku    │
│ query()         │      │    → Sonnet)                    │
└─────────────────┘      └─────────────────────────────────┘
```

## Modell-Konfiguration

| Tier/Modus | Modell | Zweck | Geschwindigkeit |
|------------|--------|-------|-----------------|
| **Chat Mode** | `llama3.2:1b` | Triviale Grüße | <3s |
| **Kontakt** | `llama3.1:8b` | Dialog, Konversation | 5-15s |
| **Tier 0** | `qwen2.5-coder:14b` | Code, technische Fragen | 20-90s |
| **Tier 1** | Claude Haiku | Komplexe Aufgaben (Fallback) | 1-3s |
| **Tier 2** | Claude Sonnet | Extreme Komplexität | 3-10s |

Konfiguration in: `features/ai_orchestrator/ai_orchestrator/src/core/config.py`

```python
ollama_chat_model: str = "llama3.2:1b"    # Fast Path
ollama_coder_model: str = "qwen2.5-coder:14b"  # Tier 0
```

## Integration in ba1_0_v3_with_tools.py

### Imports (bereits integriert)

```python
from ba_performance_monitor import get_monitor, TimedPhase
PERFORMANCE_MONITOR_AVAILABLE = True

# Fallback wenn nicht verfügbar
class TimedPhase:
    def __init__(self, name): pass
    def __enter__(self): return self
    def __exit__(self, *args): return False

def get_monitor():
    return None
```

### Instrumentierte Phasen

| Phase | Zeile | Beschreibung |
|-------|-------|--------------|
| Initialisierung | ~990 | Request-Start |
| Plugin-Hooks | ~1003 | before_message |
| Tool-Analyse | ~1117 | Prüfung ob Tools nötig |
| MeisterBridge | ~1160 | Routing durch Kontakt |
| LLM-Aufruf | Wrapper | Via `_generate_with_orchestrator()` |
| Request-Ende | ~1315 | `perf_monitor.end_request()` |

### GUI Performance-Tab

Zeile ~1850 in `create_interface()`:

```python
with gr.Tab("Performance"):
    perf_display = gr.Textbox(label="Aktueller Request", lines=15)
    perf_history = gr.Textbox(label="Historie", lines=10)
    
    with gr.Row():
        perf_refresh_btn = gr.Button("Aktualisieren")
        perf_reset_btn = gr.Button("Reset")
```

## Bugfixes (Session 2024-12-23)

### 1. Deadlock im Performance Monitor

**Problem:** `start_request()` hielt Lock, rief `_notify_callbacks()` auf, das `get_status()` rief - zweiter Lock-Versuch → Deadlock.

**Fix:** `ba_performance_monitor.py` Zeile 75
```python
# VORHER:
_lock = threading.Lock()

# NACHHER:
_lock = threading.RLock()  # RLock für rekursive Aufrufe
```

### 2. Gradio Chatbot Format

**Problem:** Code verwendete dict-Format `{"role": "user", "content": ...}`, Gradio erwartete tuple-Format.

**Fix:** `ba1_0_v3_with_tools.py` Zeile ~1743
```python
chatbot = gr.Chatbot(
    label="Conversation",
    height=500,
    type="messages"  # Explizit dict-Format aktivieren
)
```

### 3. Gegenspieler Config-Methode

**Problem:** `config.get_string()` existiert nicht.

**Fix:** `ba_components/gegenspieler/gegenspieler.py` Zeile 177
```python
# VORHER:
classifier_model = config.get_string("llm_classifier_model", "llama3.1:8b")

# NACHHER:
classifier_model = config.get_str("llm_classifier_model", "llama3.1:8b")
```

### 4. Fast Path Cloud-Eskalation

**Problem:** Selbst "Hallo" wurde zu Tier 1 (Haiku) eskaliert, da `qwen2.5-coder:14b` nicht geladen war.

**Lösung:** Neuer Chat Mode mit dediziertem kleinen Modell.

**Neue Methode in `orchestrator.py`:**
```python
def process_simple_query(self, query: str, context: Optional[str] = None) -> Dict[str, Any]:
    """
    Verarbeitet einfache Queries mit llama3.2:1b.
    KEIN Cloud-Fallback - bleibt immer lokal.
    """
    chat_model = self.config.ollama_chat_model  # llama3.2:1b
    
    prompt = f"User: {query}\n\nAssistant:"
    result = self.ollama_manager.generate(
        model=chat_model,
        prompt=prompt,
        timeout=30
    )
    
    return {
        "response": result.get("response", ""),
        "success": True,
        "metadata": {"tier": "chat", "model": chat_model, "cost": 0.0}
    }
```

**Aufruf in `ba1_0_v3_with_tools.py`:**
```python
if is_simple_chat:
    print(f"[Fast Path] Simple greeting - using Chat Mode (llama3.2:1b)")
    result = self.model_manager.orchestrator.process_simple_query(message)
    response_text = result.get("response", "Hallo!")
```

## Performance-Ergebnisse

### Vorher (Haiku für "Hallo")
```
[Orchestrator] Tier 1 (Claude-Haiku) | 1.2s | $0.001622
```

### Nachher (llama3.2:1b für "Hallo")
```
[Orchestrator] Chat Mode (llama3.2:1b) | 2-3s | $0.00
```

**Vorteile:**
- 100% lokal (keine Cloud-Kosten)
- Keine API-Abhängigkeit für triviale Anfragen
- Modell bleibt im RAM für schnelle Folge-Anfragen

## Phasen-Übersicht für Instrumentierung

| Phase | Beschreibung | Typische Dauer |
|-------|--------------|----------------|
| `Initialisierung` | Request-Setup, Plugin-Hooks | <100ms |
| `Plugin-Hooks` | before_message Callbacks | <50ms |
| `Tool-Analyse` | Prüfung ob Tools benötigt | <100ms |
| `Fast-Path` | Direkter LLM-Aufruf (llama3.2:1b) | 1-3s |
| `MeisterBridge` | Routing durch Kontakt | 5-15s |
| `Tool-Ausführung` | Web-Suche, Datei-Ops | 1-30s |
| `LLM-Aufruf (Tier 0)` | qwen2.5-coder:14b | 20-90s |
| `LLM-Aufruf (Tier 1)` | Claude Haiku | 1-3s |
| `Antwort-Formatierung` | Streaming-Chunks | <100ms |

## Test

```bash
cd E:\Building_Agent
python -c "from ba_performance_monitor import get_monitor; m = get_monitor(); print('OK')"
```

## Nächste Schritte

1. **Performance-Tab Echtzeit-Update**: Timer für automatische Aktualisierung
2. **Phase-Visualisierung**: Grafische Darstellung im GUI
3. **Bottleneck-Alerts**: Warnung bei Phasen >30s
4. **Cold-Start-Optimierung**: Modelle vorwärmen beim BA-Start
