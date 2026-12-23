"""Conservation advisory assistant with LLM providers and an offline fallback."""

from __future__ import annotations

from typing import Any

import httpx

from rbw.alerts import ALERT_EFFECTS, ALERT_LABELS
from rbw.config import LLM_MODEL, OLLAMA_HOST, OLLAMA_MODEL, OPENAI_API_KEY, OPENAI_BASE_URL

SYSTEM_PROMPT = """You are the Reef Bleaching Watch PH conservation advisor.
Write in clear English for marine park managers and community rangers in the Philippines.
Use the supplied site metrics. Do not invent satellite values.
Give practical monitoring, tourism, and restoration guidance.
Remind the reader that sample MVP metrics are synthetic when data_status is synthetic_sample.
Keep the answer under 220 words."""


def _site_context(site: dict[str, Any] | None, digest: dict[str, Any] | None) -> str:
    lines = []
    if digest:
        lines.append(
            f"National digest date: {digest.get('observed_at')}; "
            f"sites: {digest.get('site_count')}; "
            f"actionable alerts: {digest.get('actionable_count')}."
        )
    if site:
        lines.append(
            "Site: {name} ({site_id}), {province}, {region}. "
            "SST {sst} C, HotSpot {hotspot} C, DHW {dhw} C-weeks, "
            "alert {alert}. Effect: {effect}. Data status: {status}.".format(
                name=site.get("name"),
                site_id=site.get("site_id"),
                province=site.get("province"),
                region=site.get("region"),
                sst=site.get("sst_c"),
                hotspot=site.get("hotspot_c"),
                dhw=site.get("dhw_c_weeks"),
                alert=site.get("alert_label") or site.get("alert_level"),
                effect=site.get("effect"),
                status=site.get("data_status"),
            )
        )
    return "\n".join(lines) if lines else "No site metrics were supplied."


def fallback_advisory(question: str, site: dict[str, Any] | None, digest: dict[str, Any] | None) -> str:
    """Deterministic offline advisory used when no LLM is configured or reachable."""
    if site:
        level = site.get("alert_level") or "no_stress"
        label = site.get("alert_label") or ALERT_LABELS.get(level, level)
        effect = site.get("effect") or ALERT_EFFECTS.get(level, "")
        actions = {
            "no_stress": [
                "Keep routine photo-quadrat and temperature logger checks on schedule.",
                "Log any pale colonies so later heat pulses can be compared with a baseline.",
            ],
            "bleaching_watch": [
                "Increase survey frequency at permanent transects.",
                "Brief dive operators to report paling and avoid anchoring on reef.",
            ],
            "bleaching_warning": [
                "Start weekly bleaching surveys and photograph tagged colonies.",
                "Reduce non-essential diver traffic on the most heat-exposed reef flats.",
            ],
            "alert_level_1": [
                "Activate the bleaching response plan and notify the MPA management board.",
                "Prioritize in-water checks of heat-sensitive Acropora and Pocillopora stands.",
            ],
            "alert_level_2": [
                "Expect mortality of heat-sensitive corals; document colony loss.",
                "Pause restoration outplanting until thermal stress declines.",
            ],
            "alert_level_3": [
                "Treat this as a multi-species mortality risk and expand surveys beyond the reef crest.",
                "Coordinate with LGU and DENR/BMB partners on a joint field bulletin.",
            ],
            "alert_level_4": [
                "Severe mortality is possible; shift effort to impact assessment and herbivore protection.",
                "Keep tourism briefings factual and limit physical contact with surviving colonies.",
            ],
            "alert_level_5": [
                "Near-complete mortality is possible; focus on safety, documentation, and water-quality stressors.",
                "Do not start restoration until DHW falls and surviving broodstock are mapped.",
            ],
        }
        steps = actions.get(level, actions["bleaching_watch"])
        sample_note = (
            " These MVP values are synthetic sample data for demonstration."
            if site.get("data_status") == "synthetic_sample"
            else ""
        )
        return (
            f"{site.get('name')} is currently at {label}. {effect} "
            f"Latest sample metrics: SST {site.get('sst_c')} C, HotSpot {site.get('hotspot_c')} C, "
            f"DHW {site.get('dhw_c_weeks')} C-weeks on {site.get('observed_at')}.{sample_note} "
            f"Recommended actions: {steps[0]} {steps[1]} "
            f"Question received: {question.strip() or 'general site briefing'}."
        )

    actionable = (digest or {}).get("actionable_count", 0)
    highest = (digest or {}).get("highest_risk_site") or {}
    highest_name = highest.get("name", "the highest-DHW site")
    return (
        f"Philippine reef digest: {actionable} site(s) currently show bleaching heat stress. "
        f"Start field checks at {highest_name}. Use NOAA-style HotSpot and Degree Heating Weeks "
        f"together: HotSpot shows today's stress, DHW shows accumulated stress over 12 weeks. "
        f"This MVP uses clearly labeled synthetic sample data. "
        f"Question received: {question.strip() or 'national briefing'}."
    )


def _openai_complete(question: str, context: str) -> str | None:
    if not OPENAI_API_KEY:
        return None
    try:
        response = httpx.post(
            f"{OPENAI_BASE_URL}/chat/completions",
            headers={"Authorization": f"Bearer {OPENAI_API_KEY}"},
            json={
                "model": LLM_MODEL,
                "temperature": 0.2,
                "messages": [
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": f"{context}\n\nQuestion: {question}"},
                ],
            },
            timeout=20.0,
        )
        response.raise_for_status()
        content = response.json()["choices"][0]["message"]["content"]
        return str(content).strip()
    except (httpx.HTTPError, KeyError, IndexError, TypeError):
        return None


def _ollama_complete(question: str, context: str) -> str | None:
    if not OLLAMA_HOST:
        return None
    try:
        response = httpx.post(
            f"{OLLAMA_HOST}/api/chat",
            json={
                "model": OLLAMA_MODEL,
                "stream": False,
                "messages": [
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": f"{context}\n\nQuestion: {question}"},
                ],
            },
            timeout=20.0,
        )
        response.raise_for_status()
        content = response.json().get("message", {}).get("content")
        return str(content).strip() if content else None
    except (httpx.HTTPError, KeyError, TypeError):
        return None


def advise(question: str, site: dict[str, Any] | None = None, digest: dict[str, Any] | None = None) -> dict[str, Any]:
    context = _site_context(site, digest)
    for provider, fn in (("openai_compatible", _openai_complete), ("ollama", _ollama_complete)):
        answer = fn(question, context)
        if answer:
            return {"answer": answer, "provider": provider, "fallback": False}
    return {
        "answer": fallback_advisory(question, site, digest),
        "provider": "deterministic_fallback",
        "fallback": True,
    }
