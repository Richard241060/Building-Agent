# BA Architecture Documentation
**Version:** 1.0.0 | **Stand:** 2025-12-22

## Übersicht

```
User ──→ Gegenspieler ──→ Kontakt ──→ Meister ──→ Arbeiter/Analyzer/Coder
              ↓                                          ↓
         [Security]                              [Memory Service]
```

## Komponenten

### 1. Gegenspieler (Security Layer)
- **Datei:** `ba_components/gegenspieler/gegenspieler.py`
- **Model:** qwen2.5:7b
- **Funktion:** Prüft alle Kommunikation auf Sicherheit
- **Check-Points:**
  1. User Input → Gefährliche Commands (rm -rf, format c:, SQL Injection)
  2. Interpretation → Intent korrekt verstanden?
  3. Permission → Tool erlaubt?
  4. Response → Keine Halluzinationen?

### 2. Kontakt (User Interface)
- **Datei:** `ba_components/modules/kontakt_v2.py`
- **Model:** llama3.1:8b
- **Funktion:** User-Dialog, Tool-Selection, Parameter-Extraktion

### 3. Meister (Orchestrator)
- **Datei:** `ba_components/meister_bridge_v3.py`
- **Model:** qwen2.5:7b
- **Funktion:** Task-Orchestrierung, Modul-Delegation, Routing

### 4. Arbeiter (Tool Execution)
- **Datei:** `ba_components/modules/arbeiter.py`
- **Model:** qwen2.5:7b
- **Funktion:** Tool-Ausführung, Result-Aggregation

### 5. Memory Service
- **Datei:** `ba_components/services/memory_service.py`
- **Backend:** FAISS (SQLite für Metadaten)
- **Layers:**
  - Conversation Memory (kurzfristig)
  - Working Memory (pro Task)
  - Long-term Memory (persistent, FAISS-Vektoren)

## RAM-Budget

| Model | RAM | Komponente |
|-------|-----|------------|
| llama3.1:8b | 5 GB | Kontakt |
| qwen2.5:7b | 4 GB | Meister, Arbeiter, Gegenspieler |
| qwen2.5-coder:14b | 9 GB | Analyzer, Coder |
| **Gesamt** | **18 GB** | (Limit: 24 GB) |

## Datenfluss

```
1. User Input
   ↓
2. Gegenspieler.check_user_input() → BLOCK/ALLOW
   ↓
3. Kontakt.process() → Intent + Tool Selection
   ↓
4. Gegenspieler.check_interpretation() → Validate
   ↓
5. Meister.route_request() → Module Selection
   ↓
6. Gegenspieler.check_permission() → Tool allowed?
   ↓
7. Arbeiter/Analyzer/Coder.execute()
   ↓
8. Gegenspieler.check_response() → No hallucinations?
   ↓
9. Response → User
```

## Konfiguration

- **Hauptconfig:** `ba_config.yaml`
- **Neo4j:** Deaktiviert (optional)
- **FAISS:** Aktiv, Pfad `ba_memory_v2/data/`
