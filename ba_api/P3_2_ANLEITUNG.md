# P3.2: LOAD TESTING & CAPACITY PLANNING - ANLEITUNG

**Status:** 🚀 IN PROGRESS  
**Date:** 07.12.2025  
**Estimated:** 6h, $0.25

---

## VORAUSSETZUNGEN

1. **BA API muss laufen:**
   ```
   cd E:\building_agent\ba_api
   .\START_BA_API.bat
   ```

2. **locust installieren:**
   ```
   pip install locust --break-system-packages
   ```
   (Automatisch beim ersten Run)

---

## AUSFÜHRUNG

### Option A: Quick Test (Empfohlen für Start)
**1 Minute, 10 User, schnelle Validation**
```
.\RUN_QUICK_LOAD_TEST.bat
```

### Option B: Interactive Web UI
**Manuell konfigurieren, Live-Monitoring**
```
.\RUN_LOAD_TEST.bat
```
- Browser öffnet: http://localhost:8089
- Users eingeben (z.B. 25)
- Spawn rate (z.B. 5)
- "Start swarming" klicken

### Option C: Automated Suite
**Alle 4 Tests automatisch (ca. 25 Minuten)**
```
.\RUN_ALL_LOAD_TESTS.bat
```

Tests:
1. Baseline: 10 users, 2 min
2. Normal: 25 users, 5 min
3. Peak: 50 users, 6 min
4. Stress: 100 users, 10 min

---

## TEST-SZENARIEN

### Scenario 1: Mixed Workload (BAAPIUser)
**Default User - simuliert reale Nutzung**
- Health Check: 10x (häufig)
- Status Check: 5x (medium)
- List Tools: 3x (selten)
- Chat: 1x (sehr selten, heavy)

### Scenario 2: Monitoring (HealthCheckOnly)
**Nur Health Checks - Monitoring-System**
- Konstant jede Sekunde
- Minimale Last

### Scenario 3: Dashboard (StatusCheckUser)
**Status + Tools - Dashboard-User**
- Status Check: 3x
- List Tools: 1x
- Pause 2-5s

### Scenario 4: AI Assistant (ChatUser)
**Chat-fokussiert - Konversation**
- Multi-turn Chat
- History Management
- Pause 5-15s (realistisch)

---

## LOAD SHAPES

Vordefinierte Last-Muster (in P3_2_locustfile.py):

### BaselineLoadShape
- 10 users konstant
- 2 Minuten
- Baseline etablieren

### NormalLoadShape
- Ramp-up zu 25 users in 1 min
- Hold 4 min bei 25 users
- Normale Operation

### PeakLoadShape
- Ramp-up zu 50 users in 1 min
- Hold 5 min bei 50 users
- Spitzenzeiten

### StressTestShape
- Ramp-up zu 100 users in 2 min
- Hold 8 min bei 100 users
- Breaking Point finden

### SpikeTestShape
- Instant 75 users
- Hold 5 min
- Sudden Traffic Spike

**Load Shape aktivieren:**
```
locust -f P3_2_locustfile.py --host=http://127.0.0.1:8000 --shape=NormalLoadShape
```

---

## METRIKEN

### Was gemessen wird:
- **Response Time:** Min, Avg, Max, P50, P90, P99
- **Request Rate:** Requests/second
- **Error Rate:** Failed requests %
- **Throughput:** Total requests
- **Concurrent Users:** Active users

### Success Criteria:
| Endpoint | P99 Latency | Error Rate | Throughput |
|----------|-------------|------------|------------|
| /health | <100ms | <0.1% | 1000+ req/min |
| /status | <200ms | <1% | 500+ req/min |
| /tools | <500ms | <1% | 100+ req/min |
| /chat | <15s | <5% | 10+ req/min |

---

## RESULTS

Nach jedem Test:

### HTML Report
```
load_test_results\{test_type}_{timestamp}.html
```
Enthält:
- Charts (Response Time, Request Rate)
- Statistics Table
- Failures
- Exceptions

### CSV Files
```
load_test_results\{test_type}_{timestamp}_stats.csv
load_test_results\{test_type}_{timestamp}_stats_history.csv  
load_test_results\{test_type}_{timestamp}_failures.csv
```

---

## ANALYSE

### Zu beachten:

1. **Response Time Distribution**
   - P50: Median (typischer User)
   - P99: Worst case (garantiert)
   - Max: Ausreißer

2. **Request Rate**
   - Stetig oder schwankend?
   - Throughput-Limits?

3. **Error Rate**
   - Bei welcher Last steigen Fehler?
   - Welche Endpoints betroffen?

4. **Resource Usage**
   - CPU, Memory während Test monitoren
   - Task Manager / Resource Monitor

### Capacity Planning:

**Fragen beantworten:**
- Wie viele concurrent users sind möglich?
- Wo ist der Breaking Point?
- Welche Endpoints sind Bottlenecks?
- Brauchen wir Scaling?

---

## TROUBLESHOOTING

**"BA API not running"**
→ Start: `.\START_BA_API.bat`

**"ModuleNotFoundError: locust"**
→ Install: `pip install locust --break-system-packages`

**Hohe Error Rate**
→ Prüfe API Logs, reduziere User Count

**Timeout Errors**
→ Erhöhe Timeout in locustfile (Chat: 120s)

**Connection Errors**
→ Prüfe ob 127.0.0.1:8000 erreichbar

---

## NÄCHSTE SCHRITTE

Nach Tests:

1. **Analyse Results**
   - HTML Reports öffnen
   - Metriken auswerten
   - Bottlenecks identifizieren

2. **Dokumentation**
   - Findings in P3_2_RESULTS.md
   - Capacity Recommendations
   - Optimization Targets

3. **Roadmap Update**
   - P3.2 → DONE
   - Update BA_ROADMAP_CURRENT.md
   - Ready for P3.3

---

## QUICK COMMANDS

```bash
# Quick Test (1 min)
.\RUN_QUICK_LOAD_TEST.bat

# Interactive
.\RUN_LOAD_TEST.bat

# Full Suite
.\RUN_ALL_LOAD_TESTS.bat

# Custom Run
locust -f P3_2_locustfile.py --host=http://127.0.0.1:8000 --users 50 --spawn-rate 10 --run-time 5m --headless
```

---

**Ready to Execute:** ✅  
**Estimated Duration:** 
- Quick Test: 1 min
- Full Suite: 25 min
- Analysis: 30 min

**Next WP:** P3.3 BA Tools Integration
