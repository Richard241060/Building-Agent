# Claude.ai Projekt-Chat Exporter

## Übersicht

Exportiert **ALLE Conversations** aus deinen Claude.ai Projekten:
- **Projekt #15**: "Programmier-Agent"
- **Projekt #16**: "Progammierende, lokale KI"

Nutzt Browser-Automatisierung (Playwright) um die Claude.ai Web-API anzuzapfen.

---

## Voraussetzungen

✅ Python 3.10 oder höher  
✅ Aktive Claude.ai Session (du musst eingeloggt sein)  
✅ ~150 MB freier Speicher für Chromium  
✅ Internet-Verbindung

---

## Installation (Einmalig)

### Schritt 1: Dateien vorbereiten

Kopiere diese Dateien nach `E:\Building_Agent\tools\`:
- `export_project_chats.py`
- `setup_playwright.ps1`

### Schritt 2: Playwright installieren

```powershell
cd E:\Building_Agent\tools
.\setup_playwright.ps1
```

**Was passiert:**
1. Playwright Python-Paket wird installiert (~5 MB)
2. Chromium-Browser wird heruntergeladen (~120 MB)
3. Dauert 2-3 Minuten

**Bei Fehlern:**
- Stelle sicher, dass Python im PATH ist
- Eventuell: `pip install --upgrade pip` vorher ausführen

---

## Export durchführen

### Schritt 1: Script starten

```powershell
cd E:\Building_Agent\tools
python export_project_chats.py
```

### Schritt 2: Browser-Interaktion

Ein Chromium-Browser öffnet sich automatisch.

**Falls Login erforderlich:**
1. Browser zeigt Claude.ai Login-Seite
2. Logge dich **MANUELL** ein (90 Sekunden Zeit)
3. Script fährt automatisch fort

**Falls bereits eingeloggt:**
- Script startet sofort mit dem Export
- Kein manueller Eingriff nötig

### Schritt 3: Export läuft

Du siehst im Terminal:

```
==================================================
Projekt #15: Programmier-Agent
UUID: 019a4ef5-25b8-74f8-a155-075b3f8b457d
==================================================

Navigiere zu https://claude.ai/project/...
Führe Export-Script aus...
✅ 47 Conversations gefunden
  Exportiert: 10/47
  Exportiert: 20/47
  ...
✅ Projekt #15 abgeschlossen: 47 Chats

==================================================
Projekt #16: Progammierende, lokale KI
UUID: 019a5ab8-9f4b-702c-8646-6b06d21b5c59
==================================================
...
```

### Schritt 4: Fertig

Nach 2-5 Minuten siehst du:

```
==================================================
✅ EXPORT ABGESCHLOSSEN
==================================================

Gesamt: 94 Conversations aus 2 Projekten
  - Programmier-Agent: 47 Chats
  - Progammierende, lokale KI: 47 Chats

Output: project_chats.tar.gz
```

---

## Ausgabe-Format

### Archiv-Struktur

```
project_chats.tar.gz
├── INDEX.json                              # Gesamt-Übersicht
├── 2025-11-04_Chat_Name_1.md
├── 2025-11-05_Chat_Name_2.md
└── ...
```

### Markdown-Format (Beispiel)

```markdown
# Arbeitsplan basierend auf Handover-Datei

**Projekt:** Programmier-Agent
**UUID:** abc-123-...
**Created:** 2025-11-04
**Updated:** 2025-12-03
**Messages:** 127

---

## 👤 User (2025-11-04T09:15:23)

Lies bitte die Handover-Datei und erstelle einen Plan...

## 🤖 Claude (2025-11-04T09:15:45)

Ich analysiere die Handover-Datei...
```

### INDEX.json (Beispiel)

```json
[
  {
    "filename": "2025-11-04_Arbeitsplan.md",
    "uuid": "abc-123-...",
    "name": "Arbeitsplan basierend auf Handover-Datei",
    "created": "2025-11-04",
    "messages": 127,
    "project": "Programmier-Agent"
  }
]
```

---

## Installation in BA

### Entpacken

```powershell
cd E:\Building_Agent\data\chats
tar -xzf project_chats.tar.gz
Move-Item all_project_chats\* . -Force
Remove-Item all_project_chats -Recurse
```

### Verifizieren

```powershell
# Anzahl Dateien zählen
(Get-ChildItem *.md).Count

# Index prüfen
Get-Content INDEX.json | ConvertFrom-Json | Measure-Object
```

---

## Troubleshooting

### Problem: "Module 'playwright' not found"

**Lösung:**
```powershell
pip install playwright
python -m playwright install chromium
```

### Problem: Browser startet nicht

**Lösung 1 - Headless Mode:**
Ändere in `export_project_chats.py` Zeile 175:
```python
headless=False,  # → auf True setzen
```

**Lösung 2 - Manuelle Browser-Installation:**
```powershell
python -m playwright install chromium --with-deps
```

### Problem: "Timeout beim Laden"

**Normal** - Script versucht trotzdem fortzufahren.  
Falls es komplett hängt:
1. Browser manuell schließen
2. Script mit Strg+C abbrechen
3. Nochmal starten

### Problem: Login-Schleife

Falls das Script immer wieder Login verlangt:

**Lösung:**
```powershell
# Lösche Session-Daten
Remove-Item -Recurse $env:USERPROFILE\.playwright_claude_session
# Starte neu
python export_project_chats.py
```

### Problem: "No conversations found"

Mögliche Ursachen:
1. **Projekt ist leer** (normal bei neuen Projekten)
2. **Falsche UUID** → Prüfe in `export_project_chats.py` Zeile 12-21
3. **API-Änderung** → GitHub Issue erstellen

---

## Technische Details

### Wie funktioniert es?

1. **Playwright** startet echten Chromium-Browser
2. Browser nutzt deine **bestehende Login-Session**
3. Script navigiert zu `/project/{uuid}`
4. **JavaScript-Injection** ruft interne API auf:
   ```
   GET /api/organizations/{org}/chat_conversations?project_uuid={uuid}
   ```
5. Response wird zu Markdown konvertiert

### Warum kein offizieller Export?

Anthropic exportiert **nur freie Chats**, keine Projekt-Conversations.  
Das ist bewusst so designed (Datenschutz/Sicherheit).

Dieses Tool nutzt die **gleiche API** wie die Web-App - daher legal.

### Rate Limiting?

Bei **100+ Conversations** kann Export 10-15 Minuten dauern.  
Claude.ai hat Rate-Limits (~10 Requests/Sekunde).

Das Script macht automatisch Pausen zwischen Projekten.

---

## Sicherheit

⚠️ **Wichtig:**
- Script läuft **lokal** auf deinem PC
- Keine Daten verlassen deinen Computer
- Session-Cookies bleiben in `~/.playwright_claude_session`
- **Teile diese Dateien NIE** (enthalten Login-Tokens!)

### Session-Daten löschen

Nach dem Export (optional):
```powershell
Remove-Item -Recurse $env:USERPROFILE\.playwright_claude_session
```

---

## Updates

### Projekt hinzufügen

Editiere `export_project_chats.py` Zeile 12-21:

```python
PROJECTS = [
    {
        'id': 15,
        'name': 'Programmier-Agent',
        'uuid': '019a4ef5-25b8-74f8-a155-075b3f8b457d'
    },
    {
        'id': 17,  # NEUE PROJEKT-ID
        'name': 'Neues Projekt',
        'uuid': '019xxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx'  # UUID von claude.ai URL
    }
]
```

UUID findest du in der Browser-URL:
```
https://claude.ai/project/019xxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx
                         ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
```

---

## Nächste Schritte

Nach erfolgreichem Export:

1. ✅ Basis-Chats (288 DE/EN) → bereits erledigt
2. ✅ Projekt-Chats → mit diesem Tool
3. ⏳ **TODO**: BA Search-Tool implementieren
   - Volltextsuche über alle Markdown-Dateien
   - Semantic Search via Embeddings
   - Integration in BA Tools

---

## Support

Bei Problemen:
1. Prüfe Troubleshooting-Sektion oben
2. Logs im Terminal prüfen
3. Browser-Console öffnen (F12) für JavaScript-Errors
4. GitHub Issue beim Original-Tool: withLinda/claude-project-conversations-exporter
