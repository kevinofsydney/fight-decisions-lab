# Lab notebook

Dated working notes, newest first. The README has the write-up; this file keeps the trail of how
we got there, including the tuning-set runs on 2008–2011 bouts.

- **2026-12-10: does a later cutoff help?** The owner asked whether training on bouts up to
  2020, 2022 or 2024 and testing on the fights after would lift the decision models. These
  models are used zero-shot and can't be fine-tuned, so the only fitted piece is the confidence
  correction. That can't change which fighter is favoured, so accuracy is identical under any
  cutoff. Refitting the correction on the years before each cutoff left log loss within ±0.001.

  | Test window | Bouts | Market | fight-analyser | Gemini | GPT-6 Luna | Jev |
  |---|---|---|---|---|---|---|
  | 2020–2026 | 3,410 | 68.4% | 62.3% | 61.8% | 61.0% | 59.9% |
  | 2022–2026 | 2,486 | 69.3% | 63.2% | 62.1% | 61.4% | 60.0% |
  | 2024–2026 | 1,497 | 70.2% | 63.7% | 62.7% | 62.2% | 60.6% |

  Every predictor scores a little higher on recent fights, the market most of all, so the gaps
  don't close. Things that could move the needle: few-shot examples in the state (past fights
  with results), a different prompt, or using the models' answers as inputs to fight-analyser's
  own model.

- **2026-12-10: full test, anon, all three models (7,018 bouts, 2012–2026).** 21,054 requests,
  no errors, $2.63. The README tables come from `lab.summary`, which scores every predictor on
  the bouts they all share (4,374 from 2018 onwards) and corrects confidence with temperatures
  fitted on the tuning runs: Jev 0.28 / 0.36 / 0.50, Gemini 0.76 / 0.74 / 0.78, GPT-6 Luna
  0.04 / 0.10 / 0.12 (winner / method / round).
  - The tuning-set picture held up. All three models beat a coin flip once corrected, now with
    clear intervals. All three are behind fight-analyser and well behind the closing line.
  - Stacking on the closing line: none of the three models improves it.
  - GPT-6 Luna says 0% or 100% in 43% of bouts; Jev says ≥90% or ≤10% in 30%; Gemini almost
    never goes past 90%.
  - Topuria vs Holloway is the README's worked example. The bout id is `ebf7cea27b83c432`.

- **2026-12-10: comparison round on the tuning set (200 bouts, 2008–2011).** Four runs for
  $0.081, 800 answers, no errors. `lab.score` now adds ranking quality (AUC), a calibration
  table, and log loss after one-parameter confidence scaling, fitted out of fold.

  Winner (closing line on the same bouts: accuracy 0.726, AUC 0.819, log loss 0.545):

  | Run | Accuracy | AUC | Raw log loss | Scaled log loss | Scaled vs coin flip [95% CI] |
  |---|---|---|---|---|---|
  | Jev, anon | 0.628 | 0.670 | 0.839 | 0.661 | −0.033 [−0.073, +0.010] |
  | Gemini Decision 1, anon | 0.620 | 0.671 | 0.652 | 0.655 | −0.038 [−0.077, +0.001] |
  | GPT-6 Luna Decisions, anon | 0.623 | 0.654 | 2.881 | 0.674 | −0.019 [−0.051, +0.012] |
  | Jev, named | 0.684 | 0.741 | 0.651 | 0.602 | −0.092 [−0.144, −0.038] |
  | Jev, names only | **0.751** | **0.844** | 0.519 | 0.496 | −0.197 [−0.268, −0.123] |

  Method and round, log loss against base rates from earlier years (negative is better):

  | Run | Method raw | Method scaled | Round raw | Round scaled |
  |---|---|---|---|---|
  | Jev, anon | +0.172 | −0.043 [−0.108, +0.022] | +0.121 | +0.087 [+0.020, +0.152] |
  | Gemini, anon | **−0.096 [−0.187, −0.011]** | −0.099 [−0.168, −0.035] | −0.036 | −0.040 [−0.090, +0.007] |
  | GPT-6 Luna, anon | +2.716 | −0.059 [−0.125, +0.006] | +0.923 | +0.093 [+0.023, +0.159] |
  | Jev, named | +0.010 | −0.100 [−0.175, −0.028] | +0.095 | +0.079 [+0.012, +0.141] |
  | Jev, names only | −0.211 | −0.227 [−0.313, −0.141] | −0.049 | −0.057 [−0.119, +0.003] |

  - **Memorisation is real.** With no stats at all, Jev picks 75% of winners and ranks fighters
    better than the closing line. Pre-fight knowledge can't beat the market like that, so the
    model knows these fights or these careers. Adding names to the stats also helps (named
    beats anon). Any historical test that shows names is contaminated, and only `anon` and
    forward tests mean anything.
  - **From stats alone, all three are weak on the winner.** Each picks about 62% of winners
    (the market gets 73%) with an AUC of about 0.67. After scaling, all three sit just below a
    coin flip, and no interval clears zero on 200 bouts.
  - **Calibration differs a lot.**
    - Gemini comes almost calibrated out of the box (fitted temperature 0.76).
    - Jev is very overconfident (0.28).
    - GPT-6 Luna Decisions is extremely overconfident: it often returns near-certain
      probabilities (temperature 0.04), so its raw log loss is unusable.
  - **Gemini is the only anon model with a method signal:** its method log loss beats base rates
    both raw and scaled. None beats base rates on round once scaled, and Jev and OpenAI are
    worse.

- **2026-12-10: Jev 1.14, tuning set (200 bouts, 2008–2011), anon.** Cost $0.018, median
  0.44s per bout, no errors. [Report](../results/typesafe_jev-1.14__tuning__anon.md).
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
