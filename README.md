# Reef Bleaching Watch PH

GIS and remote-sensing Full-Stack AI automation platform for monitoring Philippine coral reef thermal stress and bleaching risk. The MVP follows NOAA Coral Reef Watch heat-stress logic and NASA ARSET-style marine remote sensing workflows: ingest SST and Degree Heating Weeks (DHW), classify bleaching alerts, store events, publish an n8n-ready digest, and render an interactive map.

**Sample data in this repository is synthetic.** Place names and approximate coordinates are real; SST, HotSpot, and DHW values are generated so the platform runs with zero spend and no API keys.

## What the MVP does

- Ingests reef-site GeoJSON plus SST/DHW CSV or GeoJSON observations
- Runs an automated bleaching-alert pipeline using NOAA CRW Bleaching Alert Area rules
- Stores sites, observations, alerts, and pipeline runs in SQLite
- Ships a Supabase PostGIS schema for a later hosted deployment
- Serves a FastAPI backend and an HTML / vanilla JS Leaflet map
- Draws SST, HotSpot, and DHW charts and a national alert digest
- Answers conservation questions with an optional LLM and a deterministic offline fallback
- Emits n8n-compatible webhook payloads

## Architecture

```
data/sample/*.geojson|csv
        │
        ▼
 Python ingest + DHW / HotSpot pipeline
        │
        ├── SQLite (local MVP)
        ├── optional n8n webhook
        └── FastAPI
                │
                ├── /api/sites, /api/geojson, /api/digest, /api/alerts
                ├── /api/advisory  (OpenAI-compatible, Ollama, or fallback)
                └── static frontend (Leaflet map, Chart.js, advisory panel)

frontend/  →  Cloudflare Pages (static)
sql/supabase_postgis.sql  →  Supabase Postgres + PostGIS
```

Bleaching Alert Area classification (CRW 5 km v3.1):

| Level | Rule |
| --- | --- |
| No Stress | HotSpot ≤ 0 |
| Bleaching Watch | 0 < HotSpot < 1 |
| Bleaching Warning | HotSpot ≥ 1 and DHW < 4 |
| Alert Level 1 | HotSpot ≥ 1 and 4 ≤ DHW < 8 |
| Alert Level 2 | HotSpot ≥ 1 and 8 ≤ DHW < 12 |
| Alert Level 3 | HotSpot ≥ 1 and 12 ≤ DHW < 16 |
| Alert Level 4 | HotSpot ≥ 1 and 16 ≤ DHW < 20 |
| Alert Level 5 | HotSpot ≥ 1 and DHW ≥ 20 |

HotSpot = SST − Maximum Monthly Mean (MMM). DHW accumulates HotSpot values ≥ 1 °C over 12 weeks. If HotSpot is below 1 °C, residual DHW is not used for that day's alert class, matching CRW recovery logic.

## Quickstart

Python 3.11+ is required.

```bash
python3 -m pip install -r requirements.txt
python3 scripts/generate_sample_data.py
python3 scripts/run_pipeline.py
python3 -m uvicorn rbw.api:app --host 0.0.0.0 --port 8000
```

Open [http://127.0.0.1:8000](http://127.0.0.1:8000). The API seeds SQLite from `data/sample` on first start if the database is empty.

Run tests:

```bash
python3 -m pytest
```

## Sample reef sites

The generator writes clearly labeled synthetic records for:

- Tubbataha Reefs Natural Park
- Apo Reef Natural Park
- Anilao Reefs
- Verde Island Passage
- Bohol-Panglao Reefs
- El Nido-Bacuit Bay Reefs
- Apo Island Marine Sanctuary
- Puerto Galera Reefs
- Siargao Island Reefs
- Camiguin Island Reefs

Each file includes `data_status: synthetic_sample`.

## API

| Method | Path | Purpose |
| --- | --- | --- |
| GET | `/health` | Liveness |
| GET | `/api/sites` | Latest status for every site |
| GET | `/api/sites/{site_id}/timeseries` | SST / HotSpot / DHW history |
| GET | `/api/geojson` | Map layer |
| GET | `/api/digest` | National alert digest |
| GET | `/api/alerts` | Actionable latest alerts |
| POST | `/api/pipeline/run` | Re-run ingest and classification |
| POST | `/api/advisory` | Conservation advisory |
| GET | `/api/webhooks/n8n/preview` | n8n payload preview |
| GET | `/api/methodology` | Alert rules |

## Advisory assistant

`POST /api/advisory` uses, in order:

1. An OpenAI-compatible API if `OPENAI_API_KEY` is set
2. Local Ollama if `OLLAMA_HOST` is set
3. A deterministic English fallback that cites the selected site's alert level and recommended ranger actions

No key is required for the MVP.

## n8n

Payload shape is documented in [`n8n/bleaching_alert_payload.example.json`](n8n/bleaching_alert_payload.example.json). Set `N8N_WEBHOOK_URL` to dispatch automatically from the pipeline.

## Supabase PostGIS

Apply [`sql/supabase_postgis.sql`](sql/supabase_postgis.sql) in a Supabase project when you are ready to move off SQLite. The script enables PostGIS, creates geography columns and GIST indexes, turns on RLS, and grants public read access to the conservation layers.

The local MVP does not require a Supabase account.

## Cloudflare Pages

The frontend in `frontend/` is static HTML, CSS, and JavaScript.

- Build command: `exit 0`
- Output directory: `frontend`

Point the **API base** field in the UI at the FastAPI origin. FastAPI enables CORS for Pages deployments.

## Project layout

```
rbw/                 Python package: ingest, alerts, pipeline, API, advisory
frontend/            Leaflet map UI
data/sample/         Synthetic GeoJSON and CSV
sql/                 SQLite schema and Supabase PostGIS schema
n8n/                 Webhook payload example
scripts/             Sample generator and pipeline CLI
tests/               Automated tests
```

## License and data note

This MVP is a technical demonstration. Do not use the synthetic SST/DHW values for operational reef management decisions. For live monitoring, replace `data/sample` with documented satellite products and keep the same ingest schema.

---

## Portfolio summary

**Reef Bleaching Watch PH** is listed on [charlenecordero.com/portfolio](https://charlenecordero.com/portfolio) under **GIS & Remote Sensing**.

A satellite coral reef thermal-stress tracker for Philippine reefs.

- **Portfolio status:** Concept
- **Live demo:** None published yet
- **Portfolio tags:** Satellite data, Thermal stress, GIS
- **Note:** The portfolio lists this project as a concept. Any code in this repository is an early prototype or related groundwork, not a finished product.

## Tech stack

- Satellite data
- Thermal stress
- GIS

## Usage

1. Run the pipeline on the sample data.
2. Open the dashboard to see reef sites and alerts.

## Roadmap

- Connect live satellite sea-surface temperature data
- Public demo deployment

## Author

Charlene Cordero — [charlenecordero.com](https://charlenecordero.com) · [Portfolio](https://charlenecordero.com/portfolio) · GitHub [@chainnes](https://github.com/chainnes)
