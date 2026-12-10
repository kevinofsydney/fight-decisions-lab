"""SVG charts for the README, in light and dark versions (docs/img/*-light.svg, *-dark.svg)."""

from __future__ import annotations

import json
from html import escape

import numpy as np
import pandas as pd

from lab import config
from lab.client import choice_probs
from lab.run import read_run, run_path
from lab.summary import HEADLINE, MODELS

IMG_DIR = config.ROOT / "docs" / "img"
FONT = "-apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif"

THEMES = {
    "light": {
        "surface": "#ffffff",
        "text": "#191919",
        "muted": "#666666",
        "grid": "#e4e4e4",
        "bench": "#a8a8a8",
        "series": ["#257de0", "#f47230", "#00b894"],
    },
    "dark": {
        "surface": "#0d1117",
        "text": "#efefef",
        "muted": "#9c9c9c",
        "grid": "#383838",
        "bench": "#6e6e6e",
        "series": ["#338ced", "#e76624", "#00a888"],
    },
}
# Fixed per model, never by rank.
SLOT = {name: i for i, name in enumerate(MODELS.values())}


def _svg(width: int, height: int, body: list[str]) -> str:
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="-8 -4 {width + 16} {height + 8}" '
        f'width="{width + 16}" height="{height + 8}" font-family="{FONT}">\n'
        + "\n".join(body)
        + "\n</svg>\n"
    )


def _text(x, y, s, fill, size=13, anchor="start", weight="normal", halo=None) -> str:
    # A halo in the surface colour keeps a label readable where it crosses a rule.
    ring = f' stroke="{halo}" stroke-width="5" paint-order="stroke"' if halo else ""
    return (
        f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" fill="{fill}" '
        f'text-anchor="{anchor}" font-weight="{weight}"{ring}>{escape(s)}</text>'
    )


def _bar_row(y, x0, w, h, fill) -> str:
    # Square at the baseline, 4px rounded at the data end.
    r = min(4, w / 2, h / 2)
    return (
        f'<path d="M{x0:.1f},{y:.1f} h{w - r:.1f} a{r},{r} 0 0 1 {r},{r} v{h - 2 * r:.1f} '
        f'a{r},{r} 0 0 1 {-r},{r} h{-(w - r):.1f} z" fill="{fill}"/>'
    )


def hbar_chart(
    title: str,
    subtitle: str,
    rows: list[tuple[str, float, str | None]],
    ref: tuple[str, float] | None,
    theme: str,
    footnote: str,
) -> str:
    """rows: (label, share 0-1, model name for colour or None for a benchmark)."""
    t = THEMES[theme]
    width, left, right = 680, 190, 60
    top, bar_h, gap = 78, 26, 12
    height = top + len(rows) * (bar_h + gap) + 56
    lo, hi = 0.4, 0.8
    span = width - left - right

    def x(v: float) -> float:
        return left + (v - lo) / (hi - lo) * span

    body = [
        _text(0, 22, title, t["text"], 17, weight="600"),
        _text(0, 44, subtitle, t["muted"], 13),
    ]
    for tick in np.arange(lo, hi + 1e-9, 0.1):
        body.append(
            f'<line x1="{x(tick):.1f}" x2="{x(tick):.1f}" y1="{top - 8}" '
            f'y2="{height - 50}" stroke="{t["grid"]}" stroke-width="1"/>'
        )
        body.append(_text(x(tick), height - 34, f"{tick:.0%}", t["muted"], 12, "middle"))
    labels: list[str] = []
    for i, (label, v, model) in enumerate(rows):
        y = top + i * (bar_h + gap)
        fill = t["bench"] if model is None else t["series"][SLOT[model]]
        body.append(_bar_row(y, x(lo), x(v) - x(lo), bar_h, fill))
        body.append(_text(left - 10, y + bar_h / 2 + 5, label, t["text"], 13, "end"))
        labels.append(
            _text(x(v) + 8, y + bar_h / 2 + 5, f"{v:.1%}", t["text"], 13, halo=t["surface"])
        )
    if ref:
        name, v = ref
        body.append(
            f'<line x1="{x(v):.1f}" x2="{x(v):.1f}" y1="{top - 12}" y2="{height - 50}" '
            f'stroke="{t["muted"]}" stroke-width="1.5" stroke-dasharray="4 4"/>'
        )
        body.append(_text(x(v), top - 18, name, t["muted"], 12, "middle"))
    body += labels
    body.append(_text(0, height - 8, footnote, t["muted"], 12))
    return _svg(width, height, body)


def calibration_chart(curves: dict[str, list[tuple[float, float, int]]], n: int, theme: str) -> str:
    t = THEMES[theme]
    width, height = 680, 470
    left, right, top, bottom = 56, 150, 70, 70
    side = min(width - left - right, height - top - bottom)

    def px(v: float) -> float:
        return left + v * side

    def py(v: float) -> float:
        return top + (1 - v) * side

    body = [
        _text(
            0,
            22,
            "When the model says X%, how often does that fighter win?",
            t["text"],
            17,
            "start",
            "600",
        ),
        _text(
            0,
            44,
            f"Raw probabilities on {n:,} UFC bouts, 2018–2026, from stats only",
            t["muted"],
            13,
        ),
    ]
    for v in np.arange(0, 1.001, 0.2):
        body.append(
            f'<line x1="{px(0):.1f}" x2="{px(1):.1f}" y1="{py(v):.1f}" y2="{py(v):.1f}" '
            f'stroke="{t["grid"]}" stroke-width="1"/>'
        )
        body.append(_text(px(0) - 8, py(v) + 4, f"{v:.0%}", t["muted"], 12, "end"))
        body.append(_text(px(v), py(0) + 20, f"{v:.0%}", t["muted"], 12, "middle"))
    body.append(
        f'<line x1="{px(0)}" y1="{py(0)}" x2="{px(1)}" y2="{py(1)}" stroke="{t["muted"]}" '
        f'stroke-width="1.5" stroke-dasharray="4 4"/>'
    )
    body.append(_text(px(0.62), py(0.70) - 6, "honest forecast", t["muted"], 12, "end"))
    body.append(_text(px(0.5), py(0) + 44, "Model said fighter A wins", t["muted"], 13, "middle"))
    body.append(
        f'<text transform="translate(14 {py(0.5):.1f}) rotate(-90)" font-size="13" '
        f'fill="{t["muted"]}" text-anchor="middle">Fighter A actually won</text>'
    )
    ends = []
    for name, pts in curves.items():
        c = t["series"][SLOT[name]]
        d = " ".join(
            f"{'M' if i == 0 else 'L'}{px(a):.1f},{py(b):.1f}" for i, (a, b, _) in enumerate(pts)
        )
        body.append(f'<path d="{d}" fill="none" stroke="{c}" stroke-width="2"/>')
        for a, b, _ in pts:
            body.append(
                f'<circle cx="{px(a):.1f}" cy="{py(b):.1f}" r="4.5" fill="{c}" '
                f'stroke="{t["surface"]}" stroke-width="2"/>'
            )
        ends.append((py(pts[-1][1]), name))
    # Direct labels to the right of the plot, nudged apart.
    ends.sort()
    placed: list[float] = []
    for yv, name in ends:
        yv = max(yv, placed[-1] + 18) if placed else yv
        placed.append(yv)
        c = t["series"][SLOT[name]]
        body.append(
            f'<rect x="{px(1) + 14}" y="{yv - 6}" width="10" height="10" rx="2" fill="{c}"/>'
        )
        body.append(_text(px(1) + 30, yv + 4, name, t["text"], 13))
    body.append(
        _text(
            0,
            height - 8,
            "Bins with fewer than 40 bouts are hidden. Fighter A is chosen at random.",
            t["muted"],
            12,
        )
    )
    return _svg(width, height, body)


def calibration_curves() -> tuple[dict, int]:
    bouts = pd.read_parquet(config.BOUTS_PATH).set_index("bout_id")
    per_model = {}
    for model, name in MODELS.items():
        recs = [r for r in read_run(run_path(model, "test", "anon")) if "answers" in r]
        p = {
            r["bout_id"]: pr["A"]
            for r in recs
            if (pr := choice_probs(r["answers"].get("winner"), ["A", "B"]))
        }
        per_model[name] = p
    common = set.intersection(*(set(p) for p in per_model.values()))
    b = bouts.loc[sorted(common)]
    b = b[(b.year >= 2018) & b.mkt_p_a.notna() & b.fdb_p_a.notna()]
    y = b.a_won.to_numpy()
    edges = np.linspace(0, 1, 11)
    curves = {}
    for name, p in per_model.items():
        s = np.array([p[i] for i in b.index])
        pts = []
        for lo, hi in zip(edges[:-1], edges[1:], strict=True):
            m = (s >= lo) & (s < hi if hi < 1 else s <= hi)
            if m.sum() >= 40:
                pts.append((float(s[m].mean()), float(y[m].mean()), int(m.sum())))
        curves[name] = pts
    return curves, len(b)


def tuning_accuracy(variant: str) -> tuple[float, pd.DataFrame]:
    bouts = pd.read_parquet(config.BOUTS_PATH).set_index("bout_id")
    recs = [r for r in read_run(run_path("typesafe/jev-1.14", "tuning", variant)) if "answers" in r]
    p = np.array([choice_probs(r["answers"]["winner"], ["A", "B"])["A"] for r in recs])
    y = bouts.loc[[r["bout_id"] for r in recs]].a_won.to_numpy()
    return float(((p > 0.5) == y)[p != 0.5].mean()), bouts.loc[[r["bout_id"] for r in recs]]


def main() -> int:
    summary = json.loads((config.RESULTS_DIR / "summary.json").read_text(encoding="utf-8"))
    head = summary["eras"][HEADLINE]
    bench = head["benchmarks"]
    rows = [
        ("Closing betting line", bench["Closing line"]["accuracy"], None),
        ("fight-analyser model", bench["fight-analyser"]["accuracy"], None),
        *[(name, m["accuracy"], name) for name, m in head["models"].items()],
    ]
    rows.sort(key=lambda r: -r[1])

    anon, tb = tuning_accuracy("anon")
    named, _ = tuning_accuracy("named")
    names_only, _ = tuning_accuracy("names_only")
    mkt = tb.mkt_p_a.to_numpy()
    mkt_acc = float(((mkt > 0.5) == tb.a_won.to_numpy())[mkt != 0.5].mean())
    mem_rows = [
        ("Stats only", anon, "Jev 1.14"),
        ("Stats + names", named, "Jev 1.14"),
        ("Names only, no stats", names_only, "Jev 1.14"),
    ]
    curves, n_cal = calibration_curves()

    IMG_DIR.mkdir(parents=True, exist_ok=True)
    for theme in THEMES:
        (IMG_DIR / f"winner-accuracy-{theme}.svg").write_text(
            hbar_chart(
                "Share of fight winners picked correctly",
                f"{head['bouts']:,} UFC bouts, 2018–2026; decision models see pre-fight stats only",
                rows,
                ("coin flip", 0.5),
                theme,
                "Every predictor is scored on the same bouts.",
            ),
            encoding="utf-8",
        )
        (IMG_DIR / f"memorisation-{theme}.svg").write_text(
            hbar_chart(
                "Jev 1.14: share of winners picked, by what it was shown",
                f"{len(tb)} UFC bouts from 2008–2011, the tuning set",
                mem_rows,
                (f"closing line {mkt_acc:.0%}", mkt_acc),
                theme,
                "Closing line: the betting favourite on the same 200 bouts.",
            ),
            encoding="utf-8",
        )
        (IMG_DIR / f"calibration-{theme}.svg").write_text(
            calibration_chart(curves, n_cal, theme), encoding="utf-8"
        )
    print(f"charts -> {IMG_DIR}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
