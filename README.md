# TripCraft

AI-powered travel itinerary planner built with **FastAPI** (Python) and **React** (TypeScript). Enter any destination and get a day-by-day travel plan with interactive maps — powered entirely by free, open data.

## How It Works

1. **Geocode** the destination via [Nominatim](https://nominatim.openstreetmap.org/) (OpenStreetMap)
2. **Fetch** points of interest from the [Overpass API](https://overpass-api.de/) (OSM)
3. **Score & rank** places by data quality, Wikipedia notability, and category match
4. **Cluster** places into day-groups via k-means (scikit-learn)
5. **Sequence** stops per day using nearest-neighbor + 2-opt optimization
6. **Route** between stops via [OSRM](https://project-osrm.org/) (with haversine fallback)
7. **Describe** each stop from [Wikipedia](https://en.wikipedia.org/api/rest_v1/) summaries
8. **Display** the itinerary with an interactive Leaflet map

**No API keys required.** All data sources are free and open.

## Tech Stack

| Layer | Technology |
|-------|-----------|
| Backend | FastAPI, SQLAlchemy 2.0 (async), Pydantic v2, structlog |
| Frontend | React 18, TypeScript, Tailwind CSS, React Leaflet, React Query |
| Database | SQLite (via aiosqlite) |
| External APIs | Nominatim, Overpass, OSRM, Wikipedia REST API |
| Routing | OSRM public server (fallback: haversine estimation) |

## Project Structure

```
tourism/
├── app/                    # FastAPI backend
│   ├── api/                # API route handlers (geocode, itinerary, health)
│   ├── clients/            # External API clients (nominatim, overpass, osrm, wikipedia)
│   ├── core/               # Config, database, caching, logging, rate limiting
│   ├── models/             # SQLAlchemy ORM models
│   ├── schemas/            # Pydantic request/response schemas
│   ├── services/           # Business logic (scoring, clustering, sequencing, etc.)
│   └── main.py             # FastAPI app entry point
├── src/                    # React frontend
│   ├── api/                # API client
│   ├── components/         # React components
│   ├── pages/              # Page components (Landing, Itinerary, Saved)
│   └── types.ts            # TypeScript type definitions
├── tests/                  # Backend tests (pytest)
├── alembic/                # Database migrations
├── run.bat                 # One-click local startup (Windows)
├── pyproject.toml          # Python dependencies
├── package.json            # Node.js dependencies
└── vite.config.ts          # Vite + proxy config
```

## Quick Start

### Prerequisites

- **Python 3.11+** with `pip`
- **Node.js 18+** with `npm`

### Run Locally (Windows)

```bat
run.bat
```

This will:
1. Create a Python virtual environment and install backend dependencies
2. Run SQLite database migrations
3. Start the FastAPI backend on `http://localhost:8000`
4. Install frontend dependencies and start Vite on `http://localhost:5173`

### Run Manually

**Backend:**
```bash
python -m venv venv
venv\Scripts\activate
pip install -e ".[dev]"
alembic upgrade head
uvicorn app.main:app --reload --port 8000
```

**Frontend** (in a separate terminal):
```bash
npm install
npm run dev
```

Then open `http://localhost:5173`.

### Run Tests

```bash
# Backend (all tests mock external APIs — no network calls)
venv\Scripts\python -m pytest tests/ -v

# Frontend
npm test
```

## API Endpoints

| Method | Path | Description |
|--------|------|-------------|
| `POST` | `/api/geocode` | Geocode a destination name |
| `POST` | `/api/itinerary/generate` | Generate a new itinerary |
| `POST` | `/api/itinerary/save` | Save itinerary to database |
| `GET` | `/api/itinerary/{id}` | Fetch a saved itinerary |
| `PATCH` | `/api/itinerary/{id}/day/{n}/remove-stop` | Remove a stop |
| `POST` | `/api/itinerary/{id}/day/{n}/swap-stop` | Get swap alternatives |
| `GET` | `/api/health` | Health check |

Interactive API docs available at `http://localhost:8000/docs`.

## Configuration

All configuration is via environment variables (or `.env` file). See [`.env.example`](.env.example) for available options.

Key settings:
- `CORS_ORIGIN` — Frontend URL for CORS (default: `http://localhost:5173`)
- `APP_NAME` / `CONTACT_EMAIL` — Required by Nominatim usage policy
- `DATABASE_URL` — SQLAlchemy URL (default: SQLite)

## Design Decisions

- **No API keys required** — Uses only free, keyless public APIs
- **Rate limiting** — Token-bucket limiters respect each API's usage policy
- **Caching** — In-memory TTL cache (7-day default) avoids redundant API calls
- **Scoring** — Places scored by OSM data quality + Wikipedia notability (not user ratings, since OSM has none)
- **Graceful degradation** — OSRM failures fall back to haversine distance estimates

## License

MIT
