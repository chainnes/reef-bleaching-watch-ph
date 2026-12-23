from rbw.webhooks import build_n8n_payload, maybe_dispatch_n8n


def test_n8n_payload_shape():
    digest = {
        "title": "Philippine coral reef bleaching heat-stress digest",
        "observed_at": "2026-12-16",
        "site_count": 1,
        "actionable_count": 1,
        "counts_by_level": {"alert_level_1": 1},
        "highest_risk_site": {"site_id": "tubbataha"},
        "methodology": "HotSpot and DHW",
        "sample_data": True,
        "sites": [
            {
                "site_id": "tubbataha",
                "name": "Tubbataha Reefs Natural Park",
                "region": "Mimaropa",
                "province": "Palawan",
                "latitude": 8.85,
                "longitude": 119.92,
                "observed_at": "2026-12-16",
                "sst_c": 30.45,
                "hotspot_c": 1.05,
                "dhw_c_weeks": 6.2,
                "alert_level": "alert_level_1",
                "alert_label": "Bleaching Alert Level 1",
                "effect": "Risk of reef-wide bleaching.",
            }
        ],
    }
    payload = build_n8n_payload(digest)
    assert payload["event"] == "reef_bleaching_alert_digest"
    assert payload["source"] == "reef-bleaching-watch-ph"
    assert payload["n8n"]["workflow"] == "reef-bleaching-digest"
    assert payload["alerts"][0]["site_id"] == "tubbataha"
    assert payload["digest"]["highest_risk_site_id"] == "tubbataha"


def test_dispatch_skipped_without_url():
    result = maybe_dispatch_n8n({"event": "x"}, url="")
    assert result["dispatched"] is False
