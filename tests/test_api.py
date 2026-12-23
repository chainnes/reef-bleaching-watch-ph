from fastapi.testclient import TestClient

from rbw.pipeline import run_pipeline


def test_api_serves_map_digest_and_advisory(db_path):
    run_pipeline(db_path=db_path)
    from rbw.api import app

    with TestClient(app) as client:
        health = client.get("/health")
        assert health.status_code == 200
        assert health.json()["status"] == "ok"

        home = client.get("/")
        assert home.status_code == 200
        assert "Reef Bleaching Watch PH" in home.text

        sites = client.get("/api/sites").json()
        assert sites["count"] == 10

        geojson = client.get("/api/geojson").json()
        assert geojson["type"] == "FeatureCollection"
        assert len(geojson["features"]) == 10

        digest = client.get("/api/digest").json()
        assert digest["site_count"] == 10
        assert digest["sample_data"] is True

        series = client.get("/api/sites/tubbataha/timeseries").json()
        assert len(series["series"]) == 12

        alerts = client.get("/api/alerts").json()
        assert alerts["count"] >= 1

        preview = client.get("/api/webhooks/n8n/preview").json()
        assert preview["n8n"]["channel"] == "conservation-ops"

        advisory = client.post(
            "/api/advisory",
            json={"question": "What should the park team monitor?", "site_id": "apo-reef"},
        ).json()
        assert advisory["answer"]
        assert advisory["provider"] == "deterministic_fallback"

        missing = client.get("/api/sites/not-a-reef")
        assert missing.status_code == 404
