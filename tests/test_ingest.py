from pathlib import Path

import pytest

from rbw.ingest import IngestError, parse_observations, parse_sites_geojson


def test_parse_sample_sites(sample_dir: Path):
    sites = parse_sites_geojson(sample_dir / "reef_sites.geojson")
    ids = {site.site_id for site in sites}
    assert {"tubbataha", "apo-reef", "anilao", "verde-island-passage", "bohol-panglao"} <= ids
    assert all(site.data_status == "synthetic_sample" for site in sites)
    tubbataha = next(site for site in sites if site.site_id == "tubbataha")
    assert tubbataha.latitude == pytest.approx(8.85)
    assert tubbataha.longitude == pytest.approx(119.92)


def test_parse_sample_csv_and_geojson_match(sample_dir: Path):
    csv_obs = parse_observations(sample_dir / "sst_dhw_observations.csv")
    geo_obs = parse_observations(sample_dir / "sst_dhw_observations.geojson")
    assert len(csv_obs) == len(geo_obs) == 120
    assert csv_obs[0].site_id == geo_obs[0].site_id
    assert csv_obs[0].sst_c == geo_obs[0].sst_c


def test_missing_file_raises():
    with pytest.raises(IngestError):
        parse_sites_geojson(Path("data/sample/does-not-exist.geojson"))
