"""SQLite persistence for the local MVP."""

from __future__ import annotations

import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterator

from rbw import config
from rbw.config import SQL_DIR
from rbw.ingest import Observation, ReefSite


def utc_now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def connect(db_path: Path | None = None) -> sqlite3.Connection:
    path = Path(db_path or config.DB_PATH)
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


@contextmanager
def session(db_path: Path | None = None) -> Iterator[sqlite3.Connection]:
    conn = connect(db_path)
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db(db_path: Path | None = None) -> None:
    schema = (SQL_DIR / "sqlite_schema.sql").read_text(encoding="utf-8")
    with session(db_path) as conn:
        conn.executescript(schema)


def reset_db(db_path: Path | None = None) -> None:
    path = Path(db_path or config.DB_PATH)
    if path.exists():
        path.unlink()
    init_db(path)


def upsert_sites(conn: sqlite3.Connection, sites: list[ReefSite]) -> int:
    conn.executemany(
        """
        INSERT INTO reef_sites (
            site_id, name, region, province, municipality, mpa_status,
            latitude, longitude, mmm_c, notes, data_status, geom_geojson
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT(site_id) DO UPDATE SET
            name=excluded.name,
            region=excluded.region,
            province=excluded.province,
            municipality=excluded.municipality,
            mpa_status=excluded.mpa_status,
            latitude=excluded.latitude,
            longitude=excluded.longitude,
            mmm_c=excluded.mmm_c,
            notes=excluded.notes,
            data_status=excluded.data_status,
            geom_geojson=excluded.geom_geojson
        """,
        [
            (
                s.site_id,
                s.name,
                s.region,
                s.province,
                s.municipality,
                s.mpa_status,
                s.latitude,
                s.longitude,
                s.mmm_c,
                s.notes,
                s.data_status,
                s.geom_geojson,
            )
            for s in sites
        ],
    )
    return len(sites)


def upsert_observations(conn: sqlite3.Connection, observations: list[Observation]) -> int:
    conn.executemany(
        """
        INSERT INTO observations (
            site_id, observed_at, sst_c, mmm_c, hotspot_c, dhw_c_weeks,
            cadence, source, data_status
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT(site_id, observed_at) DO UPDATE SET
            sst_c=excluded.sst_c,
            mmm_c=excluded.mmm_c,
            hotspot_c=excluded.hotspot_c,
            dhw_c_weeks=excluded.dhw_c_weeks,
            cadence=excluded.cadence,
            source=excluded.source,
            data_status=excluded.data_status
        """,
        [
            (
                o.site_id,
                o.observed_at,
                o.sst_c,
                o.mmm_c,
                o.hotspot_c,
                o.dhw_c_weeks if o.dhw_c_weeks is not None else 0.0,
                o.cadence,
                o.source,
                o.data_status,
            )
            for o in observations
        ],
    )
    return len(observations)


def start_pipeline_run(conn: sqlite3.Connection, source_sites: str, source_observations: str) -> int:
    cur = conn.execute(
        """
        INSERT INTO pipeline_runs (started_at, status, source_sites, source_observations)
        VALUES (?, 'running', ?, ?)
        """,
        (utc_now(), source_sites, source_observations),
    )
    return int(cur.lastrowid)


def finish_pipeline_run(
    conn: sqlite3.Connection,
    run_id: int,
    status: str,
    sites_ingested: int,
    observations_ingested: int,
    alerts_written: int,
    notes: str | None = None,
) -> None:
    conn.execute(
        """
        UPDATE pipeline_runs
        SET finished_at=?, status=?, sites_ingested=?, observations_ingested=?,
            alerts_written=?, notes=?
        WHERE id=?
        """,
        (utc_now(), status, sites_ingested, observations_ingested, alerts_written, notes, run_id),
    )


def replace_alert_events(conn: sqlite3.Connection, events: list[dict[str, Any]], run_id: int) -> int:
    conn.execute("DELETE FROM alert_events")
    conn.executemany(
        """
        INSERT INTO alert_events (
            site_id, observed_at, sst_c, hotspot_c, dhw_c_weeks,
            alert_level, alert_label, effect, pipeline_run_id, created_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        [
            (
                e["site_id"],
                e["observed_at"],
                e["sst_c"],
                e["hotspot_c"],
                e["dhw_c_weeks"],
                e["alert_level"],
                e["alert_label"],
                e["effect"],
                run_id,
                utc_now(),
            )
            for e in events
        ],
    )
    return len(events)


def row_to_dict(row: sqlite3.Row | None) -> dict[str, Any] | None:
    if row is None:
        return None
    return {key: row[key] for key in row.keys()}


def fetch_sites(conn: sqlite3.Connection) -> list[dict[str, Any]]:
    rows = conn.execute("SELECT * FROM reef_sites ORDER BY name").fetchall()
    return [row_to_dict(row) for row in rows]  # type: ignore[misc]


def fetch_site(conn: sqlite3.Connection, site_id: str) -> dict[str, Any] | None:
    return row_to_dict(conn.execute("SELECT * FROM reef_sites WHERE site_id=?", (site_id,)).fetchone())


def fetch_timeseries(conn: sqlite3.Connection, site_id: str) -> list[dict[str, Any]]:
    rows = conn.execute(
        """
        SELECT o.*, a.alert_level, a.alert_label, a.effect
        FROM observations o
        LEFT JOIN alert_events a
          ON a.site_id = o.site_id AND a.observed_at = o.observed_at
        WHERE o.site_id=?
        ORDER BY o.observed_at
        """,
        (site_id,),
    ).fetchall()
    return [row_to_dict(row) for row in rows]  # type: ignore[misc]


def fetch_latest_status(conn: sqlite3.Connection) -> list[dict[str, Any]]:
    rows = conn.execute(
        """
        SELECT
            s.site_id, s.name, s.region, s.province, s.municipality, s.mpa_status,
            s.latitude, s.longitude, s.mmm_c, s.notes, s.data_status, s.geom_geojson,
            o.observed_at, o.sst_c, o.hotspot_c, o.dhw_c_weeks, o.cadence, o.source,
            a.alert_level, a.alert_label, a.effect
        FROM reef_sites s
        LEFT JOIN observations o
          ON o.site_id = s.site_id
         AND o.observed_at = (
            SELECT MAX(observed_at) FROM observations WHERE site_id = s.site_id
         )
        LEFT JOIN alert_events a
          ON a.site_id = s.site_id AND a.observed_at = o.observed_at
        ORDER BY s.name
        """
    ).fetchall()
    return [row_to_dict(row) for row in rows]  # type: ignore[misc]


def fetch_alerts(conn: sqlite3.Connection, latest_only: bool = True) -> list[dict[str, Any]]:
    if latest_only:
        rows = conn.execute(
            """
            SELECT a.*, s.name, s.region, s.province, s.latitude, s.longitude
            FROM alert_events a
            JOIN reef_sites s ON s.site_id = a.site_id
            WHERE a.observed_at = (
                SELECT MAX(observed_at) FROM alert_events WHERE site_id = a.site_id
            )
            ORDER BY a.dhw_c_weeks DESC, s.name
            """
        ).fetchall()
    else:
        rows = conn.execute(
            """
            SELECT a.*, s.name, s.region, s.province, s.latitude, s.longitude
            FROM alert_events a
            JOIN reef_sites s ON s.site_id = a.site_id
            ORDER BY a.observed_at DESC, s.name
            """
        ).fetchall()
    return [row_to_dict(row) for row in rows]  # type: ignore[misc]


def fetch_latest_run(conn: sqlite3.Connection) -> dict[str, Any] | None:
    return row_to_dict(
        conn.execute("SELECT * FROM pipeline_runs ORDER BY id DESC LIMIT 1").fetchone()
    )


def log_advisory(
    conn: sqlite3.Connection, question: str, answer: str, provider: str, site_id: str | None
) -> None:
    conn.execute(
        """
        INSERT INTO advisory_logs (created_at, site_id, question, answer, provider)
        VALUES (?, ?, ?, ?, ?)
        """,
        (utc_now(), site_id, question, answer, provider),
    )


def database_is_empty(conn: sqlite3.Connection) -> bool:
    row = conn.execute("SELECT COUNT(*) AS n FROM reef_sites").fetchone()
    return int(row["n"]) == 0


def geojson_feature(site: dict[str, Any]) -> dict[str, Any]:
    geometry = json.loads(site["geom_geojson"]) if site.get("geom_geojson") else {
        "type": "Point",
        "coordinates": [site["longitude"], site["latitude"]],
    }
    properties = {k: v for k, v in site.items() if k != "geom_geojson"}
    return {"type": "Feature", "geometry": geometry, "properties": properties}
