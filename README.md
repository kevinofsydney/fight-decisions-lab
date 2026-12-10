# Can a decision model call a UFC fight?

In late 2026 Google, OpenAI and a startup called TypeSafe each released a "decision model".
These aren't chatbots. You send a block of data and a few multiple-choice questions, and you get
back a probability for every option in under a second, for a fraction of a cent. They're built
for classification jobs: routing tickets, moderating content, triaging forms.

I wanted to know whether one could predict a fight. I gave each model the pre-fight statistics
for 7,018 UFC bouts and asked three questions: who wins, how, and when it ends. Then I compared
the answers with what actually happened.

**Short answer:** all three do better than a coin flip at picking the winner, but they fall well
short of the betting market. They also trail a simple statistical model built from the same
numbers, and they add nothing the market doesn't already know. Gemini Decision 1 is the only one
whose probabilities you could use as they come. The most interesting finding was a side effect:
these models remember fights. Given nothing but two names and a date, one of them picked
historical winners more accurately than the bookmakers did.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/img/winner-accuracy-dark.svg">
  <img alt="Bar chart of winners picked correctly on 4,374 UFC bouts from 2018 to 2026. Closing betting line 67.3%, fight-analyser model 62.0%, Gemini Decision 1 60.7%, GPT-6 Luna Decisions 60.4%, Jev 1.14 59.5%. A coin flip gets 50%." src="docs/img/winner-accuracy-light.svg" width="696">
</picture>

## What gets sent, and what comes back

Each bout is one request. The `state` holds everything the model sees. The fighters are labelled
A and B, with no names or dates, and a coin flip decides who is A. The `questions` hold the
three things I want answered. Here is one real request, trimmed: the full version has 49 stats
per fighter and comes to about 1,400–2,200 tokens, depending on the model's tokenizer.

```jsonc
// POST https://openrouter.ai/api/alpha/decisions
{
  "model": "typesafe/jev-1.14",
  "state": {
    "task": "You are predicting the result of a professional UFC bout from pre-fight information only. Every statistic was computed from fights before this one. Draws and no contests are excluded, so exactly one fighter wins. A null value means the statistic is unknown.",
    "bout": {
      "division": "UFC Featherweight Title Bout",
      "sex": "M",
      "title_fight": true,
      "scheduled_rounds": 5
    },
    "stats": {
      "Age (years)":            { "A": 27.762,   "B": 32.895 },
      "Reach (cm)":             { "A": 175.3,    "B": 175.3 },
      "UFC fights":             { "A": 7.0,      "B": 29.0 },
      "UFC wins":               { "A": 7.0,      "B": 22.0 },
      "Streak (fights)":        { "A": 7.0,      "B": 3.0 },
      "Finish rate":            { "A": 0.714,    "B": 0.591 },
      "Elo rating (pts)":       { "A": 1637.233, "B": 1728.428 },
      "Striking accuracy":      { "A": 0.463,    "B": 0.481 },
      "Takedown defence":       { "A": 0.929,    "B": 0.841 },
      "Submission threat index":{ "A": 182.228,  "B": 68.23 },
      "Durability index":       { "A": 103.392,  "B": 322.3 }
      // ... 38 more
    }
  },
  "questions": {
    "winner": {
      "type": "choice",
      "instructions": "Which fighter wins this bout?",
      "criteria": { "A": "Fighter A wins", "B": "Fighter B wins" }
    },
    "method": {
      "type": "choice",
      "instructions": "Who wins, and by what method?",
      "criteria": {
        "a_ko_tko": "Fighter A wins by KO or TKO",
        "a_sub":    "Fighter A wins by submission",
        "a_dec":    "Fighter A wins by decision",
        "b_ko_tko": "Fighter B wins by KO or TKO",
        "b_sub":    "Fighter B wins by submission",
        "b_dec":    "Fighter B wins by decision"
      }
    },
    "round": {
      "type": "choice",
      "instructions": "When does the fight end?",
      "criteria": {
        "r1": "The fight is stopped in round 1",
        "r2": "The fight is stopped in round 2",
        "r3": "The fight is stopped in round 3",
        "r4": "The fight is stopped in round 4",
        "r5": "The fight is stopped in round 5",
        "decision": "The fight goes all 5 rounds to the judges"
      }
    }
  }
}
```

Jev's reply, unedited apart from line breaks. It took 0.43 seconds and cost $0.000094. Jev
reported 161 output tokens, but only input is billed:

```json
{
  "model": "typesafe/jev-1.14-20261014",
  "answers": {
    "winner": { "type": "choice", "choice": "B",
                "probabilities": { "A": 0.32, "B": 0.68 }, "confidence": 0.36 },
    "method": { "type": "choice", "choice": "b_dec",
                "probabilities": { "a_ko_tko": 0.09, "a_sub": 0.12, "a_dec": 0.09,
                                   "b_ko_tko": 0.28, "b_sub": 0.01, "b_dec": 0.41 },
                "confidence": 0.29 },
    "round":  { "type": "choice", "choice": "decision",
                "probabilities": { "r1": 0.08, "r2": 0.15, "r3": 0.16,
                                   "r4": 0.10, "r5": 0.16, "decision": 0.35 },
                "confidence": 0.22 }
  },
  "usage": { "input_tokens": 2233, "output_tokens": 161, "cost": 0.000094 }
}
```

Fighter A was Ilia Topuria and fighter B was Max Holloway (UFC 308, October 2024). Here's how
everyone called it:

| | Topuria wins | Most likely method | Most likely ending |
|---|---|---|---|
| Jev 1.14 | 32% | Holloway by decision (41%) | Decision (35%) |
| Gemini Decision 1 | 38% | Holloway by decision (39%) | Decision (50%) |
| GPT-6 Luna Decisions | 76% | Topuria by decision (54%) | Decision (78%) |
| fight-analyser model | 31% | | |
| Closing betting line | 71% | | |
| **What happened** | **Topuria** | **Topuria by KO** | **Round 3** |

On paper, Holloway's numbers look stronger: more experience, more volume, a far better
durability score. The market saw something the stats didn't. Over 4,374 recent bouts, that
pattern holds.

## Results

Everything below covers 2018–2026: 4,374 bouts that all three models answered, with a closing
line and a prediction from [fight-analyser](https://github.com/kevinofsydney/fight-analyser), the
project this data comes from. Every number compares predictors on exactly the same fights.

I score probabilities with **log loss**, which rewards being right and punishes being confidently
wrong. Lower is better. Always saying 50/50 scores 0.693.

### Picking the winner

| | Winners picked | Ranking (AUC) | Log loss, as returned | Log loss, corrected |
|---|---|---|---|---|
| Closing betting line | 67.3% | 0.738 | 0.601 | |
| fight-analyser model | 62.0% | 0.667 | 0.648 | |
| Gemini Decision 1 | 60.7% | 0.653 | 0.662 | 0.658 |
| GPT-6 Luna Decisions | 60.4% | 0.633 | 2.723 | 0.671 |
| Jev 1.14 | 59.5% | 0.625 | 0.857 | 0.671 |
| Coin flip | 50% | 0.500 | 0.693 | |

"Corrected" means each model's confidence is rescaled by a single factor, learned on separate
fights from 2008–2011 and applied unchanged here. That's the fairest reading of what the model
knows. After correction, all three beat a coin flip by a margin well clear of noise (95%
intervals in [`results/summary.json`](results/summary.json)). All three still trail both
benchmarks.

### How honest are the probabilities?

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/img/calibration-dark.svg">
  <img alt="Calibration chart. Gemini Decision 1 tracks the diagonal reasonably well. Jev 1.14 and GPT-6 Luna Decisions are much flatter: when they say 90% or more, the fighter wins about 60–65% of the time." src="docs/img/calibration-light.svg" width="696">
</picture>

If a model says 80%, the fighter should win about 80% of the time. Gemini comes close. The
other two are badly overconfident:

- **Jev** gives one fighter 90% or more in 30% of bouts, and those fighters win about two times
  in three.
- **GPT-6 Luna Decisions** goes further: it says 0% or 100% in 43% of bouts. One confident miss
  like that costs more than many correct calls earn, which is why its raw log loss (2.7) is
  four times worse than a coin flip.

The correction fixes much of this, but only because I had labelled past fights to learn it from.

### How and when the fight ends

Log loss again, against a baseline that predicts from how fights ended in earlier years:

| | Method (6 outcomes) | Round (finish round or decision) |
|---|---|---|
| Base rates from earlier years | 1.717 | 1.230 |
| fight-analyser model | **1.600** | |
| Gemini Decision 1 | 1.637 | **1.202** |
| Jev 1.14 | 1.685 | 1.333 |
| GPT-6 Luna Decisions | 1.685 | 1.342 |

All three beat the base rates on method, and Gemini clearly leads the three. On round, Gemini
is slightly better than the base rates and the other two are worse. fight-analyser doesn't
predict the round.

### Do they add anything to the market?

No. I fitted a small model on the closing line alone, then on the closing line plus each
decision model's probability (cross-validated on the same 4,374 bouts). Adding a decision model
didn't improve log loss for any of the three. If you're betting, these models tell you nothing
the price doesn't.

### Earlier years

The same picture holds in every era. Corrected winner log loss:

| | 2012–2015 (1,647) | 2016–2019 (1,885) | 2020–2026 (3,410) |
|---|---|---|---|
| Closing betting line | 0.608 | 0.617 | 0.597 |
| fight-analyser model | 0.673 | 0.660 | 0.644 |
| Gemini Decision 1 | 0.672 | 0.668 | 0.655 |
| Jev 1.14 | 0.671 | 0.681 | 0.668 |
| GPT-6 Luna Decisions | 0.675 | 0.679 | 0.668 |

In 2012–2015 the decision models match fight-analyser. That's mostly because fight-analyser has
less fight history to learn from in those years.

### They remember the fights

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/img/memorisation-dark.svg">
  <img alt="Bar chart for Jev 1.14 on 200 bouts from 2008 to 2011. Stats only 62.8%, stats plus names 68.4%, names only with no stats 75.1%. The closing betting line got 73% on the same bouts." src="docs/img/memorisation-light.svg" width="696">
</picture>

Before the main run I tried Jev on 200 bouts from 2008–2011 in three ways: stats only, stats plus
the fighters' names and the date, and names and the date with no stats at all.

With names alone it picked 75% of winners, and it ranked fighters slightly better than the
closing line did. No amount of pre-fight insight beats the market like that. The model has seen these
results, or at least how these careers turned out, in its training data. Adding names to the
stats helped too.

So any historical test that shows a decision model the fighters' names is measuring memory,
not prediction. That's why every result above uses anonymised bouts. For these models, the only
fully clean test is a forward one: predictions logged before the fight happens.

## Forward test

A backtest can only use fights that already happened, and these models may have read about
those. The cleanest test is a fight that hasn't happened yet. Before each card I log every
model's prediction, with a timestamp and the market price at that moment, then score them once
the results are in. Since memory can't help with a fight that hasn't happened, these runs
also run the other two versions from the memory test: stats with names, and names alone.

| Card | Date | Predictions | Status |
|---|---|---|---|
| [UFC 335: Oliveira vs. Lopes](forward/2026-12-12/README.md) | 2026-12-12 | 13 bouts × 3 models × 3 variants | Awaiting results |

```bash
uv run python -m lab.forward predict    # next scheduled card
uv run python -m lab.forward score --event-date 2026-12-12   # after the results are in
```

A handful of cards won't settle anything on their own (the backtest needed thousands of bouts
to separate these models), but over time they'll show whether the backtest numbers hold on
fights no model could have seen.

## How I kept it fair

- **Nothing from the future.** Every stat comes from fights before the bout in question. The
  confidence corrections are learned on 2008–2011 and never see the test fights.
- **Shuffled corners.** In the source data, the fighter listed first wins 77% of pre-2012 bouts.
  A fixed coin flip per bout decides who is shown as A, so "pick A" is worth nothing.
- **Same fights for everyone.** Each comparison uses only bouts that every predictor in it
  answered, and the 95% intervals are paired bootstrap intervals.
- **No odds in the prompt.** The models see fighter statistics only: no betting lines, and no
  predictions from other models.
- **One prompt, not tuned.** Every model got the same request format. A better prompt might help
  a little, but I didn't want to tune on the test set.

## Cost

| Run | Bouts | Jev 1.14 | Gemini Decision 1 | GPT-6 Luna Decisions |
|---|---|---|---|---|
| Tuning set, 2008–2011 (Jev also ran the two memory tests) | 200 | $0.042 | $0.028 | $0.028 |
| Full test (2012–2026) | 7,018 | $0.63 | $1.01 | $0.99 |

**Total: $2.73 for 22,054 requests.** Prices per million input tokens, via OpenRouter: Jev
$0.042, Gemini and OpenAI $0.10, with output free. Median response times were 0.35 seconds
(OpenAI), 0.43 (Jev) and 0.65 (Gemini).

## Limitations

- The stats are UFC-only. Fighters on their UFC debut arrive with almost no data, and those
  fights are where the market's edge is largest.
- A model might still recognise some famous fights from the stats alone. Stats-only accuracy sits
  far below the names-only run, so I think this effect is small, but I can't rule it out.
- OpenRouter's decisions endpoint is in alpha. Model versions are pinned in every saved
  response, because results may change as providers update the models.

## Running it yourself

The code reads its data from a local checkout of
[fight-analyser](https://github.com/kevinofsydney/fight-analyser). You'll also need an
[OpenRouter](https://openrouter.ai) key.

```bash
uv sync
cp .env.example .env                       # add OPENROUTER_API_KEY; set FIGHTDB_REPO if needed
uv run python -m lab.extract               # freeze one row per bout into data/bouts.parquet
uv run python -m lab.run --dry-run         # print a sample request and a cost estimate
uv run python -m lab.run --model google/gemini-decision-1 --split test --limit 0 --budget 2
uv run python -m lab.score runs/google_gemini-decision-1__test__anon.jsonl
uv run python -m lab.summary               # headline numbers -> results/summary.json
uv run python -m lab.charts                # charts -> docs/img/
uv run pytest
```

`lab.run` picks up where it left off, and it stops before spending more than `--budget`
dollars, using the exact cost OpenRouter reports for each call.

| Path | What's in it |
|---|---|
| `lab/` | Extract, prompt builder, API client, scoring, summary, charts |
| `runs/` | Every raw response, one JSON line per bout |
| `results/` | A scored report per run, and `summary.json` behind the tables above |
| `docs/NOTEBOOK.md` | Dated working notes, including the tuning runs |
