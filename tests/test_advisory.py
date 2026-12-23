from rbw.advisory import advise, fallback_advisory


SITE = {
    "site_id": "tubbataha",
    "name": "Tubbataha Reefs Natural Park",
    "region": "Mimaropa",
    "province": "Palawan",
    "sst_c": 30.45,
    "hotspot_c": 1.05,
    "dhw_c_weeks": 6.2,
    "alert_level": "alert_level_1",
    "alert_label": "Bleaching Alert Level 1",
    "effect": "Risk of reef-wide bleaching.",
    "observed_at": "2026-12-16",
    "data_status": "synthetic_sample",
}


def test_fallback_mentions_site_and_sample_status():
    text = fallback_advisory("What should rangers do?", SITE, None)
    assert "Tubbataha Reefs Natural Park" in text
    assert "Alert Level 1" in text
    assert "synthetic sample data" in text
    assert "rangers" in text.lower() or "bleaching response" in text.lower()


def test_advise_uses_fallback_without_keys(monkeypatch):
    monkeypatch.setattr("rbw.advisory.OPENAI_API_KEY", "")
    monkeypatch.setattr("rbw.advisory.OLLAMA_HOST", "")
    result = advise("Give a briefing", site=SITE, digest={"actionable_count": 3})
    assert result["fallback"] is True
    assert result["provider"] == "deterministic_fallback"
    assert "Tubbataha" in result["answer"]
