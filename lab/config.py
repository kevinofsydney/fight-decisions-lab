from __future__ import annotations

import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
RUNS_DIR = ROOT / "runs"
RESULTS_DIR = ROOT / "results"
BOUTS_PATH = DATA_DIR / "bouts.parquet"
GLOSSARY_PATH = DATA_DIR / "glossary.json"

OPENROUTER_URL = "https://openrouter.ai/api/alpha/decisions"

# USD per 1M input tokens on OpenRouter, checked 2026-12-10. Output is free for all three.
PRICES = {
    "typesafe/jev-1.14": 0.042,
    "google/gemini-decision-1": 0.10,
    "openai/gpt-6-luna-decisions": 0.10,
}

SPLITS = {
    "tuning": ("2008-01-01", "2012-01-01"),
    "test": ("2012-01-01", "2100-01-01"),
}


def load_env() -> None:
    """Read ROOT/.env into os.environ without overriding variables already set."""
    path = ROOT / ".env"
    if not path.exists():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip())


def fightdb_repo() -> Path:
    load_env()
    raw = os.environ.get("FIGHTDB_REPO", "../fight-analyser")
    path = Path(raw)
    return path if path.is_absolute() else (ROOT / path).resolve()
