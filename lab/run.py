"""Send bouts to a decisions model and append the answers to runs/<model>__<split>__<variant>.jsonl.

Resumable: bouts already in the file are skipped. Stops before spending past --budget (USD),
counting the exact `usage.cost` OpenRouter reports for earlier calls in the same file.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from pathlib import Path

import pandas as pd

from lab import config
from lab.client import DecisionsClient, DecisionsError
from lab.prompt import VARIANTS, build_questions, build_state

CHARS_PER_TOKEN = 1.7  # Jev counted ~2,060 tokens for ~3,700 chars; errs slightly high


def load_bouts(split: str, limit: int | None, seed: int) -> pd.DataFrame:
    df = pd.read_parquet(config.BOUTS_PATH)
    df = df[df.split == split].sample(frac=1.0, random_state=seed)
    return df.head(limit) if limit else df


def run_path(model: str, split: str, variant: str) -> Path:
    return config.RUNS_DIR / f"{model.replace('/', '_')}__{split}__{variant}.jsonl"


def read_run(path: Path) -> list[dict]:
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]


def request_for(row: dict, glossary: dict, variant: str) -> tuple[dict, dict]:
    return build_state(row, glossary, variant), build_questions(int(row["scheduled_rounds"]))


def estimate_tokens(state: dict, questions: dict) -> int:
    return int((len(json.dumps(state)) + len(json.dumps(questions))) / CHARS_PER_TOKEN)


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--model", default="typesafe/jev-1.14", choices=sorted(config.PRICES))
    p.add_argument("--split", default="tuning", choices=sorted(config.SPLITS))
    p.add_argument("--variant", default="anon", choices=VARIANTS)
    p.add_argument("--limit", type=int, default=200)
    p.add_argument("--seed", type=int, default=0)
    p.add_argument("--budget", type=float, default=1.0, help="USD cap for this run file")
    p.add_argument("--workers", type=int, default=4)
    p.add_argument("--dry-run", action="store_true", help="print a sample request and cost")
    args = p.parse_args(argv)

    glossary = json.loads(config.GLOSSARY_PATH.read_text(encoding="utf-8"))
    bouts = load_bouts(args.split, args.limit, args.seed)
    rows = bouts.to_dict("records")
    price = config.PRICES[args.model]

    tokens = [estimate_tokens(*request_for(r, glossary, args.variant)) for r in rows]
    est_cost = sum(tokens) / 1e6 * price
    print(
        f"{len(rows)} bouts, ~{sum(tokens) / len(rows):.0f} tokens each, "
        f"~{sum(tokens):,} tokens, ~${est_cost:.3f} on {args.model}"
    )
    if args.dry_run:
        state, questions = request_for(rows[0], glossary, args.variant)
        print(json.dumps({"state": state, "questions": questions}, indent=1))
        return 0

    config.load_env()
    key = os.environ.get("OPENROUTER_API_KEY", "")
    if not key or "replace-me" in key:
        print("Set OPENROUTER_API_KEY in .env first.", file=sys.stderr)
        return 2

    path = run_path(args.model, args.split, args.variant)
    config.RUNS_DIR.mkdir(exist_ok=True)
    done = read_run(path)
    seen = {d["bout_id"] for d in done if "answers" in d}
    spent = sum(d.get("usage", {}).get("cost") or 0.0 for d in done)
    todo = [(r, t) for r, t in zip(rows, tokens, strict=True) if r["bout_id"] not in seen]
    print(f"{len(seen)} already done, ${spent:.4f} spent so far; {len(todo)} to go")

    client = DecisionsClient(key)
    lock = threading.Lock()
    state_box = {"spent": spent, "reserved": 0.0, "stop": None, "ok": 0, "err": 0}

    def work(item: tuple[dict, int]) -> None:
        row, tok = item
        reserve = tok / 1e6 * price
        with lock:
            if state_box["stop"]:
                return
            if state_box["spent"] + state_box["reserved"] + reserve > args.budget:
                state_box["stop"] = f"budget ${args.budget:.2f} reached"
                return
            state_box["reserved"] += reserve
        state, questions = request_for(row, glossary, args.variant)
        t0 = time.perf_counter()
        record: dict = {"bout_id": row["bout_id"], "model": args.model, "variant": args.variant}
        try:
            resp = client.decide(args.model, state, questions)
            record |= {
                "served_model": resp.get("model"),
                "provider": resp.get("provider"),
                "answers": resp.get("answers", {}),
                "usage": resp.get("usage", {}),
            }
        except DecisionsError as e:
            record |= {"error": str(e), "status": e.status}
            if e.status in (401, 402, 403):
                with lock:
                    state_box["stop"] = str(e)
        record["latency_s"] = round(time.perf_counter() - t0, 3)
        record["ts"] = datetime.now(UTC).isoformat(timespec="seconds")
        cost = (record.get("usage") or {}).get("cost")
        with lock:
            state_box["reserved"] -= reserve
            state_box["spent"] += cost if cost is not None else reserve
            state_box["ok" if "answers" in record else "err"] += 1
            with path.open("a", encoding="utf-8") as f:
                f.write(json.dumps(record) + "\n")
            n = state_box["ok"] + state_box["err"]
            if n % 25 == 0:
                print(f"  {n}/{len(todo)}  ${state_box['spent']:.4f}")

    try:
        with ThreadPoolExecutor(max_workers=args.workers) as pool:
            list(pool.map(work, todo))
    finally:
        client.close()
    print(
        f"done: {state_box['ok']} answered, {state_box['err']} errors, "
        f"${state_box['spent']:.4f} total -> {path.name}"
    )
    if state_box["stop"]:
        print(f"stopped early: {state_box['stop']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
