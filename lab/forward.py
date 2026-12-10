"""Forward test: predict a card before it happens, then score it afterwards.

    python -m lab.forward predict --event-date 2026-12-12
    python -m lab.forward score   --event-date 2026-12-12

Predictions go to forward/<date>/predictions.jsonl, with the time they were made and the market
price and fight-analyser's prediction at that moment. The prompt is the same as in the backtest.
These fights haven't happened, so the `named` and `names_only` variants can't be memorised and
are fair tests too.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import UTC, date, datetime
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd

from lab import config
from lab.client import DecisionsClient, DecisionsError, choice_probs
from lab.extract import pair_sides
from lab.prompt import build_questions, build_state
from lab.score import METHOD_OPTIONS, logloss, round_options, temper
from lab.summary import MODELS

FORWARD_DIR = config.ROOT / "forward"
VARIANTS = ("anon", "named", "names_only")
VARIANT_LABELS = {"anon": "stats only", "named": "stats + names", "names_only": "names only"}
METHOD_WORDS = {"ko_tko": "KO/TKO", "sub": "submission", "dec": "decision"}


def _db() -> duckdb.DuckDBPyConnection:
    return duckdb.connect(str(config.fightdb_repo() / "data" / "fightdb.duckdb"), read_only=True)


def market_probs(con: duckdb.DuckDBPyConnection, bout_ids: list[str]) -> dict[tuple, float]:
    """Vig-free probability per (bout, fighter) from the median price across bookmakers."""
    if not bout_ids:
        return {}
    odds = con.execute(
        "SELECT bout_id, fighter_id, median(decimal_odds) AS o FROM upcoming_odds "
        "WHERE bout_id IN (SELECT unnest(?)) GROUP BY 1, 2",
        [bout_ids],
    ).df()
    out = {}
    for bout, g in odds.groupby("bout_id"):
        if len(g) != 2:
            continue
        inv = 1 / g.o.to_numpy()
        for fid, p in zip(g.fighter_id, inv / inv.sum(), strict=True):
            out[(bout, fid)] = float(p)
    return out


def load_card(event_date: str) -> tuple[pd.DataFrame, str]:
    glossary = json.loads(config.GLOSSARY_PATH.read_text(encoding="utf-8"))
    con = _db()
    sides = con.execute(
        "SELECT * FROM upcoming_bout_sides WHERE event_date = ? AND status = 'scheduled'",
        [event_date],
    ).df()
    if sides.empty:
        raise SystemExit(f"No scheduled bouts on {event_date} in fightdb.")
    missing = [k for k in glossary if f"self_{k}" not in sides.columns]
    if missing:
        raise SystemExit(f"upcoming_bout_sides lacks stats the prompt needs: {missing}")
    a, b, out = pair_sides(sides, list(glossary))
    mkt = market_probs(con, list(out.index))
    con.close()
    out["event_name"] = a.event_name
    out["card_order"] = a.card_order
    out["a_fighter_id"], out["b_fighter_id"] = a.fighter_id, b.fighter_id
    out["mkt_p_a"] = [mkt.get((i, f)) for i, f in zip(out.index, a.fighter_id, strict=True)]
    out["fdb_p_a"] = a.self_p_win if "self_p_win" in a else None
    out = out.reset_index().rename(columns={"index": "bout_id"}).sort_values("card_order")
    return out, str(a.event_name.iloc[0])


def card_dir(event_date: str) -> Path:
    return FORWARD_DIR / event_date


def read_preds(event_date: str) -> list[dict]:
    path = card_dir(event_date) / "predictions.jsonl"
    if not path.exists():
        return []
    return [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines() if x]


def predict(event_date: str, budget: float) -> None:
    config.load_env()
    key = os.environ.get("OPENROUTER_API_KEY", "")
    if not key or "replace-me" in key:
        raise SystemExit("Set OPENROUTER_API_KEY in .env first.")
    card, event_name = load_card(event_date)
    glossary = json.loads(config.GLOSSARY_PATH.read_text(encoding="utf-8"))
    done = {(p["bout_id"], p["model"], p["variant"]) for p in read_preds(event_date)}
    spent = sum((p.get("usage") or {}).get("cost") or 0.0 for p in read_preds(event_date))
    out_dir = card_dir(event_date)
    out_dir.mkdir(parents=True, exist_ok=True)
    client = DecisionsClient(key)
    n = 0
    try:
        for row in card.to_dict("records"):
            questions = build_questions(int(row["scheduled_rounds"]))
            for variant in VARIANTS:
                state = build_state(row, glossary, variant)
                for model in MODELS:
                    if (row["bout_id"], model, variant) in done:
                        continue
                    if spent > budget:
                        raise SystemExit(f"Budget ${budget:.2f} reached.")
                    rec = {
                        "bout_id": row["bout_id"],
                        "event": event_name,
                        "event_date": event_date,
                        "a_name": row["a_name"],
                        "b_name": row["b_name"],
                        "model": model,
                        "variant": variant,
                        "mkt_p_a": row["mkt_p_a"],
                        "fdb_p_a": None if pd.isna(row["fdb_p_a"]) else float(row["fdb_p_a"]),
                        "predicted_at": datetime.now(UTC).isoformat(timespec="seconds"),
                    }
                    try:
                        resp = client.decide(model, state, questions)
                        rec |= {
                            "served_model": resp.get("model"),
                            "answers": resp.get("answers", {}),
                            "usage": resp.get("usage", {}),
                        }
                        spent += rec["usage"].get("cost") or 0.0
                    except DecisionsError as e:
                        rec["error"] = str(e)
                    with (out_dir / "predictions.jsonl").open("a", encoding="utf-8") as f:
                        f.write(json.dumps(rec) + "\n")
                    n += 1
    finally:
        client.close()
    print(f"{n} new predictions for {event_name}, ${spent:.4f} spent on this card")
    write_card(event_date)


def _temps() -> dict:
    path = config.RESULTS_DIR / "summary.json"
    return json.loads(path.read_text(encoding="utf-8"))["temperatures"]


def corrected(answer: dict | None, options: list[str], t: float) -> dict[str, float] | None:
    p = choice_probs(answer, options)
    if p is None:
        return None
    scaled = temper(np.array([[p[o] for o in options]]), t)[0]
    return dict(zip(options, map(float, scaled), strict=True))


def _surname(name: str) -> str:
    return name.split()[-1] if name else "?"


def _pick(p_a: float | None, a: str, b: str) -> str:
    if p_a is None or pd.isna(p_a):
        return "–"
    return f"{_surname(a)} {p_a:.0%}" if p_a >= 0.5 else f"{_surname(b)} {1 - p_a:.0%}"


def _results(event_date: str) -> dict[str, dict]:
    """Finished bouts on this date, keyed by bout id: winner id, method group, end round."""
    con = _db()
    rows = con.execute(
        "SELECT bout_id, winner_id, method_group, end_round FROM bouts "
        "JOIN events USING (event_id) WHERE events.date = ? AND bouts.status = 'completed'",
        [event_date],
    ).df()
    con.close()
    return {r.bout_id: r._asdict() for r in rows.itertuples()}


def write_card(event_date: str) -> Path:
    preds = [p for p in read_preds(event_date) if "answers" in p]
    temps = _temps()
    results = _results(event_date)
    card, event_name = load_card_or_preds(event_date, preds)
    order = list(dict.fromkeys(p["bout_id"] for p in preds))
    by = {(p["bout_id"], p["model"], p["variant"]): p for p in preds}
    first = {p["bout_id"]: p for p in preds}
    made = min(p["predicted_at"] for p in preds) if preds else "–"
    names = list(MODELS.values())

    lines = [
        f"# {event_name}, {event_date}",
        "",
        f"Predictions made {made} UTC, before the event. Each cell is the predictor's favourite "
        "and its probability. Decision-model probabilities are corrected with the factors learned "
        "on 2008–2011 bouts (see the main README); the models saw stats only, no names. "
        "Two more sets, stats with names and names alone, are in `predictions.jsonl` and in "
        "the scorecard.",
        "",
        "| Bout | " + " | ".join(names) + " | fight-analyser | Market | Result |",
        "|---|" + "---|" * (len(names) + 3),
    ]
    for bid in order:
        f0 = first[bid]
        a, b = f0["a_name"], f0["b_name"]
        cells = []
        for model in MODELS:
            p = by.get((bid, model, "anon"))
            w = (
                corrected(p["answers"].get("winner"), ["A", "B"], temps[model]["winner"])
                if p
                else None
            )
            cells.append(_pick(w["A"] if w else None, a, b))
        res = results.get(bid)
        if res:
            winner = a if res["winner_id"] == card.get(bid, {}).get("a_fighter_id") else b
            how = METHOD_WORDS.get(res["method_group"], res["method_group"])
            rnd = "" if res["method_group"] == "dec" else f", R{int(res['end_round'])}"
            result = f"{_surname(winner)} by {how}{rnd}"
        else:
            result = "–"
        lines.append(
            f"| {a} vs {b} | "
            + " | ".join(cells)
            + f" | {_pick(f0.get('fdb_p_a'), a, b)} | {_pick(f0.get('mkt_p_a'), a, b)} | {result} |"
        )

    lines += ["", "## How and when (most likely outcome, corrected)", ""]
    lines += ["| Bout | " + " | ".join(names) + " |", "|---|" + "---|" * len(names)]
    for bid in order:
        f0 = first[bid]
        a, b = f0["a_name"], f0["b_name"]
        cells = []
        for model in MODELS:
            p = by.get((bid, model, "anon"))
            if not p:
                cells.append("–")
                continue
            rounds = round_options(len(p["answers"]["round"].get("probabilities", {})) - 1)
            m = corrected(p["answers"].get("method"), METHOD_OPTIONS, temps[model]["method"])
            r = corrected(p["answers"].get("round"), rounds, temps[model]["round"])
            if not m or not r:
                cells.append("–")
                continue
            mk = max(m, key=m.get)
            side, meth = mk.split("_", 1)
            who = _surname(a if side == "a" else b)
            rk = max(r, key=r.get)
            when = "decision" if rk == "decision" else f"R{rk[1:]}"
            cells.append(f"{who} by {METHOD_WORDS[meth]} ({m[mk]:.0%}); ends: {when} ({r[rk]:.0%})")
        lines.append(f"| {a} vs {b} | " + " | ".join(cells) + " |")

    scored = score_lines(event_date, preds, results, card, temps)
    if scored:
        lines += ["", "## Scorecard", "", *scored]
    path = card_dir(event_date) / "README.md"
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path


def load_card_or_preds(event_date: str, preds: list[dict]) -> tuple[dict, str]:
    """Fighter ids per bout, for matching results. Falls back to the predictions file."""
    try:
        card, name = load_card(event_date)
        return {r["bout_id"]: r for r in card.to_dict("records")}, name
    except SystemExit:
        pass
    con = _db()
    ids = con.execute(
        "SELECT bout_id, fighter_id, fighter_name FROM completed_bout_sides WHERE event_date = ?",
        [event_date],
    ).df()
    con.close()
    out: dict = {}
    for p in preds:
        rows = ids[ids.bout_id == p["bout_id"]]
        a = rows[rows.fighter_name == p["a_name"]]
        out[p["bout_id"]] = {"a_fighter_id": a.fighter_id.iloc[0] if len(a) else None}
    return out, preds[0]["event"] if preds else event_date


def score_lines(event_date, preds, results, card, temps) -> list[str]:
    done = [p for p in preds if p["bout_id"] in results]
    if not done:
        return []
    rows = []
    for variant in VARIANTS:
        for model, name in MODELS.items():
            ps = [p for p in done if p["model"] == model and p["variant"] == variant]
            hits, ll = [], []
            for p in ps:
                res = results[p["bout_id"]]
                a_won = res["winner_id"] == card.get(p["bout_id"], {}).get("a_fighter_id")
                w = corrected(p["answers"].get("winner"), ["A", "B"], temps[model]["winner"])
                if not w or res["winner_id"] is None:
                    continue
                hits.append((w["A"] >= 0.5) == a_won)
                ll.append(logloss(np.array([w["A"] if a_won else w["B"]]))[0])
            if hits:
                label = f"{name}, {VARIANT_LABELS[variant]}"
                rows.append(f"| {label} | {sum(hits)}/{len(hits)} | {np.mean(ll):.3f} |")
    for col, label in [("mkt_p_a", "Market"), ("fdb_p_a", "fight-analyser")]:
        hits, ll = [], []
        for bid in {p["bout_id"] for p in done}:
            p0 = next(p for p in done if p["bout_id"] == bid)
            q, res = p0.get(col), results[bid]
            if q is None or res["winner_id"] is None:
                continue
            a_won = res["winner_id"] == card.get(bid, {}).get("a_fighter_id")
            hits.append((q >= 0.5) == a_won)
            ll.append(logloss(np.array([q if a_won else 1 - q]))[0])
        if hits:
            rows.append(f"| {label} | {sum(hits)}/{len(hits)} | {np.mean(ll):.3f} |")
    return ["| Predictor | Winners picked | Log loss |", "|---|---|---|", *rows]


def next_event_date() -> str:
    con = _db()
    d = con.execute(
        "SELECT min(event_date) FROM upcoming_bout_sides "
        "WHERE status = 'scheduled' AND event_date >= ?",
        [date.today()],
    ).fetchone()[0]
    con.close()
    if d is None:
        raise SystemExit("No upcoming card in fightdb. Run fight-analyser's refresh first.")
    return str(pd.to_datetime(d).date())


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    p.add_argument("action", choices=["predict", "score", "show"])
    p.add_argument("--event-date", help="YYYY-MM-DD; default: the next scheduled card")
    p.add_argument("--budget", type=float, default=0.10, help="USD cap for this card")
    args = p.parse_args(argv)
    event_date = args.event_date or next_event_date()
    if args.action == "predict":
        predict(event_date, args.budget)
    elif args.action == "show":
        card, name = load_card(event_date)
        print(name, len(card), "bouts")
        print(card[["a_name", "b_name", "card_order", "mkt_p_a", "fdb_p_a"]].to_string())
        return 0
    path = write_card(event_date)
    sys.stdout.write(path.read_text(encoding="utf-8"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
