# fight-decisions-lab

Can fast "decision models" predict UFC fights from pre-fight stats alone?

This is a standalone experiment that sits next to [fight-analyser](../fight-analyser). It reads that
repo's DuckDB database read-only, freezes one row per bout, and asks three decision models,
through OpenRouter's `POST /api/alpha/decisions`, three questions per bout:

| Question | Options |
|---|---|
| `winner` | A, B |
| `method` | A by KO/TKO, A by submission, A by decision, and the same for B |
| `round` | r1 … r3 (or r5), or decision |

Each model returns a probability for every option, which we score with log loss, Brier score and
accuracy.

## Models (prices checked 2026-12-10, per 1M input tokens; output is free)

| OpenRouter ID | Price |
|---|---|
| `typesafe/jev-1.14` | $0.042 |
| `google/gemini-decision-1` | $0.10 |
| `openai/gpt-6-luna-decisions` | $0.10 |

## Design

- **No look-ahead.** Each stat comes from fight-analyser's snapshot, built only from fights
  before the bout.
- **Random sides.** The fighter listed first in the source wins 77% of pre-2012 bouts. A
  deterministic coin flip per bout decides who is shown as "A", so the model can't use the order.
- **No fight-wear features.** The fight-analyser owner excluded them from prediction work, so
  they never reach the model (`lab/extract.py`).
- **Splits.** `tuning` covers 2008–2011 and is used only for prompt work. `test` covers 2012
  onwards. Results get reported by era, with 2018 onwards as the headline.
- **Memorisation.** All three models launched in Sept–Nov 2026, so they may already know old
  results. Three variants measure this:
  - `anon`: stats only, no names or dates.
  - `named`: the same stats plus names and date.
  - `names_only`: names and date, no stats.

  If `named` beats `anon`, or `names_only` beats a coin flip on old fights, the model is recalling
  results rather than predicting them.
- **Comparisons, on the same bouts:**
  - a coin flip, and outcome base rates from earlier years
  - fight-analyser's walk-forward win and method models (2012 onwards)
  - the closing betting line

## Running

```bash
uv sync
cp .env.example .env              # add OPENROUTER_API_KEY
uv run python -m lab.extract      # freeze data/bouts.parquet from fight-analyser
uv run python -m lab.run --dry-run --limit 200            # sample request + cost estimate
uv run python -m lab.run --limit 5 --budget 0.05          # smoke test (Jev, tuning, anon)
uv run python -m lab.run --limit 200 --budget 0.50        # tuning set
uv run python -m lab.score runs/typesafe_jev-1.14__tuning__anon.jsonl
uv run pytest
```

`lab.run` can be resumed. It stops before going over `--budget`, counting the exact
`usage.cost` OpenRouter reports for earlier calls in the same run file.

- `runs/` holds every raw answer. It's committed, because it's the experiment record.
- `results/` holds the scored reports.
- `data/` is derived and stays out of git.

## Cost

About 1,200 input tokens per bout with all three questions in one request:

| Run | Bouts | Jev | Gemini or OpenAI |
|---|---|---|---|
| Tuning set | 200 | ~$0.01 | ~$0.025 each |
| Full test, one variant | 7,018 | ~$0.36 | ~$0.85 each |

## Results log

Newest first. Each entry links its report in `results/`.

- **2026-12-10: Jev 1.14, tuning set (200 bouts, 2008–2011), anon.** Cost $0.018, median
  0.44s per bout, no errors. [Report](results/typesafe_jev-1.14__tuning__anon.md).
  - **Winner:**
    - Picks the winner 62.8% of the time; the closing line gets 72.6% on the same bouts.
    - Ranking quality (AUC) is 0.67, against 0.82 for the market.
    - Badly overconfident. When it says 94%, that fighter wins 66% of the time, so its raw log
      loss (0.839) is worse than a coin flip (0.693).
    - With its confidence scaled down (one factor of about 0.27, cross-validated), log loss is
      0.660: slightly better than a coin flip, though the 95% interval just touches zero. The
      market is at 0.545.
    - This analysis was done ad hoc and isn't in `lab.score` yet.
  - **Method and round:** both are worse than base rates from earlier years. Its pick mix looks
    sensible, but it favours round 2 over round 1, while round 1 finishes are more common.
  - **Takeaway:** a weak winner signal far below the market, and no useful method or round signal
    as asked.
