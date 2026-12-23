#!/usr/bin/env python3
"""Run the bleaching-alert pipeline against sample data."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from rbw.pipeline import run_pipeline  # noqa: E402


def main() -> None:
    parser = argparse.ArgumentParser(description="Run Reef Bleaching Watch PH pipeline")
    parser.add_argument("--sites", type=Path, default=None)
    parser.add_argument("--observations", type=Path, default=None)
    parser.add_argument("--dispatch-webhook", action="store_true")
    args = parser.parse_args()
    result = run_pipeline(
        sites_path=args.sites,
        observations_path=args.observations,
        dispatch_webhook=args.dispatch_webhook,
    )
    summary = {
        "run_id": result["run_id"],
        "sites_ingested": result["sites_ingested"],
        "observations_ingested": result["observations_ingested"],
        "alerts_written": result["alerts_written"],
        "actionable_count": result["digest"]["actionable_count"],
        "highest_risk_site": (result["digest"].get("highest_risk_site") or {}).get("name"),
    }
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
