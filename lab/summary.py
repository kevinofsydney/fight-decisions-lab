"""Headline numbers for the write-up: every model on the same test bouts, by era.

Confidence scaling uses one temperature per model and question, fitted on that model's
2008–2011 tuning run and applied unchanged to the test bouts.
"""

from __future__ import annotations

import json

import numpy as np
import pandas as pd

from lab import config
from lab.client import choice_probs
from lab.run import read_run, run_path
from lab.score import (
    METHOD_OPTIONS,
    _fit_t,
    _group,
    auc,
    baseline_method,
    baseline_round,
    boot_ci,
    fdb_method,
    logloss,
    round_options,
    temper,
    walk_forward_rates,
)

MODELS = {
    "typesafe/jev-1.14": "Jev 1.14",
    "google/gemini-decision-1": "Gemini Decision 1",
    "openai/gpt-6-luna-decisions": "GPT-6 Luna Decisions",
}
ERAS = {
    "2012–2015": (2012, 2015),
    "2016–2019": (2016, 2019),
    "2020–2026": (2020, 2026),
    "2018–2026": (2018, 2026),
}
HEADLINE = "2018–2026"


def options(question: str, rounds: int) -> list[str]:
    if question == "winner":
        return ["A", "B"]
    return METHOD_OPTIONS if question == "method" else round_options(rounds)


def truth_of(question: str, row: pd.Series) -> str:
    if question == "winner":
        return "A" if row.a_won else "B"
    return row.outcome6 if question == "method" else row.round_label


def answers_frame(model: str, split: str, bouts: pd.DataFrame) -> pd.DataFrame:
    """One row per answered bout: probability dicts per question, joined to the bout."""
    recs = [r for r in read_run(run_path(model, split, "anon")) if "answers" in r]
    df = bouts.loc[[r["bout_id"] for r in recs]].copy()
    for q in ("winner", "method", "round"):
        df[q] = [
            choice_probs(r["answers"].get(q), options(q, int(s)))
            for r, s in zip(recs, df.scheduled_rounds, strict=True)
        ]
    return df.dropna(subset=["winner", "method", "round"])


def fitted_temperature(df: pd.DataFrame, question: str) -> float:
    probs = df[question].tolist()
    truth = [truth_of(question, r) for _, r in df.iterrows()]
    groups = _group(probs, truth)
    return _fit_t(groups, [np.ones(len(ids), bool) for ids, _, _ in groups])


def tempered_true_prob(df: pd.DataFrame, question: str, t: float) -> np.ndarray:
    out = []
    for p, (_, row) in zip(df[question], df.iterrows(), strict=True):
        opts = list(p)
        scaled = temper(np.array([[p[o] for o in opts]]), t)[0]
        out.append(scaled[opts.index(truth_of(question, row))])
    return np.array(out)


def diff_ci(a: np.ndarray, b: np.ndarray) -> dict:
    lo, hi = boot_ci(a - b)
    return {"diff": float((a - b).mean()), "lo": lo, "hi": hi}


def _logit(p: np.ndarray) -> np.ndarray:
    p = np.clip(p, 1e-4, 1 - 1e-4)
    return np.log(p / (1 - p))


def _fit_logistic(x: np.ndarray, y: np.ndarray, iters: int = 50) -> np.ndarray:
    w = np.zeros(x.shape[1])
    for _ in range(iters):
        p = 1 / (1 + np.exp(-x @ w))
        hess = (x.T * (p * (1 - p))) @ x / len(y) + 1e-6 * np.eye(x.shape[1])
        w -= np.linalg.solve(hess, x.T @ (p - y) / len(y))
    return w


def cv_stack_logloss(x: np.ndarray, y: np.ndarray, folds: int = 10) -> np.ndarray:
    """Per-bout log loss of a logistic regression on x, fitted out of fold."""
    fold = np.random.default_rng(0).permutation(len(y)) % folds
    out = np.zeros(len(y))
    for k in range(folds):
        w = _fit_logistic(x[fold != k], y[fold != k])
        out[fold == k] = 1 / (1 + np.exp(-x[fold == k] @ w))
    return -(y * np.log(out) + (1 - y) * np.log(1 - out))


def summarise() -> dict:
    bouts = pd.read_parquet(config.BOUTS_PATH).set_index("bout_id")
    method_rates = walk_forward_rates(bouts.reset_index(), "method", None)
    round_rates = walk_forward_rates(bouts.reset_index(), "round_label", "scheduled_rounds")

    frames, temps = {}, {}
    for model in MODELS:
        tuning = answers_frame(model, "tuning", bouts)
        temps[model] = {q: fitted_temperature(tuning, q) for q in ("winner", "method", "round")}
        frames[model] = answers_frame(model, "test", bouts)

    # Score every model on the same bouts: those all three answered and that have a closing
    # line and a fight-analyser prediction.
    common = set.intersection(*(set(f.index) for f in frames.values()))
    base = bouts.loc[sorted(common)]
    base = base[base.mkt_p_a.notna() & base.fdb_p_a.notna()]
    ids = base.index

    result: dict = {"temperatures": temps, "eras": {}}
    for era, (y0, y1) in ERAS.items():
        sel = ids[(base.year >= y0) & (base.year <= y1)]
        b = base.loc[sel]
        y = b.a_won.to_numpy()
        mkt = b.mkt_p_a.to_numpy()
        fdb = b.fdb_p_a.to_numpy()
        ll = {
            "Coin flip": logloss(np.full(len(y), 0.5)),
            "Closing line": logloss(np.where(y, mkt, 1 - mkt)),
            "fight-analyser": logloss(np.where(y, fdb, 1 - fdb)),
        }
        acc = {
            "Closing line": float(((mkt > 0.5) == y)[mkt != 0.5].mean()),
            "fight-analyser": float(((fdb > 0.5) == y)[fdb != 0.5].mean()),
        }
        aucs = {"Closing line": auc(mkt, y), "fight-analyser": auc(fdb, y)}

        m_truth = b.outcome6.tolist()
        r_truth = b.round_label.tolist()
        method_base = logloss(
            np.array(
                [
                    baseline_method(r, method_rates)[t]
                    for (_, r), t in zip(b.iterrows(), m_truth, strict=True)
                ]
            )
        )
        round_base = logloss(
            np.array(
                [
                    baseline_round(r, round_rates)[t]
                    for (_, r), t in zip(b.iterrows(), r_truth, strict=True)
                ]
            )
        )
        fdb_m = [fdb_method(r) for _, r in b.iterrows()]
        method_fdb = logloss(np.array([f[t] for f, t in zip(fdb_m, m_truth, strict=True)]))

        models = {}
        for model, name in MODELS.items():
            f = frames[model].loc[sel]
            p_a = np.array([p["A"] for p in f.winner])
            raw = logloss(np.where(y, p_a, 1 - p_a))
            scaled = logloss(tempered_true_prob(f, "winner", temps[model]["winner"]))
            m_scaled = logloss(tempered_true_prob(f, "method", temps[model]["method"]))
            r_scaled = logloss(tempered_true_prob(f, "round", temps[model]["round"]))
            models[name] = {
                "accuracy": float(((p_a > 0.5) == y)[p_a != 0.5].mean()),
                "auc": auc(p_a, y),
                "logloss_raw": float(raw.mean()),
                "logloss_scaled": float(scaled.mean()),
                "vs_coin": diff_ci(scaled, ll["Coin flip"]),
                "vs_market": diff_ci(scaled, ll["Closing line"]),
                "vs_fdb": diff_ci(scaled, ll["fight-analyser"]),
                "method_scaled": float(m_scaled.mean()),
                "method_vs_base": diff_ci(m_scaled, method_base),
                "round_scaled": float(r_scaled.mean()),
                "round_vs_base": diff_ci(r_scaled, round_base),
            }
        # Does the model add anything the closing line doesn't already know?
        yf = y.astype(float)
        market_only = cv_stack_logloss(_logit(mkt)[:, None], yf)
        for model, name in MODELS.items():
            p_a = np.array([p["A"] for p in frames[model].loc[sel].winner])
            both = cv_stack_logloss(np.c_[_logit(mkt), _logit(p_a)], yf)
            models[name]["adds_to_market"] = diff_ci(both, market_only)
        both = cv_stack_logloss(np.c_[_logit(mkt), _logit(fdb)], yf)
        fdb_adds = diff_ci(both, market_only)
        result["eras"][era] = {
            "bouts": len(b),
            "benchmarks": {
                k: {"logloss": float(v.mean()), "accuracy": acc.get(k), "auc": aucs.get(k)}
                for k, v in ll.items()
            },
            "method_base": float(method_base.mean()),
            "method_fdb": float(method_fdb.mean()),
            "round_base": float(round_base.mean()),
            "fdb_adds_to_market": fdb_adds,
            "models": models,
        }
    result["test_bouts_answered"] = {MODELS[m]: len(f) for m, f in frames.items()}
    result["common_bouts"] = len(ids)
    return result


def main() -> int:
    out = summarise()
    config.RESULTS_DIR.mkdir(exist_ok=True)
    path = config.RESULTS_DIR / "summary.json"
    path.write_text(json.dumps(out, indent=1), encoding="utf-8")
    head = out["eras"][HEADLINE]
    print(f"{HEADLINE}: {head['bouts']} bouts")
    for k, v in head["benchmarks"].items():
        print(f"  {k:22s} ll {v['logloss']:.4f} acc {v['accuracy']} auc {v['auc']}")
    for k, v in head["models"].items():
        print(
            f"  {k:22s} ll {v['logloss_scaled']:.4f} (raw {v['logloss_raw']:.3f}) "
            f"acc {v['accuracy']:.3f} auc {v['auc']:.3f} vs coin {v['vs_coin']}"
        )
    print(f"-> {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
