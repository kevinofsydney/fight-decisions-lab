# openai_gpt-6-luna-decisions__tuning__anon

- Bouts answered: 200 (errors: 0)
- Cost: $0.0281 (mean 1407 input tokens per bout)
- Latency: median 0.35s, p95 0.40s

## Winner
Answered 200/200. Accuracy 0.623, Brier 0.3270, mean |p - 0.5| 0.415.

| Comparison | Bouts | Model log loss | Other log loss | Difference [95% CI] |
|---|---|---|---|---|
| vs coin flip (0.5) | 200 | 2.8814 | 0.6931 | +2.1882 [+1.5421, +2.9291] |
| vs closing line | 200 | 2.8814 | 0.5448 | +2.3366 [+1.6978, +3.0628] |

- Same 200 bouts: closing line accuracy 0.726, model 0.623
- Ranking (AUC): model 0.654, closing line 0.819

| Model said | Bouts | Average said | Actually won |
|---|---|---|---|
| 0%–20% | 56 | 0.04 | 0.30 |
| 20%–40% | 9 | 0.28 | 0.44 |
| 40%–60% | 14 | 0.50 | 0.50 |
| 60%–80% | 12 | 0.70 | 0.17 |
| 80%–100% | 109 | 0.98 | 0.63 |

**After confidence scaling** (temperature 0.04 on all bouts; scored out of fold):

| Comparison | Bouts | Model log loss | Other log loss | Difference [95% CI] |
|---|---|---|---|---|
| vs coin flip (0.5) | 200 | 0.6740 | 0.6931 | -0.0192 [-0.0508, +0.0124] |
| vs closing line | 200 | 0.6740 | 0.5448 | +0.1291 [+0.0877, +0.1714] |

## Method (6 outcomes)
Answered 200/200. Top-pick accuracy 0.330, Brier 1.0981.

| Comparison | Bouts | Model log loss | Other log loss | Difference [95% CI] |
|---|---|---|---|---|
| vs base rates from earlier years | 200 | 4.4764 | 1.7606 | +2.7158 [+2.0051, +3.4358] |

**After confidence scaling** (temperature 0.10; scored out of fold):

| Comparison | Bouts | Model log loss | Other log loss | Difference [95% CI] |
|---|---|---|---|---|
| vs base rates from earlier years | 200 | 1.7019 | 1.7606 | -0.0587 [-0.1252, +0.0061] |

## Round (finish round or decision)
Answered 200/200. Top-pick accuracy 0.445, Brier 0.8634.

| Comparison | Bouts | Model log loss | Other log loss | Difference [95% CI] |
|---|---|---|---|---|
| vs base rates from earlier years | 200 | 2.1954 | 1.2721 | +0.9233 [+0.5356, +1.3292] |

**After confidence scaling** (temperature 0.12; scored out of fold):

| Comparison | Bouts | Model log loss | Other log loss | Difference [95% CI] |
|---|---|---|---|---|
| vs base rates from earlier years | 200 | 1.3647 | 1.2721 | +0.0926 [+0.0225, +0.1590] |

