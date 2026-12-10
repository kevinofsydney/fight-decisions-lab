"""Freeze one row per bout from fight-analyser's database into data/bouts.parquet.

The database is opened read-only. Run once; a later rebuild of fightdb won't move our results.
"""

from __future__ import annotations

import hashlib
import importlib.util
import json
import sys

import duckdb
import pandas as pd

from lab import config

# The owner excluded fight-wear and related hypothesis features from prediction work (see
# fight-analyser AGENTS.md), so they never reach the model.
EXCLUDED_GROUPS = {"Fight wear"}
EXCLUDED_KEYS = {"last_ko_loss", "last_five_round_war"}

SEED = "fight-decisions-lab-v1"


def load_stats() -> list:
    path = config.fightdb_repo() / "src" / "fightdb" / "features" / "stat_meta.py"
    spec = importlib.util.spec_from_file_location("fightdb_stat_meta", path)
    if spec is None or spec.loader is None:
        raise FileNotFoundError(path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return list(module.STATS)


def shown_as_a(bout_id: str, is_a: bool) -> bool:
    """Deterministic coin flip per bout: which fighter the model sees as "A".

    Source order is far from random (the listed-first fighter wins 77% of pre-2012 bouts).
    """
    flip = hashlib.sha256(f"{SEED}:{bout_id}".encode()).digest()[0] % 2 == 1
    return is_a != flip


def pair_sides(
    sides: pd.DataFrame, keys: list[str]
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """One row per bout from a two-rows-per-bout sides table: the A row, the B row, and the
    pre-fight frame the prompt is built from (bout fields, names, a_<key> / b_<key> stats)."""
    sides["pick"] = [shown_as_a(b, bool(a)) for b, a in zip(sides.bout_id, sides.is_a, strict=True)]
    a = sides[sides.pick].set_index("bout_id")
    b = sides[~sides.pick].set_index("bout_id")
    common = a.index.intersection(b.index)
    a, b = a.loc[common], b.loc[common]

    cols: dict[str, pd.Series] = {
        "event_date": pd.to_datetime(a.event_date).dt.date,
        "year": a.year,
        **{c: a[c] for c in ["weight_class", "division", "sex", "is_title", "scheduled_rounds"]},
        "a_name": a.fighter_name,
        "b_name": b.fighter_name,
        "a_stance": a.self_stance,
        "b_stance": b.self_stance,
    }
    for k in keys:
        cols[f"a_{k}"], cols[f"b_{k}"] = a[f"self_{k}"], b[f"self_{k}"]
    out = pd.DataFrame(cols, index=common)
    return a, b, out


def extract() -> pd.DataFrame:
    db = config.fightdb_repo() / "data" / "fightdb.duckdb"
    con = duckdb.connect(str(db), read_only=True)
    sides = con.sql(
        """
        SELECT * FROM completed_bout_sides
        WHERE method_group IN ('ko_tko', 'sub', 'dec')
          AND result IN ('W', 'L')
          AND scheduled_rounds IN (3, 5)
        """
    ).df()
    con.close()

    stats = [
        s
        for s in load_stats()
        if s.group not in EXCLUDED_GROUPS
        and s.key not in EXCLUDED_KEYS
        and f"self_{s.key}" in sides.columns
    ]
    keys = [s.key for s in stats]

    a, b, out = pair_sides(sides, keys)
    out["a_won"] = a.won.astype(bool)
    out["method"] = a.method_group
    out["end_round"] = a.end_round
    out["outcome6"] = [
        f"{'a' if w else 'b'}_{m}" for w, m in zip(out.a_won, out.method, strict=True)
    ]
    out["round_label"] = [
        "decision" if m == "dec" else f"r{int(r)}"
        for m, r in zip(out.method, out.end_round, strict=True)
    ]

    # Benchmarks, never shown to the decision models.
    out["mkt_p_a"] = a.self_implied_prob
    out["fdb_p_a"] = a.self_p_win
    for m in ["ko", "sub", "dec"]:
        out[f"fdb_a_{m}"] = a[f"self_p_win_{m}"]
        out[f"fdb_b_{m}"] = b[f"self_p_win_{m}"]

    out["split"] = None
    for name, (start, end) in config.SPLITS.items():
        d = pd.to_datetime(out.event_date)
        out.loc[(d >= start) & (d < end), "split"] = name

    glossary = {s.key: {"label": s.label, "unit": s.unit, "group": s.group} for s in stats}
    config.DATA_DIR.mkdir(exist_ok=True)
    config.GLOSSARY_PATH.write_text(json.dumps(glossary, indent=1), encoding="utf-8")
    out = out.reset_index().rename(columns={"index": "bout_id"}).sort_values("event_date")
    out.to_parquet(config.BOUTS_PATH, index=False)
    return out


if __name__ == "__main__":
    df = extract()
    print(f"{len(df)} bouts -> {config.BOUTS_PATH}")
    print(df.groupby("split", dropna=False).agg(n=("bout_id", "size"), a_win=("a_won", "mean")))
