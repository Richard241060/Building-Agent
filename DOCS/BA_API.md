# BA API Documentation
**Version:** 1.0.0 | **Stand:** 2025-12-22

## MeisterBridge V3

### Initialisierung
```python
from ba_components.meister_bridge_v3 import get_bridge_v3

bridge = get_bridge_v3(
    tool_loader=None,           # Optional: FeatureToolLoader
    enable_gegenspieler=True    # Security Layer aktivieren
)
```

### Hauptmethoden

#### `process_query(message, context) → str`
Verarbeitet User-Anfrage durch komplette Pipeline.
```python
response = bridge.process_query(
    message="Analysiere den Code",
    context={'chat_history': [...]}
)
```

#### `route_request(message, context) → RouteDecision`
Ermittelt Routing-Entscheidung ohne Ausführung.
```python
decision = bridge.route_request(
    message="Schreibe eine Funktion",
    context={'chat_history': []}
)
# decision.action: RESPOND | CODE_ANALYSIS | CODE_GENERATION | TOOL_USE
```

#### `get_status() → dict`
Liefert System-Status.
```python
status = bridge.get_status()
# {
#   'connected': True,
#   'gegenspieler_enabled': True,
#   'modules': {'kontakt': True, 'meister': True, ...},
#   'stats': {'total_requests': 42, ...}
# }
```

---

## Gegenspieler

### Initialisierung
```python
from ba_components.gegenspieler import GegenspielerModul

gegenspieler = GegenspielerModul(config, logger)
```

### Check-Methoden

#### `check_user_input(message) → ValidationResult`
```python
result = gegenspieler.check_user_input("rm -rf /")
# result.approved: False
# result.action: ValidationAction.BLOCK
# result.reason: "Kritische Sicherheitsbedenken"
```

#### `check_interpretation(message, interpretation) → ValidationResult`
#### `check_permission(tool_name, params) → ValidationResult`
#### `check_response(response, tool_results) → ValidationResult`

### ValidationResult
```python
@dataclass
class ValidationResult:
    approved: bool              # Erlaubt?
    action: ValidationAction    # APPROVE|WARN|ASK_USER|BLOCK|FIX
    confidence: float           # 0.0-1.0
    reason: str                 # Begründung
    risk_level: RiskLevel       # SAFE|LOW|MEDIUM|HIGH|CRITICAL
```

---

## Memory Service

### Initialisierung
```python
from ba_components.services.memory_service import MemoryService

memory = MemoryService()
```

### Methoden

#### `store(content, category, metadata) → str`
Speichert im Long-term Memory, gibt doc_id zurück.

#### `search(query, limit=5) → List[dict]`
Semantische Suche im Memory.

#### `get_conversation_context(n=10) → List[dict]`
Letzte n Nachrichten aus Conversation Memory.

#### `store_security_event(event) → str`
Speichert Security-Event persistent.

---

## GUI (ba1_0_v3_with_tools.py)

### Start
```bash
cd E:\Building_Agent
python ba1_0_v3_with_tools.py
# → http://localhost:7860
```

### Meister-Commands im Chat
- `@meister status` - Projektstatus
- `@meister decisions` - Architekturentscheidungen
- `@meister ask <frage>` - Direkte Frage an Meister
