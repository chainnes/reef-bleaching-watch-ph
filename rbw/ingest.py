"""Ingest reef-site GeoJSON and SST/DHW tabular or GeoJSON observations."""

from __future__ import annotations

import csv
import json
from dataclasses import dataclass
from datetime import date, datetime
from pathlib import Path
from typing import Any, Iterable

from rbw.alerts import compute_hotspot


class IngestError(ValueError):
    """Raised when source data cannot be parsed or validated."""


@dataclass(frozen=True)
class ReefSite:
    site_id: str
    name: str
    region: str
    province: str
    municipality: str | None
    mpa_status: str | None
    latitude: float
    longitude: float
    mmm_c: float
    notes: str | None
    data_status: str
    geom_geojson: str


@dataclass(frozen=True)
class Observation:
    site_id: str
    observed_at: str
    sst_c: float
    mmm_c: float
    hotspot_c: float
    dhw_c_weeks: float | None
    cadence: str
    source: str
    data_status: str


def _as_float(value: Any, field: str) -> float:
    try:
        return float(value)
    except (TypeError, ValueError) as exc:
        raise IngestError(f"Invalid numeric value for {field}: {value!r}") from exc


def _as_date(value: Any) -> str:
    if isinstance(value, datetime):
        return value.date().isoformat()
    if isinstance(value, date):
        return value.isoformat()
    text = str(value).strip()
    for fmt in ("%Y-%m-%d", "%Y/%m/%d", "%d-%m-%Y"):
        try:
            return datetime.strptime(text[:10], fmt).date().isoformat()
        except ValueError:
            continue
    raise IngestError(f"Invalid observation date: {value!r}")


def _require(props: dict[str, Any], *keys: str) -> Any:
    for key in keys:
        if key in props and props[key] not in (None, ""):
            return props[key]
    raise IngestError(f"Missing required field; expected one of {keys}")


def load_geojson(path: Path) -> dict[str, Any]:
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise IngestError(f"File not found: {path}") from exc
    except json.JSONDecodeError as exc:
        raise IngestError(f"Invalid GeoJSON in {path}: {exc}") from exc
    if payload.get("type") != "FeatureCollection":
        raise IngestError(f"{path} must be a GeoJSON FeatureCollection")
    return payload


def parse_sites_geojson(path: Path) -> list[ReefSite]:
    payload = load_geojson(path)
    sites: list[ReefSite] = []
    for feature in payload.get("features", []):
        props = feature.get("properties") or {}
        geom = feature.get("geometry") or {}
        if geom.get("type") != "Point":
            raise IngestError("Reef site geometry must be a Point")
        coords = geom.get("coordinates") or []
        if len(coords) < 2:
            raise IngestError("Reef site Point is missing coordinates")
        lon, lat = _as_float(coords[0], "longitude"), _as_float(coords[1], "latitude")
        site = ReefSite(
            site_id=str(_require(props, "site_id", "id")),
            name=str(_require(props, "name")),
            region=str(_require(props, "region")),
            province=str(_require(props, "province")),
            municipality=props.get("municipality"),
            mpa_status=props.get("mpa_status"),
            latitude=lat,
            longitude=lon,
            mmm_c=_as_float(_require(props, "mmm_c", "mmm"), "mmm_c"),
            notes=props.get("notes"),
            data_status=str(props.get("data_status") or "synthetic_sample"),
            geom_geojson=json.dumps(geom, separators=(",", ":")),
        )
        sites.append(site)
    if not sites:
        raise IngestError(f"No reef sites found in {path}")
    return sites


def _observation_from_mapping(row: dict[str, Any], default_source: str) -> Observation:
    sst = _as_float(_require(row, "sst_c", "sst"), "sst_c")
    mmm = _as_float(_require(row, "mmm_c", "mmm"), "mmm_c")
    hotspot_raw = row.get("hotspot_c", row.get("hotspot"))
    hotspot = _as_float(hotspot_raw, "hotspot_c") if hotspot_raw not in (None, "") else compute_hotspot(sst, mmm)
    dhw_raw = row.get("dhw_c_weeks", row.get("dhw"))
    dhw = _as_float(dhw_raw, "dhw_c_weeks") if dhw_raw not in (None, "") else None
    return Observation(
        site_id=str(_require(row, "site_id", "id")),
        observed_at=_as_date(_require(row, "observed_at", "date", "time")),
        sst_c=sst,
        mmm_c=mmm,
        hotspot_c=hotspot,
        dhw_c_weeks=dhw,
        cadence=str(row.get("cadence") or "weekly"),
        source=str(row.get("source") or default_source),
        data_status=str(row.get("data_status") or "synthetic_sample"),
    )


def parse_observations_csv(path: Path) -> list[Observation]:
    try:
        with path.open(encoding="utf-8", newline="") as handle:
            reader = csv.DictReader(handle)
            rows = list(reader)
    except FileNotFoundError as exc:
        raise IngestError(f"File not found: {path}") from exc
    if not rows:
        raise IngestError(f"No observations found in {path}")
    return [_observation_from_mapping(row, default_source=path.name) for row in rows]


def parse_observations_geojson(path: Path) -> list[Observation]:
    payload = load_geojson(path)
    observations: list[Observation] = []
    for feature in payload.get("features", []):
        props = dict(feature.get("properties") or {})
        observations.append(_observation_from_mapping(props, default_source=path.name))
    if not observations:
        raise IngestError(f"No observations found in {path}")
    return observations


def parse_observations(path: Path) -> list[Observation]:
    suffix = path.suffix.lower()
    if suffix == ".csv":
        return parse_observations_csv(path)
    if suffix in {".geojson", ".json"}:
        return parse_observations_geojson(path)
    raise IngestError(f"Unsupported observation format: {path.suffix}")


def index_sites(sites: Iterable[ReefSite]) -> dict[str, ReefSite]:
    return {site.site_id: site for site in sites}
