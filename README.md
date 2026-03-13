# ReligiQuiz

Interaktive Quiz-App fuer den Unterricht. Generiert Quizfragen aus Markdown-Quellmaterial per LLM und liefert sie ueber ein responsives Web-Frontend aus.

## Architektur

```
Markdown-Quellmaterial
        |
  Admin-CLI (LLM-Generierung)
        |
     SQLite DB
        |
  FastAPI REST-API
        |
  Vanilla-JS Frontend (SPA)
```

**Backend:** Python 3.14, FastAPI, Pydantic, SQLite3
**Frontend:** Vanilla JS, CSS Custom Properties, kein Framework
**Containerisierung:** Docker + Docker Compose

## Schnellstart

### Mit Docker (empfohlen)

```bash
docker compose up --build
```

Oeffne http://localhost:8080 — Demo-Daten werden automatisch beim ersten Start generiert.

### Lokal

```bash
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# Demo-Daten generieren
python smoke_test_local_demo.py --db-path quiz.sqlite3 --keep-db

# Server starten
QUIZ_DB_PATH=quiz.sqlite3 python api_main.py
```

Oeffne http://localhost:8000

## Features

### Quiz-Flow
- **Multi-View SPA** — Landing → Kategorie → Buch/Kapitel-Auswahl → Quiz → Ergebnis
- **Multiple Choice & Freitext** — Zwei Fragetypen mit automatischer Auswertung
- **Keyboard Navigation** — A/B/C/D fuer Antworten, Enter/Backspace zum Navigieren
- **Falsche wiederholen** — Nach dem Ergebnis nur die falschen Fragen nochmal spielen
- **Confetti** — Partikeleffekt bei Ergebnissen >= 80%

### UI/UX
- **Dark Mode** — Toggle-Button, respektiert System-Praeferenz, persistiert in localStorage
- **Animationen** — Seitentransitionen, Stagger-Reveals, Selection-Pulse
- **Custom Range Slider** — Polierter Slider mit Floating-Bubble
- **Skeleton Loading** — Shimmer-Animation waehrend der Katalog laedt
- **Session-Verlauf** — Letzte Ergebnisse in localStorage gespeichert

### Backend
- **LLM-basierte Fragengenerierung** — Pluggable Provider (Mock fuer Demo, erweiterbar)
- **Review-Workflow** — Fragen durchlaufen pending → approved → active
- **Deterministische Auswahl** — Seeded Random fuer reproduzierbare Quiz-Sessions

## API-Endpunkte

| Methode | Route | Beschreibung |
|---------|-------|-------------|
| GET | `/api/v1/catalog` | Buecher, Kapitel und verfuegbare Fragen |
| POST | `/api/v1/quizzes` | Quiz-Session erstellen |
| POST | `/api/v1/quizzes/{id}/submit` | Antworten abgeben und auswerten |
| GET | `/health` | Health-Check |

## Tests

```bash
source venv/bin/activate
pytest
```

## Projektstruktur

```
api_main.py                 # FastAPI-Server + Endpunkte
persistence.py              # SQLite Read/Write Layer
llm_adapter.py              # LLM-Abstraktion + Datenmodelle
admin_generate_questions.py # Admin-CLI fuer Fragengenerierung
source_parser.py            # Markdown/YAML-Parser
source_validation.py        # Validierungsschicht
schema.sql                  # Datenbankschema
frontend/                   # Statisches Frontend (HTML, CSS, JS)
source-material/            # Markdown-Quellmaterial
test_*.py                   # Pytest-Testsuite
Dockerfile                  # Container-Image
docker-compose.yml          # Container-Orchestrierung
```
