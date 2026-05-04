# 🌤️ Weather App API

A production-grade RESTful weather data API built with **FastAPI**, **SQLite**, and **Open-Meteo** (free, no API key required for core features).

## Features

- **Full CRUD** — Create, read, update, delete weather records with live or historical data
- **Free geocoding** — Resolve any city name, landmark, postal code, or GPS coordinates via Open-Meteo Geocoding API
- **Smart endpoint routing** — Automatically selects forecast vs. archive API based on date range
- **Multi-format export** — JSON, CSV, XML, Markdown, PDF
- **Enrichment endpoints** — YouTube videos, OSM maps, air quality data
- **Auto-generated docs** — Swagger UI at `/docs`, ReDoc at `/redoc`

---

## Quick Start

### 1. Clone & install

```bash
git clone <your-repo-url>
cd weather_app

python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate

pip install -r requirements.txt
```

### 2. Configure environment

```bash
cp .env.example .env
# Edit .env if needed (defaults work for SQLite + Open-Meteo)
```

### 3. Run database migrations

```bash
alembic upgrade head
```

### 4. Start the server

```bash
# Development
uvicorn app.main:app --reload --port 8000

# Production
gunicorn -k uvicorn.workers.UvicornWorker app.main:app --bind 0.0.0.0:8000
```

Visit **http://localhost:8000/docs** for the interactive API explorer.

---

## API Overview

### Weather Records (CRUD)

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/weather/` | Create a weather record |
| `GET` | `/weather/` | List records (filterable, paginated) |
| `GET` | `/weather/{id}` | Get a single record |
| `PUT` | `/weather/{id}` | Update a record |
| `DELETE` | `/weather/{id}` | Delete a record |

**Create example:**
```bash
curl -X POST http://localhost:8000/weather/ \
  -H "Content-Type: application/json" \
  -d '{
    "location_query": "Eiffel Tower",
    "date_start": "2026-04-20",
    "date_end": "2026-04-25",
    "notes": "Weekend trip"
  }'
```

**List with filters:**
```bash
curl "http://localhost:8000/weather/?location_query=Paris&page=1&page_size=10"
```

**Update location (triggers re-geocoding + re-fetch):**
```bash
curl -X PUT http://localhost:8000/weather/1 \
  -H "Content-Type: application/json" \
  -d '{"location_query": "London, UK"}'
```

---

### Export

```bash
# CSV
curl "http://localhost:8000/export/?format=csv" | jq -r '.content' > weather.csv

# PDF (base64-encoded)
curl "http://localhost:8000/export/?format=pdf" | jq -r '.content' | base64 -d > weather.pdf

# Filter by location
curl "http://localhost:8000/export/?format=json&location_id=1"
```

Supported formats: `json`, `csv`, `xml`, `markdown`, `pdf`

---

### Enrichment

```bash
# Map data (no API key needed)
curl http://localhost:8000/enrichment/1/map

# Air quality (no API key needed)
curl http://localhost:8000/enrichment/1/air-quality

# YouTube videos (requires YOUTUBE_API_KEY in .env)
curl http://localhost:8000/enrichment/1/youtube
```

---

### Location Search

```bash
curl "http://localhost:8000/locations/search?q=Berlin&count=5"
```

---

## Running Tests

```bash
pytest tests/ -v
```

Tests mock all external HTTP calls — no network or API keys required.

---

## Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `DATABASE_URL` | `sqlite:///./weather_app.db` | SQLAlchemy database URL |
| `YOUTUBE_API_KEY` | _(empty)_ | Optional: YouTube Data API v3 key |
| `APP_ENV` | `development` | Environment name |
| `LOG_LEVEL` | `INFO` | Python logging level |

---

## Project Structure

```
weather_app/
├── app/
│   ├── main.py              # FastAPI app + middleware
│   ├── config.py            # Pydantic settings
│   ├── database.py          # SQLAlchemy engine/session
│   ├── models.py            # ORM: Location, WeatherRecord, EnrichmentData
│   ├── schemas.py           # Pydantic request/response models
│   ├── routers/
│   │   ├── weather.py       # CRUD endpoints
│   │   ├── locations.py     # Geocoding search
│   │   ├── enrichment.py    # YouTube, map, air quality
│   │   └── export.py        # Multi-format export
│   ├── services/
│   │   ├── geocoding.py     # Open-Meteo geocoding client
│   │   ├── weather_api.py   # Open-Meteo weather/archive client
│   │   ├── youtube_api.py   # YouTube Data API v3 client
│   │   ├── map_service.py   # OpenStreetMap map builder
│   │   └── export_service.py# JSON/CSV/XML/MD/PDF export engine
│   └── utils/
│       ├── helpers.py       # WMO codes, GPS parsing, escaping
│       ├── validators.py    # Date range & location validation
│       └── exceptions.py   # Custom HTTP exceptions
├── alembic/                 # Database migrations
├── tests/                   # pytest test suite
├── requirements.txt
├── .env.example
└── README.md
```

---

## External APIs Used

| API | Purpose | Key Required |
|-----|---------|-------------|
| [Open-Meteo Geocoding](https://open-meteo.com/en/docs/geocoding-api) | Location resolution | No |
| [Open-Meteo Forecast](https://open-meteo.com/en/docs) | Current/forecast weather | No |
| [Open-Meteo Archive](https://open-meteo.com/en/docs/historical-weather-api) | Historical weather | No |
| [Open-Meteo Air Quality](https://open-meteo.com/en/docs/air-quality-api) | AQI / PM2.5 | No |
| [YouTube Data API v3](https://developers.google.com/youtube/v3) | Location videos | Yes (optional) |
| [OpenStreetMap](https://www.openstreetmap.org/) | Map embeds | No |
