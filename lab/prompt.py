"""Turn one bout row into a decisions request: a `state` and three questions.

Variants:
- anon: stats only. No names, no dates, so the model can't recall the result.
- named: the same stats plus names and the event date (measures memorisation).
- names_only: names, date and division, no stats (a pure memorisation probe).
"""

from __future__ import annotations

from typing import Any

import pandas as pd

VARIANTS = ("anon", "named", "names_only")

TASK = (
    "You are predicting the result of a professional UFC bout from pre-fight information only. "
    "Every statistic was computed from fights before this one. Draws and no contests are "
    "excluded, so exactly one fighter wins. A null value means the statistic is unknown."
)

METHODS = {"ko_tko": "KO or TKO", "sub": "submission", "dec": "decision"}


def _clean(v: Any) -> Any:
    """JSON-safe scalar: NaN, NA and NaT become None, floats are rounded."""
    if hasattr(v, "item"):
        v = v.item()
    if v is None or (not isinstance(v, str) and pd.isna(v)):
        return None
    if isinstance(v, float):
        return round(v, 3)
    return v


def _label(meta: dict[str, str]) -> str:
    unit = meta.get("unit") or ""
    if unit and unit not in ("%",) and unit.lower() not in meta["label"].lower():
        return f"{meta['label']} ({unit})"
    return meta["label"]


def build_state(row: dict[str, Any], glossary: dict[str, dict[str, str]], variant: str) -> dict:
    if variant not in VARIANTS:
        raise ValueError(variant)
    bout: dict[str, Any] = {
        "division": _clean(row["weight_class"]),
        "sex": _clean(row["sex"]),
        "title_fight": bool(_clean(row["is_title"])),
        "scheduled_rounds": int(row["scheduled_rounds"]),
    }
    if variant in ("named", "names_only"):
        bout["date"] = str(row["event_date"])
        bout["fighter_a"] = row["a_name"]
        bout["fighter_b"] = row["b_name"]
    state: dict[str, Any] = {"task": TASK, "bout": bout}
    if variant == "names_only":
        return state

    # One entry per stat holding both fighters, so each label is sent once.
    stats: dict[str, dict[str, Any]] = {
        "Stance": {"A": _clean(row["a_stance"]), "B": _clean(row["b_stance"])}
    }
    for key, meta in glossary.items():
        stats[_label(meta)] = {"A": _clean(row[f"a_{key}"]), "B": _clean(row[f"b_{key}"])}
    state["stats"] = stats
    return state


def build_questions(scheduled_rounds: int) -> dict[str, dict]:
    method = {
        f"{side}_{m}": f"Fighter {side.upper()} wins by {label}"
        for side in ("a", "b")
        for m, label in METHODS.items()
    }
    rounds = {f"r{i}": f"The fight is stopped in round {i}" for i in range(1, scheduled_rounds + 1)}
    rounds["decision"] = f"The fight goes all {scheduled_rounds} rounds to the judges"
    return {
        "winner": {
            "type": "choice",
            "instructions": "Which fighter wins this bout?",
            "criteria": {"A": "Fighter A wins", "B": "Fighter B wins"},
        },
        "method": {
            "type": "choice",
            "instructions": "Who wins, and by what method?",
            "criteria": method,
        },
        "round": {
            "type": "choice",
            "instructions": "When does the fight end?",
            "criteria": rounds,
        },
    }
