# API Key Management System

## Übersicht

Dieses Projekt implementiert ein robustes API Key Management System mit folgenden Kernfunktionen:

- Generierung und Verwaltung von API-Schlüsseln
- Authentifizierung und Autorisierung
- Nutzungsverfolgung
- Ratenlimitierung
- Admin-Verwaltung

## Installation

### Voraussetzungen

- Python 3.9+
- PostgreSQL
- pip

### Schritte

1. Repository klonen:
```bash
git clone <repository-url>
cd ba_api
```

2. Virtuelle Umgebung erstellen:
```bash
python -m venv venv
source venv/bin/activate  # Unix
venv\Scripts\activate  # Windows
```

3. Abhängigkeiten installieren:
```bash
pip install -r requirements.txt
```

4. Umgebungsvariablen konfigurieren:
- Kopiere `.env.example` zu `.env`
- Passe Konfigurationen an (Datenbank, Secrets)

5. Datenbank initialisieren:
```bash
# Entsprechende Migrationsbefehle
```

6. Anwendung starten:
```bash
uvicorn main:app --reload
```

## Usage

### API-Schlüssel generieren

```python
# Neuen API-Schlüssel erstellen
POST /api/keys
{
    "name": "Mein Projekt",
    "tier": "standard"
}

# Antwort
{
    "api_key": "sk_...",
    "key_id": "..."
}
```

### Nutzungsverfolgung

- Automatische Tracking von API-Aufrufen
- Statistiken pro Schlüssel
- Limitierung basierend auf Nutzungsplan

### Authentifizierung

- API-Schlüssel im Header: `Authorization: Bearer sk_...`
- Überprüfung von Berechtigungen
- Unterschiedliche Zugriffsebenen

## API-Endpunkte

### Schlüsselverwaltung
- `POST /api/keys`: Neuen Schlüssel erstellen
- `GET /api/keys`: Schlüssel auflisten
- `DELETE /api/keys/{key_id}`: Schlüssel widerrufen

### Nutzungstracking
- `GET /api/usage`: Nutzungsstatistiken
- `GET /api/usage/{key_id}`: Schlüssel-spezifische Statistiken

## Sicherheitsmerkmale

- Verschlüsselte Speicherung
- Rate Limiting
- Aktivitäts-Logging
- Automatische Schlüssel-Rotation

## Konfiguration

Wichtige Konfigurationsparameter in `.env`:
- `DATABASE_URL`
- `SECRET_KEY`
- `API_KEY_PREFIX`
- `RATE_LIMIT_REQUESTS`
- `RATE_LIMIT_PERIOD`

## Entwicklung

### Testen
```bash
pytest
```

### Debugging
- Detaillierte Logs
- Fehlerbehandlung
- Monitoring-Endpunkte

## Lizenz

[Entsprechende Lizenz]

## Kontakt

[Kontaktinformationen]