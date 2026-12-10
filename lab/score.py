"""Score a run file against simple baselines, the fight-analyser models and the closing line.

Every comparison uses the same bouts. Intervals are paired bootstrap 95% intervals on the
log-loss difference (decision model minus comparison); below zero means the decision model is
better.
"""

from __future__ import annotations

import argparse
from collections import Counter
from pathlib import Path

import numpy as np
import pandas as pd

from lab import config
from lab.client import choice_probs
from lab.prompt import METHODS
from lab.run import read_run

EPS = 1e-6
METHOD_OPTIONS = [f"{s}_{m}" for s in ("a", "b") for m in METHODS]


def round_options(scheduled: int) -> list[str]:
    return [f"r{i}" for i in range(1, scheduled + 1)] + ["decision"]


def logloss(p_true: np.ndarray) -> np.ndarray:
    return -np.log(np.clip(p_true, EPS, 1.0))


def brier(probs: list[dict[str, float]], truth: list[str]) -> np.ndarray:
    return np.array(
        [sum((v - (k == t)) ** 2 for k, v in p.items()) for p, t in zip(probs, truth, strict=True)]
    )


def boot_ci(diff: np.ndarray, n: int = 2000, seed: int = 0) -> tuple[float, float]:
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, len(diff), size=(n, len(diff)))
    means = diff[idx].mean(axis=1)
    return float(np.percentile(means, 2.5)), float(np.percentile(means, 97.5))


def walk_forward_rates(all_bouts: pd.DataFrame, label: str, by: str | None) -> dict:
    """Outcome frequencies from bouts in earlier years only, add-one smoothed."""
    rates: dict = {}
    for year in sorted(all_bouts.year.unique()):
        prior = all_bouts[all_bouts.year < year]
        groups = prior.groupby(by) if by else [(None, prior)]
        for g, sub in groups:
            rates[(year, g)] = Counter(sub[label])
    return rates


def baseline_method(row: pd.Series, rates: dict) -> dict[str, float]:
    c = rates.get((row.year, None), Counter())
    total = sum(c.values()) + len(METHODS)
    return {f"{s}_{m}": (c[m] + 1) / total / 2 for s in ("a", "b") for m in METHODS}


def baseline_round(row: pd.Series, rates: dict) -> dict[str, float]:
    opts = round_options(int(row.scheduled_rounds))
    c = rates.get((row.year, row.scheduled_rounds), Counter())
    total = sum(c[o] for o in opts) + len(opts)
    return {o: (c[o] + 1) / total for o in opts}


def fdb_method(row: pd.Series) -> dict[str, float] | None:
    vals = {o: row[f"fdb_{o.replace('ko_tko', 'ko')}"] for o in METHOD_OPTIONS}
    if any(pd.isna(v) for v in vals.values()):
        return None
    total = sum(vals.values())
    return {k: v / total for k, v in vals.items()}


def compare(rows: list[tuple[str, np.ndarray, np.ndarray]]) -> list[str]:
    """rows: (name, model log loss, comparison log loss), each pair on identical bouts."""
    out = []
    for name, m_ll, o_ll in rows:
        lo, hi = boot_ci(m_ll - o_ll)
        out.append(
            f"| vs {name} | {len(m_ll)} | {m_ll.mean():.4f} | {o_ll.mean():.4f} | "
            f"{(m_ll - o_ll).mean():+.4f} [{lo:+.4f}, {hi:+.4f}] |"
        )
    return out


def score(path: Path) -> str:
    bouts = pd.read_parquet(config.BOUTS_PATH)
    run = [r for r in read_run(path) if "answers" in r]
    errors = len(read_run(path)) - len(run)
    df = bouts.set_index("bout_id").loc[[r["bout_id"] for r in run]].reset_index()
    answers = [r["answers"] for r in run]
    cost = sum((r.get("usage") or {}).get("cost") or 0.0 for r in run)
    tokens = [(r.get("usage") or {}).get("input_tokens", 0) for r in run]
    latency = [r["latency_s"] for r in run]

    lines = [
        f"# {path.stem}",
        "",
        f"- Bouts answered: {len(run)} (errors: {errors})",
        f"- Cost: ${cost:.4f} (mean {np.mean(tokens):.0f} input tokens per bout)",
        f"- Latency: median {np.median(latency):.2f}s, p95 {np.percentile(latency, 95):.2f}s",
        "",
    ]
    header = "| Comparison | Bouts | Model log loss | Other log loss | Difference [95% CI] |"
    sep = "|---|---|---|---|---|"

    # Winner
    pw = [choice_probs(a.get("winner"), ["A", "B"]) for a in answers]
    ok = np.array([p is not None for p in pw])
    d = df[ok].reset_index(drop=True)
    p_a = np.array([p["A"] for p in pw if p is not None])
    y = d.a_won.to_numpy()
    m_ll = logloss(np.where(y, p_a, 1 - p_a))
    acc = ((p_a > 0.5) == y)[p_a != 0.5].mean()
    lines += [
        "## Winner",
        f"Answered {ok.sum()}/{len(ok)}. Accuracy {acc:.3f}, Brier {np.mean((p_a - y) ** 2):.4f}, "
        f"mean |p - 0.5| {np.mean(np.abs(p_a - 0.5)):.3f}.",
        "",
        header,
        sep,
    ]
    comps = [("coin flip (0.5)", m_ll, logloss(np.full(len(y), 0.5)))]
    notes = []
    for col, name in [("mkt_p_a", "closing line"), ("fdb_p_a", "fight-analyser win model")]:
        has = d[col].notna().to_numpy()
        if has.sum() >= 20:
            q = d[col].to_numpy()[has]
            comps.append((name, m_ll[has], logloss(np.where(y[has], q, 1 - q))))
            their = ((q > 0.5) == y[has])[q != 0.5].mean()
            mine = ((p_a[has] > 0.5) == y[has])[p_a[has] != 0.5].mean()
            notes.append(f"- Same {has.sum()} bouts: {name} accuracy {their:.3f}, model {mine:.3f}")
    lines += [*compare(comps), "", *notes, ""]

    # Method
    pm = [choice_probs(a.get("method"), METHOD_OPTIONS) for a in answers]
    ok = np.array([p is not None for p in pm])
    d = df[ok].reset_index(drop=True)
    probs = [p for p in pm if p is not None]
    truth = d.outcome6.tolist()
    m_ll = logloss(np.array([p[t] for p, t in zip(probs, truth, strict=True)]))
    rates = walk_forward_rates(bouts, "method", None)
    base = [baseline_method(r, rates) for _, r in d.iterrows()]
    comps = [
        (
            "base rates from earlier years",
            m_ll,
            logloss(np.array([b[t] for b, t in zip(base, truth, strict=True)])),
        )
    ]
    fdb = [fdb_method(r) for _, r in d.iterrows()]
    has = np.array([f is not None for f in fdb])
    if has.sum() >= 20:
        f_true = np.array([f[t] for f, t in zip(fdb, truth, strict=True) if f is not None])
        comps.append(("fight-analyser method model", m_ll[has], logloss(f_true)))
    acc = np.mean([max(p, key=p.get) == t for p, t in zip(probs, truth, strict=True)])
    lines += [
        "## Method (6 outcomes)",
        f"Answered {ok.sum()}/{len(ok)}. Top-pick accuracy {acc:.3f}, "
        f"Brier {brier(probs, truth).mean():.4f}.",
        "",
        header,
        sep,
        *compare(comps),
        "",
    ]

    # Round
    pr = [
        choice_probs(a.get("round"), round_options(int(r.scheduled_rounds)))
        for a, (_, r) in zip(answers, df.iterrows(), strict=True)
    ]
    ok = np.array([p is not None for p in pr])
    d = df[ok].reset_index(drop=True)
    probs = [p for p in pr if p is not None]
    truth = d.round_label.tolist()
    m_ll = logloss(np.array([p[t] for p, t in zip(probs, truth, strict=True)]))
    rates = walk_forward_rates(bouts, "round_label", "scheduled_rounds")
    base = [baseline_round(r, rates) for _, r in d.iterrows()]
    b_ll = logloss(np.array([b[t] for b, t in zip(base, truth, strict=True)]))
    acc = np.mean([max(p, key=p.get) == t for p, t in zip(probs, truth, strict=True)])
    lines += [
        "## Round (finish round or decision)",
        f"Answered {ok.sum()}/{len(ok)}. Top-pick accuracy {acc:.3f}, "
        f"Brier {brier(probs, truth).mean():.4f}.",
        "",
        header,
        sep,
        *compare([("base rates from earlier years", m_ll, b_ll)]),
        "",
    ]
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("run", type=Path, help="runs/<file>.jsonl")
    args = p.parse_args(argv)
    report = score(args.run)
    config.RESULTS_DIR.mkdir(exist_ok=True)
    out = config.RESULTS_DIR / f"{args.run.stem}.md"
    out.write_text(report + "\n", encoding="utf-8")
    print(report)
    print(f"\n-> {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
