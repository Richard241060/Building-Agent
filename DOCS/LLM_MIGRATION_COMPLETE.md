# LLM-Migration: Keyword zu Intent Classification

## Zusammenfassung

Migration von keyword-basierter zu LLM-basierter Intent-Klassifikation im Building Agent.

**Zeitraum:** 24.-25.12.2025
**Aufwand:** ~9h (von geschätzten 28-38h)

## Implementierte Komponenten

### WP 1: Security Intent Classifier
- **Datei:** `ba_components/modules/security_intent_classifier.py`
- **Modell:** qwen2.5:7b
- **Funktion:** Erkennt Sicherheitsrisiken in User-Anfragen
- **Integration:** Gegenspieler-Modul

### WP 2: Task Intent Classifier  
- **Datei:** `ba_components/modules/task_intent_classifier.py`
- **Modell:** qwen2.5:7b
- **Intents:** analyze, generate, refactor, execute, dialog, search, memory
- **Targets:** analyzer, coder, arbeiter, kontakt
- **Accuracy:** 93% (25/27 Testfaelle)

### WP 3: Clarification Flow
- **Integration:** MeisterBridge V3 (`meister_bridge_v3.py`)
- **Funktion:** Bei Confidence <0.85 wird Rueckfrage generiert
- **Ausnahme:** Dialog-Intent triggert keine Rueckfrage

### WP 4: Performance-Optimierung
- **Fast-Path:** Pattern-Matching fuer eindeutige Faelle (<1ms)
- **Semantic Cache:** Embedding-basierte Aehnlichkeitssuche (MiniLM)
- **Ergebnis:** 64% der Anfragen benoetigen keinen LLM-Call

## Konfiguration

```yaml
# meister_config.yaml
meister:
  use_llm_task_classification: true  # Aktiviert LLM-Klassifikation
```

## Performance

| Metrik | Wert |
|--------|------|
| Fast-Path Rate | 64% |
| LLM-Call Rate | 27% |
| Fast-Path Latenz | <1ms |
| LLM Latenz | ~22s |
| Accuracy | 93% |

## Test-Suite

```bash
cd E:\Building_Agent\tests\classification
py -m pytest test_security.py test_task.py -v
```

Testfaelle: `tests/classification/test_cases.json`

## Architektur

```
User Input
    |
    v
[Fast-Path Check] -----> Sofort-Antwort (64%)
    |
    v (wenn kein Match)
[Exact Cache] ---------> Cache-Hit
    |
    v (wenn kein Hit)
[Semantic Cache] ------> Aehnliche Anfrage gefunden
    |
    v (wenn kein Hit)
[LLM Classification] --> qwen2.5:7b (~22s)
    |
    v
TaskClassification
    - intent: analyze|generate|refactor|execute|dialog|search|memory
    - target: analyzer|coder|arbeiter|kontakt
    - confidence: 0.0-1.0
    - needs_clarification: bool
```

## Bekannte Einschraenkungen

1. **Latenz:** LLM-Klassifikation dauert ~22s (akzeptabel durch Caching)
2. **Offline:** Erfordert laufenden Ollama-Server
3. **Modell:** Abhaengig von qwen2.5:7b (7GB VRAM)

## Dateien

| Datei | Funktion |
|-------|----------|
| `ba_components/modules/task_intent_classifier.py` | Task-Klassifikation |
| `ba_components/gegenspieler/security_intent_classifier.py` | Security-Klassifikation |
| `ba_components/modules/meister.py` | Meister mit LLM-Integration |
| `ba_components/meister_bridge_v3.py` | Pipeline mit Clarification |
| `meister_config.yaml` | Feature-Flags |
| `tests/classification/test_cases.json` | 27 Testfaelle |

## Changelog

- **v1.0** (25.12.2025): Initiale Implementierung WP 0-5
