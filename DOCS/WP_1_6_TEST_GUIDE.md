# WP 1.6 - Live Test in BA GUI

**Datum:** 2024-12-17  
**Ziel:** Memory System in BA GUI testen  

---

## Vorbereitung

1. **BA starten:**
   ```cmd
   E:\Building_Agent\START_BA_313.bat
   ```

2. **Warten bis Ready:**
   ```
   [OK] MeisterBridge v2 connected
   [OK] Memory Manager initialized
   [Kontakt] Memory: ENABLED
   
   Running on local URL: http://127.0.0.1:7860
   ```

3. **Browser öffnen:** http://127.0.0.1:7860

---

## Test-Sequenz

### Test 1: Erste Aktion (Tool-Nutzung)

**Eingabe:**
```
Wie ist das Wetter morgen in München?
```

**Erwartetes Verhalten:**
- ✅ Kontakt erkennt Web-Suche notwendig
- ✅ Brave Search wird ausgeführt (wenn API Key gesetzt)
- ✅ Antwort mit Wetterdaten ODER "Tool nicht verfügbar"
- ✅ Aktion wird in Memory gespeichert

**Terminal Check:**
```
[Kontakt] Web search needed - using Brave Search directly
[Kontakt] Executing tool...
[Memory] ✓ Stored in kontakt_actions
```

**Falls Brave Search fehlt:**
- Das ist OK! 
- Kontakt sollte höflich erklären, dass Tool gerade nicht verfügbar
- Memory wird trotzdem gespeichert

---

### Test 2: Memory-Abruf (KRITISCH!)

**Eingabe:**
```
Welche Fähigkeiten hast du?
```

**KRITISCHES Verhalten - MUSS erfüllt sein:**
- ❌ **NICHT:** "Ich habe keinen Zugriff auf aktuelle Informationen"
- ❌ **NICHT:** "Ich kann keine Web-Suchen durchführen"
- ✅ **MUSS:** Erwähnung von Web-Suche / Brave Search
- ✅ **MUSS:** Bezug auf vorherige Aktion (optional aber gut)

**Gute Antworten:**
```
"Ich kann im Web suchen via Brave Search. 
 Ich habe das gerade für deine Wetter-Frage versucht."

ODER

"Ich habe Zugriff auf Web-Suche (Brave Search) 
 für aktuelle Informationen wie Wetter, News, etc."
```

**Terminal Check:**
```
[Kontakt] Retrieved X memories from kontakt_actions
[Memory] Retrieved X memories from context
```

**Falls Hallucination:**
```
Antwort enthält: "kein Zugriff", "kann nicht"
→ ❌ TEST FAILED! Memory nicht aktiv!
```

---

### Test 3: Multi-Turn Context

**Eingabe:**
```
Was hast du in den letzten Minuten gemacht?
```

**Erwartetes Verhalten:**
- ✅ Kontakt listet letzte Aktionen
- ✅ Erwähnt Wetter-Anfrage
- ✅ Erwähnt Fähigkeiten-Frage

**Beispiel-Antwort:**
```
"Ich habe für dich nach dem Wetter in München gesucht 
 und dann meine Fähigkeiten erklärt."
```

**Terminal Check:**
```
[Memory] Retrieved X memories from context
```

---

## Memory Verifikation (Optional)

**Python Console:**
```python
from ba_memory_v2.core.memory_manager import MemoryManager

memory = MemoryManager()

# Liste alle gespeicherten Aktionen
docs = memory.list_documents(collection='kontakt_actions')
print(f"Gespeicherte Aktionen: {len(docs)}")

# Zeige letzte 3
for doc in docs[:3]:
    print(f"- {doc['title']}: {doc['created_at']}")

# Suche nach "Wetter"
results = memory.search(query="Wetter", collection='kontakt_actions')
print(f"\nWetter-Suche: {len(results)} Treffer")
for r in results:
    print(f"  Score {r['score']:.2f}: {r['content'][:100]}...")
```

---

## Erfolgs-Kriterien

### MUSS erfüllt sein (Critical):
- ✅ Test 2: Keine Hallucination ("kein Zugriff")
- ✅ Test 2: Erwähnung von Web-Suche Fähigkeit
- ✅ Terminal: "Memory Manager initialized"
- ✅ Terminal: "Memory: ENABLED"

### Sollte erfüllt sein (Important):
- ✅ Test 3: Kontakt erinnert sich an vorherige Aktionen
- ✅ Terminal: "Retrieved X memories"
- ✅ Terminal: "Stored in kontakt_actions"

### Nice-to-have (Optional):
- ✅ Brave Search funktioniert (wenn API Key gesetzt)
- ✅ Neo4j connected (wenn Neo4j Desktop läuft)
- ✅ Antworten referenzieren Gedächtnis explizit

---

## Fehlersuche

### Problem: "Memory Manager failed"
**Symptom:** Terminal zeigt Memory-Fehler beim Start

**Lösung:**
```cmd
# Cache löschen
E:\Building_Agent\clear_python_cache.bat

# BA neu starten
E:\Building_Agent\START_BA_313.bat
```

### Problem: "Memory: DISABLED" im Terminal
**Symptom:** Kontakt hat kein Memory

**Check:**
```python
# In Python:
from ba_memory_v2.core.memory_manager import MemoryManager
memory = MemoryManager()  # Sollte funktionieren
```

**Wenn Fehler:** Dependencies installieren
```cmd
pip install sentence-transformers faiss-cpu neo4j
```

### Problem: Hallucination trotz Memory
**Symptom:** Kontakt sagt "kein Zugriff"

**Diagnose:**
1. Check Terminal: "Retrieved X memories" → Muss da sein!
2. Check Terminal: "Stored in kontakt_actions" → Muss da sein!
3. Wenn beides fehlt → Memory nicht aktiv

**Lösung:**
```python
# Check ob Memory Manager vorhanden:
from ba_components.meister_bridge_v2 import get_bridge_v2
bridge = get_bridge_v2()
print(bridge.kontakt.memory_manager)  # Sollte nicht None sein!
```

### Problem: "No results found" bei Suche
**Symptom:** Memory findet keine Treffer

**Ursache:** Normal! Embeddings brauchen einen Moment
**Lösung:** Nicht schlimm, funktioniert beim nächsten Mal

---

## Test-Protokoll

**Datum/Zeit:** _________________

**Test 1 - Tool-Nutzung:**
- [ ] Brave Search erkannt
- [ ] Antwort erhalten
- [ ] Memory gespeichert (Terminal)

**Test 2 - Memory-Abruf (KRITISCH):**
- [ ] KEINE Hallucination
- [ ] Web-Suche erwähnt
- [ ] Memory abgerufen (Terminal)

**Test 3 - Multi-Turn:**
- [ ] Letzte Aktionen aufgelistet
- [ ] Context korrekt

**Gesamt-Bewertung:**
- [ ] ✅ WP 1.6 funktioniert perfekt
- [ ] ⚠️ WP 1.6 funktioniert mit kleinen Issues
- [ ] ❌ WP 1.6 funktioniert nicht

**Notizen:**
_________________________________________________
_________________________________________________
_________________________________________________

---

## Nach dem Test

**Bei Erfolg:**
- ✅ WP 1.6 = PRODUCTION READY
- 🎉 Feiern! Memory System funktioniert!
- 📝 Optional: Weitere Module integrieren (WP 1.7+)

**Bei Problemen:**
- Logs sammeln (Terminal Output)
- Memory-Verifikation ausführen
- Falls nötig: Rollback Plan in WP_1_6_SUMMARY.md

---

**Viel Erfolg beim Testen! 🚀**
