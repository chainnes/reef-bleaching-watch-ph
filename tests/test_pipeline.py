from rbw.db import fetch_latest_status, session
from rbw.pipeline import run_pipeline


def test_pipeline_seeds_sqlite_and_classifies_sites(db_path):
    result = run_pipeline(db_path=db_path)
    assert result["sites_ingested"] == 10
    assert result["observations_ingested"] == 120
    assert result["alerts_written"] == 120
    digest = result["digest"]
    assert digest["site_count"] == 10
    assert digest["sample_data"] is True
    assert digest["highest_risk_site"]["site_id"]

    with session(db_path) as conn:
        rows = fetch_latest_status(conn)
    by_id = {row["site_id"]: row for row in rows}
    assert by_id["bohol-panglao"]["alert_level"] == "no_stress"
    assert by_id["verde-island-passage"]["alert_level"].startswith("alert_level_")
    assert by_id["anilao"]["alert_level"] in {"bleaching_watch", "bleaching_warning"}
    assert "n8n" in result["n8n_payload"]
    assert result["n8n_payload"]["event"] == "reef_bleaching_alert_digest"
