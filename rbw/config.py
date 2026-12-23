"""Runtime configuration loaded from environment variables."""

from __future__ import annotations

import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def _path(env_name: str, default: Path) -> Path:
    raw = os.getenv(env_name)
    if not raw:
        return default
    path = Path(raw)
    return path if path.is_absolute() else ROOT / path


DB_PATH = _path("RBW_DB_PATH", ROOT / "data" / "runtime" / "reef_watch.db")
DATA_DIR = _path("RBW_DATA_DIR", ROOT / "data" / "sample")
FRONTEND_DIR = ROOT / "frontend"
SQL_DIR = ROOT / "sql"
AUTO_SEED = os.getenv("RBW_AUTO_SEED", "true").lower() in {"1", "true", "yes"}

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "").strip()
OPENAI_BASE_URL = os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1").rstrip("/")
LLM_MODEL = os.getenv("LLM_MODEL", "gpt-4o-mini")

OLLAMA_HOST = os.getenv("OLLAMA_HOST", "").rstrip("/")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "llama3.2")

N8N_WEBHOOK_URL = os.getenv("N8N_WEBHOOK_URL", "").strip()

SAMPLE_SITES_GEOJSON = DATA_DIR / "reef_sites.geojson"
SAMPLE_OBS_CSV = DATA_DIR / "sst_dhw_observations.csv"
SAMPLE_OBS_GEOJSON = DATA_DIR / "sst_dhw_observations.geojson"
