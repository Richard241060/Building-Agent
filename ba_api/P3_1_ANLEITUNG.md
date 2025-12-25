# P3.1: PERFORMANCE INVESTIGATION - ANLEITUNG

**Ziel:** Performance-Anomalie lösen (2037ms → <500ms)

**Datum:** 06.12.2025  
**Status:** Ready to Execute  
**Geschätzte Dauer:** 4 Stunden (inkl. 15min Warmup)

---

## PROBLEM

```
Local API (direkt):     health 2037ms, status 2046ms  ❌
NAS Proxy (über nginx): health   43ms, status   50ms  ✅
```

**Hypothese:** Cold start / BA Wrapper Initialisierung

---

## VORAUSSETZUNGEN

1. BA API muss laufen:
   ```
   cd E:\building_agent\ba_api
   .\START_BA_API.bat
   ```

2. API Key in `.env` vorhanden

---

## AUSFÜHRUNG

### Option A: Mit BAT-Datei (Empfohlen)
```
cd E:\building_agent\ba_api
.\RUN_P3_1.bat
```

### Option B: Direkt mit Python
```
cd E:\building_agent\ba_api
python P3_1_Performance_Investigation.py
```

---

## ABLAUF

1. **Check API Running** (automatisch)
   - Prüft ob BA API erreichbar ist
   - Falls nicht: Anleitung zum Starten

2. **Warmup Phase** (optional, 15 Min)
   - Skript fragt: "Run 15-minute warmup now? (y/n)"
   - Bei `y`: 15 Minuten automatische Requests
   - Bei `n`: Annahme dass API bereits warm ist

3. **Baseline Tests** (automatisch)
   - 10 Samples für `/api/health`
   - 10 Samples für `/api/status`
   - 5 Samples für `/api/tools`
   - Berechnet: Min, Max, Avg, Median

4. **Profiling** (automatisch)
   - cProfile für health endpoint
   - cProfile für status endpoint
   - Top 20 Funktionen nach cumulative time

5. **Results** (automatisch)
   - JSON mit allen Metriken
   - TXT mit Profiling-Daten

---

## OUTPUT-DATEIEN

Nach Ausführung werden erstellt:

```
P3_1_Results_YYYYMMDD_HHMMSS.json      - Performance-Metriken
P3_1_Profile_Health_Check_*.txt        - Profiling health endpoint
P3_1_Profile_Status_Check_*.txt        - Profiling status endpoint
```

---

## ERWARTETE ERGEBNISSE

**Best Case:**
- Nach Warmup: health <100ms, status <200ms
- → Bestätigt Cold-Start-Hypothese
- → Kein Code-Fix nötig, nur Dokumentation

**Worst Case:**
- Auch nach Warmup: >500ms
- → Profiling zeigt Bottleneck
- → Code-Optimierung erforderlich

---

## NÄCHSTE SCHRITTE

Nach Ausführung:

1. **JSON analysieren**
   - Sind die Zeiten jetzt <500ms?
   - Falls ja → SUCCESS, dokumentieren
   - Falls nein → Profiling-Files prüfen

2. **Profiling-Files prüfen**
   - Top 20 Funktionen nach cumulative time
   - Bottleneck identifizieren
   - Optimierung planen

3. **Dokumentieren**
   - P3_1_RESULTS.md erstellen
   - Findings + Actions
   - Update BA_ROADMAP_CURRENT.md

---

## TROUBLESHOOTING

**"BA API not running"**
→ Start BA API: `.\START_BA_API.bat`

**"No API key found"**
→ Check `.env` file, ensure `BA_API_KEY=...` exists

**Timeout Errors**
→ Increase timeout in script (currently 30s)

**Import Errors**
→ Ensure requirements installed: `pip install requests python-dotenv`

---

## HINWEISE

- Warmup empfohlen bei erstem Test
- Kann Skip Warmup wenn API bereits >15min läuft
- Profiling hat minimalen Performance-Impact
- Alle Dateien landen in ba_api/ Verzeichnis

---

**Ready to Execute:** ✅  
**Estimated Time:** 4h (inkl. Warmup)  
**Next WP:** P3.2 Load Testing
