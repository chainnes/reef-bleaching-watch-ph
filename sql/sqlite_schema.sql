-- Reef Bleaching Watch PH — SQLite schema for the local MVP.

PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS pipeline_runs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    started_at TEXT NOT NULL,
    finished_at TEXT,
    status TEXT NOT NULL,
    sites_ingested INTEGER NOT NULL DEFAULT 0,
    observations_ingested INTEGER NOT NULL DEFAULT 0,
    alerts_written INTEGER NOT NULL DEFAULT 0,
    source_sites TEXT,
    source_observations TEXT,
    notes TEXT
);

CREATE TABLE IF NOT EXISTS reef_sites (
    site_id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    region TEXT NOT NULL,
    province TEXT NOT NULL,
    municipality TEXT,
    mpa_status TEXT,
    latitude REAL NOT NULL,
    longitude REAL NOT NULL,
    mmm_c REAL NOT NULL,
    notes TEXT,
    data_status TEXT NOT NULL DEFAULT 'synthetic_sample',
    geom_geojson TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS observations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    site_id TEXT NOT NULL REFERENCES reef_sites(site_id) ON DELETE CASCADE,
    observed_at TEXT NOT NULL,
    sst_c REAL NOT NULL,
    mmm_c REAL NOT NULL,
    hotspot_c REAL NOT NULL,
    dhw_c_weeks REAL NOT NULL,
    cadence TEXT NOT NULL DEFAULT 'weekly',
    source TEXT NOT NULL,
    data_status TEXT NOT NULL DEFAULT 'synthetic_sample',
    UNIQUE (site_id, observed_at)
);

CREATE TABLE IF NOT EXISTS alert_events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    site_id TEXT NOT NULL REFERENCES reef_sites(site_id) ON DELETE CASCADE,
    observed_at TEXT NOT NULL,
    sst_c REAL NOT NULL,
    hotspot_c REAL NOT NULL,
    dhw_c_weeks REAL NOT NULL,
    alert_level TEXT NOT NULL,
    alert_label TEXT NOT NULL,
    effect TEXT NOT NULL,
    pipeline_run_id INTEGER REFERENCES pipeline_runs(id),
    created_at TEXT NOT NULL,
    UNIQUE (site_id, observed_at)
);

CREATE TABLE IF NOT EXISTS advisory_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    created_at TEXT NOT NULL,
    site_id TEXT,
    question TEXT NOT NULL,
    answer TEXT NOT NULL,
    provider TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS observations_site_id_idx ON observations (site_id);
CREATE INDEX IF NOT EXISTS observations_observed_at_idx ON observations (observed_at);
CREATE INDEX IF NOT EXISTS alert_events_site_id_idx ON alert_events (site_id);
CREATE INDEX IF NOT EXISTS alert_events_alert_level_idx ON alert_events (alert_level);
CREATE INDEX IF NOT EXISTS alert_events_observed_at_idx ON alert_events (observed_at);
CREATE INDEX IF NOT EXISTS advisory_logs_site_id_idx ON advisory_logs (site_id);
