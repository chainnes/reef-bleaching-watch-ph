#!/usr/bin/env python3
"""Generate clearly labeled synthetic Philippine reef SST/DHW sample data."""

from __future__ import annotations

import csv
import json
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "sample"

SITES = [
    {
        "site_id": "tubbataha",
        "name": "Tubbataha Reefs Natural Park",
        "region": "Mimaropa",
        "province": "Palawan",
        "municipality": "Cagayancillo",
        "mpa_status": "UNESCO World Heritage / Natural Park",
        "lat": 8.8500,
        "lon": 119.9200,
        "mmm_c": 29.40,
        "notes": "Offshore atoll reefs in the Sulu Sea. Sample metrics are synthetic.",
        # Latest HotSpot >= 1 and DHW in Alert Level 1 band.
        "sst": [29.10, 29.30, 29.50, 29.70, 29.90, 30.20, 30.40, 30.50, 30.55, 30.60, 30.50, 30.45],
    },
    {
        "site_id": "apo-reef",
        "name": "Apo Reef Natural Park",
        "region": "Mimaropa",
        "province": "Occidental Mindoro",
        "municipality": "Sablayan",
        "mpa_status": "Natural Park",
        "lat": 12.6600,
        "lon": 120.4800,
        "mmm_c": 29.60,
        "notes": "Largest contiguous reef in the Philippines. Sample metrics are synthetic.",
        "sst": [29.20, 29.35, 29.50, 29.70, 29.85, 30.00, 30.20, 30.40, 30.55, 30.70, 30.75, 30.80],
    },
    {
        "site_id": "anilao",
        "name": "Anilao Reefs",
        "region": "Calabarzon",
        "province": "Batangas",
        "municipality": "Mabini",
        "mpa_status": "Municipal MPAs / dive tourism area",
        "lat": 13.7600,
        "lon": 120.8800,
        "mmm_c": 29.80,
        "notes": "Fringing reefs popular with divers. Sample metrics are synthetic.",
        "sst": [29.40, 29.50, 29.55, 29.60, 29.70, 29.75, 29.85, 29.90, 30.00, 30.05, 30.10, 30.15],
    },
    {
        "site_id": "verde-island-passage",
        "name": "Verde Island Passage",
        "region": "Calabarzon / Mimaropa",
        "province": "Batangas / Oriental Mindoro",
        "municipality": "Verde Island",
        "mpa_status": "Globally significant marine corridor",
        "lat": 13.5500,
        "lon": 120.9500,
        "mmm_c": 29.70,
        "notes": "High-biodiversity passage between Luzon and Mindoro. Sample metrics are synthetic.",
        "sst": [29.40, 29.60, 29.90, 30.20, 30.50, 30.80, 31.00, 31.10, 31.20, 31.15, 31.10, 31.05],
    },
    {
        "site_id": "bohol-panglao",
        "name": "Bohol-Panglao Reefs",
        "region": "Central Visayas",
        "province": "Bohol",
        "municipality": "Panglao",
        "mpa_status": "Municipal MPAs",
        "lat": 9.5500,
        "lon": 123.7700,
        "mmm_c": 29.50,
        "notes": "Panglao Island fringing reefs. Sample metrics are synthetic.",
        "sst": [29.10, 29.15, 29.20, 29.25, 29.30, 29.28, 29.32, 29.35, 29.30, 29.28, 29.25, 29.22],
    },
    {
        "site_id": "el-nido",
        "name": "El Nido-Bacuit Bay Reefs",
        "region": "Mimaropa",
        "province": "Palawan",
        "municipality": "El Nido",
        "mpa_status": "Managed resource protected area",
        "lat": 11.1800,
        "lon": 119.3900,
        "mmm_c": 29.50,
        "notes": "Limestone island reefs in Bacuit Bay. Sample metrics are synthetic.",
        "sst": [29.20, 29.40, 29.55, 29.70, 29.90, 30.10, 30.30, 30.45, 30.50, 30.55, 30.60, 30.50],
    },
    {
        "site_id": "apo-island",
        "name": "Apo Island Marine Sanctuary",
        "region": "Central Visayas",
        "province": "Negros Oriental",
        "municipality": "Dauin",
        "mpa_status": "Community marine sanctuary",
        "lat": 9.0800,
        "lon": 123.2700,
        "mmm_c": 29.45,
        "notes": "Community-managed sanctuary off Dauin. Sample metrics are synthetic.",
        "sst": [29.00, 29.10, 29.20, 29.30, 29.40, 29.50, 29.55, 29.60, 29.70, 29.75, 29.80, 29.85],
    },
    {
        "site_id": "puerto-galera",
        "name": "Puerto Galera Reefs",
        "region": "Mimaropa",
        "province": "Oriental Mindoro",
        "municipality": "Puerto Galera",
        "mpa_status": "UNESCO Man and Biosphere Reserve",
        "lat": 13.5200,
        "lon": 120.9500,
        "mmm_c": 29.75,
        "notes": "Northern Mindoro reefs facing Verde Island Passage. Sample metrics are synthetic.",
        "sst": [29.30, 29.45, 29.60, 29.80, 30.00, 30.20, 30.40, 30.55, 30.70, 30.85, 30.90, 30.95],
    },
    {
        "site_id": "siargao",
        "name": "Siargao Island Reefs",
        "region": "Caraga",
        "province": "Surigao del Norte",
        "municipality": "Del Carmen",
        "mpa_status": "Protected landscape and seascape",
        "lat": 9.8500,
        "lon": 126.0500,
        "mmm_c": 29.35,
        "notes": "Pacific-facing reefs and lagoons. Sample metrics are synthetic.",
        "sst": [29.00, 29.10, 29.20, 29.25, 29.30, 29.40, 29.50, 29.55, 29.70, 29.90, 30.10, 30.20],
    },
    {
        "site_id": "camiguin",
        "name": "Camiguin Island Reefs",
        "region": "Northern Mindanao",
        "province": "Camiguin",
        "municipality": "Mambajao",
        "mpa_status": "Municipal sanctuaries",
        "lat": 9.1700,
        "lon": 124.7200,
        "mmm_c": 29.40,
        "notes": "Volcanic island fringing reefs. Sample metrics are synthetic.",
        "sst": [29.05, 29.10, 29.18, 29.22, 29.28, 29.30, 29.35, 29.38, 29.42, 29.48, 29.50, 29.55],
    },
]


def week_dates(end: date, weeks: int = 12) -> list[date]:
    start = end - timedelta(weeks=weeks - 1)
    return [start + timedelta(weeks=i) for i in range(weeks)]


def accumulate_weekly_dhw(hotspots: list[float]) -> list[float]:
    values = []
    for i in range(len(hotspots)):
        window = hotspots[max(0, i - 11) : i + 1]
        values.append(round(sum(hs for hs in window if hs >= 1.0), 3))
    return values


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    dates = week_dates(date(2026, 12, 16), 12)

    site_features = []
    obs_features = []
    csv_rows = []

    for site in SITES:
        site_features.append(
            {
                "type": "Feature",
                "geometry": {"type": "Point", "coordinates": [site["lon"], site["lat"]]},
                "properties": {
                    "site_id": site["site_id"],
                    "name": site["name"],
                    "region": site["region"],
                    "province": site["province"],
                    "municipality": site["municipality"],
                    "mpa_status": site["mpa_status"].strip(),
                    "mmm_c": site["mmm_c"],
                    "notes": site["notes"],
                    "data_status": "synthetic_sample",
                    "label": "SAMPLE / SYNTHETIC — not operational satellite retrievals",
                },
            }
        )
        hotspots = [round(sst - site["mmm_c"], 3) for sst in site["sst"]]
        dhw_series = accumulate_weekly_dhw(hotspots)
        for observed, sst, hotspot, dhw in zip(dates, site["sst"], hotspots, dhw_series):
            props = {
                "site_id": site["site_id"],
                "name": site["name"],
                "observed_at": observed.isoformat(),
                "sst_c": sst,
                "mmm_c": site["mmm_c"],
                "hotspot_c": hotspot,
                "dhw_c_weeks": dhw,
                "cadence": "weekly",
                "source": "synthetic_sample_generator",
                "data_status": "synthetic_sample",
                "label": "SAMPLE / SYNTHETIC — not operational satellite retrievals",
            }
            csv_rows.append(props)
            obs_features.append(
                {
                    "type": "Feature",
                    "geometry": {"type": "Point", "coordinates": [site["lon"], site["lat"]]},
                    "properties": props,
                }
            )

    sites_fc = {
        "type": "FeatureCollection",
        "name": "reef_bleaching_watch_ph_sample_sites",
        "crs_note": "WGS84 longitude, latitude",
        "data_status": "synthetic_sample",
        "features": site_features,
    }
    obs_fc = {
        "type": "FeatureCollection",
        "name": "reef_bleaching_watch_ph_sample_sst_dhw",
        "data_status": "synthetic_sample",
        "features": obs_features,
    }

    (OUT / "reef_sites.geojson").write_text(json.dumps(sites_fc, indent=2) + "\n", encoding="utf-8")
    (OUT / "sst_dhw_observations.geojson").write_text(json.dumps(obs_fc, indent=2) + "\n", encoding="utf-8")

    fieldnames = [
        "site_id",
        "name",
        "observed_at",
        "sst_c",
        "mmm_c",
        "hotspot_c",
        "dhw_c_weeks",
        "cadence",
        "source",
        "data_status",
        "label",
    ]
    with (OUT / "sst_dhw_observations.csv").open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(csv_rows)

    readme = OUT / "README.md"
    readme.write_text(
        "# Sample data\n\n"
        "These GeoJSON and CSV files are **synthetic sample data** for the Reef Bleaching Watch PH MVP.\n"
        "They use real Philippine reef place names and approximate coordinates so the map looks familiar,\n"
        "but SST, HotSpot, and DHW values are generated for demonstration and testing.\n"
        "They are not NOAA, NASA, or PAGASA operational products.\n",
        encoding="utf-8",
    )
    print(f"Wrote sample data to {OUT}")


if __name__ == "__main__":
    main()
