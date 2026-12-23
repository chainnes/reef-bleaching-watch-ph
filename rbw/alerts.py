"""NOAA Coral Reef Watch-style bleaching heat-stress classification.

Alert rules follow the CRW 5 km Bleaching Alert Area product (v3.1),
including Alert Levels 3-5 added in December 2023.

HotSpot = SST - MMM climatology.
DHW accumulates HotSpot values >= 1 C over a 12-week window.
The daily Bleaching Alert Area class uses that day's HotSpot first:
  HotSpot <= 0          -> No Stress (recovery; residual DHW is ignored)
  0 < HotSpot < 1       -> Bleaching Watch (DHW is ignored)
  HotSpot >= 1          -> Warning / Alert Levels based on DHW
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable, Sequence

BLEACHING_THRESHOLD_C = 1.0
DHW_WINDOW_WEEKS = 12
DHW_WINDOW_DAYS = 84

ALERT_ORDER = (
    "no_stress",
    "bleaching_watch",
    "bleaching_warning",
    "alert_level_1",
    "alert_level_2",
    "alert_level_3",
    "alert_level_4",
    "alert_level_5",
)

ALERT_LABELS = {
    "no_stress": "No Stress",
    "bleaching_watch": "Bleaching Watch",
    "bleaching_warning": "Bleaching Warning",
    "alert_level_1": "Bleaching Alert Level 1",
    "alert_level_2": "Bleaching Alert Level 2",
    "alert_level_3": "Bleaching Alert Level 3",
    "alert_level_4": "Bleaching Alert Level 4",
    "alert_level_5": "Bleaching Alert Level 5",
}

ALERT_EFFECTS = {
    "no_stress": "No bleaching expected from current thermal stress.",
    "bleaching_watch": "Low-level heat stress; monitor for intensification.",
    "bleaching_warning": "Possible bleaching if heat stress persists.",
    "alert_level_1": "Risk of reef-wide bleaching.",
    "alert_level_2": "Risk of reef-wide bleaching with mortality of heat-sensitive corals.",
    "alert_level_3": "Risk of multi-species mortality.",
    "alert_level_4": "Risk of severe multi-species mortality (>50% of corals).",
    "alert_level_5": "Risk of near-complete mortality (>80% of corals).",
}

ALERT_COLORS = {
    "no_stress": "#4c9ad4",
    "bleaching_watch": "#7b4ea3",
    "bleaching_warning": "#e6c229",
    "alert_level_1": "#f08a24",
    "alert_level_2": "#e03c31",
    "alert_level_3": "#b01e28",
    "alert_level_4": "#7a1420",
    "alert_level_5": "#3f0a12",
}


@dataclass(frozen=True)
class AlertAssessment:
    hotspot_c: float
    dhw_c_weeks: float
    alert_level: str
    alert_label: str
    effect: str
    color: str
    bleaching_threshold_exceeded: bool


def compute_hotspot(sst_c: float, mmm_c: float) -> float:
    """Return Coral Bleaching HotSpot in degrees Celsius."""
    return round(float(sst_c) - float(mmm_c), 3)


def accumulate_dhw_weekly(hotspots_c: Sequence[float], window: int = DHW_WINDOW_WEEKS) -> float:
    """Accumulate weekly HotSpot values >= 1 C over the trailing window.

    Each weekly HotSpot is treated as one week of heat stress, so the sum is
    already expressed in Degree Heating Weeks (C-weeks).
    """
    trailing = list(hotspots_c)[-window:]
    total = sum(hs for hs in trailing if hs >= BLEACHING_THRESHOLD_C)
    return round(total, 3)


def accumulate_dhw_daily(hotspots_c: Sequence[float], window: int = DHW_WINDOW_DAYS) -> float:
    """Accumulate daily HotSpot values >= 1 C over 12 weeks (84 days)."""
    trailing = list(hotspots_c)[-window:]
    total = sum(hs / 7.0 for hs in trailing if hs >= BLEACHING_THRESHOLD_C)
    return round(total, 3)


def classify_alert(hotspot_c: float, dhw_c_weeks: float) -> str:
    """Classify bleaching heat stress using NOAA CRW Bleaching Alert Area rules."""
    hs = float(hotspot_c)
    dhw = float(dhw_c_weeks)

    if hs <= 0:
        return "no_stress"
    if hs < BLEACHING_THRESHOLD_C:
        return "bleaching_watch"
    if dhw < 4:
        return "bleaching_warning"
    if dhw < 8:
        return "alert_level_1"
    if dhw < 12:
        return "alert_level_2"
    if dhw < 16:
        return "alert_level_3"
    if dhw < 20:
        return "alert_level_4"
    return "alert_level_5"


def assess(hotspot_c: float, dhw_c_weeks: float) -> AlertAssessment:
    level = classify_alert(hotspot_c, dhw_c_weeks)
    return AlertAssessment(
        hotspot_c=round(float(hotspot_c), 3),
        dhw_c_weeks=round(float(dhw_c_weeks), 3),
        alert_level=level,
        alert_label=ALERT_LABELS[level],
        effect=ALERT_EFFECTS[level],
        color=ALERT_COLORS[level],
        bleaching_threshold_exceeded=float(hotspot_c) >= BLEACHING_THRESHOLD_C,
    )


def is_actionable(alert_level: str) -> bool:
    return alert_level != "no_stress"


def severity_rank(alert_level: str) -> int:
    try:
        return ALERT_ORDER.index(alert_level)
    except ValueError:
        return -1


def max_alert(levels: Iterable[str]) -> str:
    ranked = [level for level in levels if level in ALERT_ORDER]
    if not ranked:
        return "no_stress"
    return max(ranked, key=severity_rank)
