"""Automated bleaching-alert pipeline."""

from __future__ import annotations

from collections import defaultdict
from pathlib import Path
from typing import Any

from rbw.alerts import accumulate_dhw_daily, accumulate_dhw_weekly, assess, is_actionable
from rbw.config import SAMPLE_OBS_CSV, SAMPLE_SITES_GEOJSON
from rbw.db import (
    database_is_empty,
    fetch_latest_status,
    finish_pipeline_run,
    init_db,
    replace_alert_events,
    session,
    start_pipeline_run,
    upsert_observations,
    upsert_sites,
)
from rbw.ingest import Observation, ReefSite, index_sites, parse_observations, parse_sites_geojson
from rbw.webhooks import build_n8n_payload, maybe_dispatch_n8n


def _recompute_dhw(observations: list[Observation]) -> list[Observation]:
    grouped: dict[str, list[Observation]] = defaultdict(list)
    for obs in observations:
        grouped[obs.site_id].append(obs)

    recomputed: list[Observation] = []
    for site_obs in grouped.values():
        ordered = sorted(site_obs, key=lambda item: item.observed_at)
        hotspots = [item.hotspot_c for item in ordered]
        cadence = ordered[0].cadence if ordered else "weekly"
        for idx, item in enumerate(ordered):
            series = hotspots[: idx + 1]
            dhw = (
                accumulate_dhw_daily(series)
                if cadence == "daily"
                else accumulate_dhw_weekly(series)
            )
            recomputed.append(
                Observation(
                    site_id=item.site_id,
                    observed_at=item.observed_at,
                    sst_c=item.sst_c,
                    mmm_c=item.mmm_c,
                    hotspot_c=item.hotspot_c,
                    dhw_c_weeks=dhw,
                    cadence=item.cadence,
                    source=item.source,
                    data_status=item.data_status,
                )
            )
    return recomputed


def _alert_events(observations: list[Observation]) -> list[dict[str, Any]]:
    events: list[dict[str, Any]] = []
    for obs in observations:
        assessment = assess(obs.hotspot_c, obs.dhw_c_weeks or 0.0)
        events.append(
            {
                "site_id": obs.site_id,
                "observed_at": obs.observed_at,
                "sst_c": obs.sst_c,
                "hotspot_c": assessment.hotspot_c,
                "dhw_c_weeks": assessment.dhw_c_weeks,
                "alert_level": assessment.alert_level,
                "alert_label": assessment.alert_label,
                "effect": assessment.effect,
            }
        )
    return events


def build_digest(status_rows: list[dict[str, Any]]) -> dict[str, Any]:
    counts: dict[str, int] = defaultdict(int)
    for row in status_rows:
        counts[row.get("alert_level") or "no_stress"] += 1
    ranked = sorted(
        status_rows,
        key=lambda row: (
            -(row.get("dhw_c_weeks") or 0),
            row.get("name") or "",
        ),
    )
    highest = ranked[0] if ranked else None
    actionable = [row for row in ranked if is_actionable(row.get("alert_level") or "no_stress")]
    observed_at = max((row.get("observed_at") or "") for row in status_rows) if status_rows else None
    return {
        "title": "Philippine coral reef bleaching heat-stress digest",
        "observed_at": observed_at,
        "site_count": len(status_rows),
        "actionable_count": len(actionable),
        "counts_by_level": dict(counts),
        "highest_risk_site": highest,
        "sites": ranked,
        "sample_data": all((row.get("data_status") == "synthetic_sample") for row in status_rows)
        if status_rows
        else True,
        "methodology": (
            "Classifications follow NOAA Coral Reef Watch Bleaching Alert Area rules: "
            "HotSpot = SST - MMM; DHW accumulates HotSpot >= 1 C over 12 weeks."
        ),
    }


def run_pipeline(
    sites_path: Path | None = None,
    observations_path: Path | None = None,
    db_path: Path | None = None,
    dispatch_webhook: bool = False,
) -> dict[str, Any]:
    sites_file = Path(sites_path or SAMPLE_SITES_GEOJSON)
    obs_file = Path(observations_path or SAMPLE_OBS_CSV)

    init_db(db_path)
    sites: list[ReefSite] = parse_sites_geojson(sites_file)
    observations = parse_observations(obs_file)
    known = index_sites(sites)
    unknown = sorted({obs.site_id for obs in observations if obs.site_id not in known})
    if unknown:
        raise ValueError(f"Observations reference unknown site_id values: {', '.join(unknown)}")

    observations = _recompute_dhw(observations)
    events = _alert_events(observations)

    with session(db_path) as conn:
        run_id = start_pipeline_run(conn, str(sites_file), str(obs_file))
        try:
            n_sites = upsert_sites(conn, sites)
            n_obs = upsert_observations(conn, observations)
            n_alerts = replace_alert_events(conn, events, run_id)
            finish_pipeline_run(conn, run_id, "success", n_sites, n_obs, n_alerts)
        except Exception as exc:
            finish_pipeline_run(conn, run_id, "failed", 0, 0, 0, notes=str(exc))
            raise
        status_rows = fetch_latest_status(conn)
        digest = build_digest(status_rows)

    payload = build_n8n_payload(digest)
    webhook_result = maybe_dispatch_n8n(payload) if dispatch_webhook else {"dispatched": False}
    return {
        "run_id": run_id,
        "sites_ingested": n_sites,
        "observations_ingested": n_obs,
        "alerts_written": n_alerts,
        "digest": digest,
        "n8n_payload": payload,
        "webhook": webhook_result,
    }


def ensure_seeded(db_path: Path | None = None) -> None:
    init_db(db_path)
    with session(db_path) as conn:
        empty = database_is_empty(conn)
    if empty:
        run_pipeline(db_path=db_path, dispatch_webhook=False)
