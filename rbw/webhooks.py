"""n8n-compatible bleaching alert webhook payloads."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

import httpx

from rbw.config import N8N_WEBHOOK_URL


def build_n8n_payload(digest: dict[str, Any]) -> dict[str, Any]:
    """Return a JSON body that n8n Webhook nodes can ingest without reshaping."""
    alerts = []
    for site in digest.get("sites") or []:
        alerts.append(
            {
                "site_id": site.get("site_id"),
                "name": site.get("name"),
                "region": site.get("region"),
                "province": site.get("province"),
                "latitude": site.get("latitude"),
                "longitude": site.get("longitude"),
                "observed_at": site.get("observed_at"),
                "sst_c": site.get("sst_c"),
                "hotspot_c": site.get("hotspot_c"),
                "dhw_c_weeks": site.get("dhw_c_weeks"),
                "alert_level": site.get("alert_level"),
                "alert_label": site.get("alert_label"),
                "effect": site.get("effect"),
            }
        )
    return {
        "event": "reef_bleaching_alert_digest",
        "source": "reef-bleaching-watch-ph",
        "timestamp": datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
        "sample_data": digest.get("sample_data", True),
        "digest": {
            "title": digest.get("title"),
            "observed_at": digest.get("observed_at"),
            "site_count": digest.get("site_count"),
            "actionable_count": digest.get("actionable_count"),
            "counts_by_level": digest.get("counts_by_level"),
            "highest_risk_site_id": (digest.get("highest_risk_site") or {}).get("site_id"),
            "methodology": digest.get("methodology"),
        },
        "alerts": alerts,
        "n8n": {
            "workflow": "reef-bleaching-digest",
            "channel": "conservation-ops",
            "priority": "high" if (digest.get("actionable_count") or 0) else "normal",
        },
    }


def maybe_dispatch_n8n(payload: dict[str, Any], url: str | None = None) -> dict[str, Any]:
    target = (url if url is not None else N8N_WEBHOOK_URL).strip()
    if not target:
        return {"dispatched": False, "reason": "N8N_WEBHOOK_URL is not set"}
    try:
        response = httpx.post(target, json=payload, timeout=10.0)
        return {
            "dispatched": True,
            "status_code": response.status_code,
            "ok": response.is_success,
        }
    except httpx.HTTPError as exc:
        return {"dispatched": False, "reason": str(exc)}
