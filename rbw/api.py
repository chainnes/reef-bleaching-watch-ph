"""FastAPI backend for Reef Bleaching Watch PH."""

from __future__ import annotations

from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from rbw.advisory import advise
from rbw.alerts import ALERT_COLORS, ALERT_EFFECTS, ALERT_LABELS, ALERT_ORDER
from rbw.config import AUTO_SEED, FRONTEND_DIR
from rbw.db import (
    fetch_alerts,
    fetch_latest_run,
    fetch_latest_status,
    fetch_site,
    fetch_timeseries,
    geojson_feature,
    log_advisory,
    session,
)
from rbw.pipeline import build_digest, ensure_seeded, run_pipeline
from rbw.webhooks import build_n8n_payload, maybe_dispatch_n8n


@asynccontextmanager
async def lifespan(_app: FastAPI):
    if AUTO_SEED:
        ensure_seeded()
    yield


app = FastAPI(
    title="Reef Bleaching Watch PH",
    description=(
        "GIS and remote-sensing platform for Philippine coral reef thermal stress "
        "and bleaching risk. Sample MVP metrics are synthetic."
    ),
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


class AdvisoryRequest(BaseModel):
    question: str = Field(min_length=1, max_length=2000)
    site_id: str | None = None


class PipelineRequest(BaseModel):
    dispatch_webhook: bool = False


def _status_or_404(site_id: str) -> dict[str, Any]:
    with session() as conn:
        site = fetch_site(conn, site_id)
        if not site:
            raise HTTPException(status_code=404, detail=f"Unknown site_id: {site_id}")
        rows = [row for row in fetch_latest_status(conn) if row["site_id"] == site_id]
    if not rows:
        raise HTTPException(status_code=404, detail=f"No status for site_id: {site_id}")
    return rows[0]


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "service": "reef-bleaching-watch-ph"}


@app.get("/api/methodology")
def methodology() -> dict[str, Any]:
    return {
        "hotspot": "HotSpot = SST - Maximum Monthly Mean (MMM) climatology.",
        "dhw": "Degree Heating Weeks accumulate HotSpot values >= 1 C over 12 weeks.",
        "classification": [
            {"level": level, "label": ALERT_LABELS[level], "effect": ALERT_EFFECTS[level], "color": ALERT_COLORS[level]}
            for level in ALERT_ORDER
        ],
        "source_inspiration": [
            "NOAA Coral Reef Watch 5 km Bleaching Alert Area product",
            "NASA ARSET marine remote sensing workflows",
        ],
        "sample_data": True,
    }


@app.get("/api/sites")
def list_sites() -> dict[str, Any]:
    with session() as conn:
        rows = fetch_latest_status(conn)
    return {"count": len(rows), "sites": rows, "sample_data": True}


@app.get("/api/sites/{site_id}")
def get_site(site_id: str) -> dict[str, Any]:
    return _status_or_404(site_id)


@app.get("/api/sites/{site_id}/timeseries")
def site_timeseries(site_id: str) -> dict[str, Any]:
    with session() as conn:
        site = fetch_site(conn, site_id)
        if not site:
            raise HTTPException(status_code=404, detail=f"Unknown site_id: {site_id}")
        series = fetch_timeseries(conn, site_id)
    return {"site_id": site_id, "name": site["name"], "series": series, "sample_data": True}


@app.get("/api/geojson")
def sites_geojson() -> dict[str, Any]:
    with session() as conn:
        rows = fetch_latest_status(conn)
    return {
        "type": "FeatureCollection",
        "features": [geojson_feature(row) for row in rows],
        "sample_data": True,
    }


@app.get("/api/alerts")
def list_alerts(latest_only: bool = True, actionable_only: bool = True) -> dict[str, Any]:
    with session() as conn:
        rows = fetch_alerts(conn, latest_only=latest_only)
    if actionable_only:
        rows = [row for row in rows if row.get("alert_level") != "no_stress"]
    return {"count": len(rows), "alerts": rows, "sample_data": True}


@app.get("/api/digest")
def digest() -> dict[str, Any]:
    with session() as conn:
        rows = fetch_latest_status(conn)
        run = fetch_latest_run(conn)
    payload = build_digest(rows)
    payload["pipeline_run"] = run
    return payload


@app.post("/api/pipeline/run")
def pipeline_run(body: PipelineRequest | None = None) -> dict[str, Any]:
    dispatch = bool(body.dispatch_webhook) if body else False
    result = run_pipeline(dispatch_webhook=dispatch)
    return {
        "run_id": result["run_id"],
        "sites_ingested": result["sites_ingested"],
        "observations_ingested": result["observations_ingested"],
        "alerts_written": result["alerts_written"],
        "digest": result["digest"],
        "webhook": result["webhook"],
    }


@app.get("/api/webhooks/n8n/preview")
def n8n_preview() -> dict[str, Any]:
    with session() as conn:
        rows = fetch_latest_status(conn)
    return build_n8n_payload(build_digest(rows))


@app.post("/api/webhooks/n8n/dispatch")
def n8n_dispatch() -> dict[str, Any]:
    preview = n8n_preview()
    return {"payload": preview, "result": maybe_dispatch_n8n(preview)}


@app.post("/api/advisory")
def advisory(body: AdvisoryRequest) -> dict[str, Any]:
    site = _status_or_404(body.site_id) if body.site_id else None
    with session() as conn:
        digest_payload = build_digest(fetch_latest_status(conn))
        result = advise(body.question, site=site, digest=digest_payload)
        log_advisory(conn, body.question, result["answer"], result["provider"], body.site_id)
    return result


@app.get("/")
def index() -> FileResponse:
    index_path = FRONTEND_DIR / "index.html"
    if not index_path.exists():
        raise HTTPException(status_code=404, detail="Frontend is not installed")
    return FileResponse(index_path)


if FRONTEND_DIR.exists():
    app.mount("/css", StaticFiles(directory=FRONTEND_DIR / "css"), name="css")
    app.mount("/js", StaticFiles(directory=FRONTEND_DIR / "js"), name="js")
    assets = FRONTEND_DIR / "assets"
    if assets.exists():
        app.mount("/assets", StaticFiles(directory=assets), name="assets")
