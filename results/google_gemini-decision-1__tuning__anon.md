# google_gemini-decision-1__tuning__anon

- Bouts answered: 200 (errors: 0)
- Cost: $0.0284 (mean 1420 input tokens per bout)
- Latency: median 0.65s, p95 0.76s

## Winner
Answered 200/200. Accuracy 0.620, Brier 0.2311, mean |p - 0.5| 0.145.

| Comparison | Bouts | Model log loss | Other log loss | Difference [95% CI] |
|---|---|---|---|---|
| vs coin flip (0.5) | 200 | 0.6521 | 0.6931 | -0.0410 [-0.0896, +0.0078] |
| vs closing line | 200 | 0.6521 | 0.5448 | +0.1073 [+0.0578, +0.1585] |

- Same 200 bouts: closing line accuracy 0.726, model 0.620
- Ranking (AUC): model 0.671, closing line 0.819

| Model said | Bouts | Average said | Actually won |
|---|---|---|---|
| 0%–20% | 3 | 0.15 | 0.00 |
| 20%–40% | 37 | 0.31 | 0.41 |
| 40%–60% | 90 | 0.50 | 0.40 |
| 60%–80% | 47 | 0.69 | 0.64 |
| 80%–100% | 23 | 0.85 | 0.78 |

**After confidence scaling** (temperature 0.76 on all bouts; scored out of fold):

| Comparison | Bouts | Model log loss | Other log loss | Difference [95% CI] |
|---|---|---|---|---|
| vs coin flip (0.5) | 200 | 0.6547 | 0.6931 | -0.0384 [-0.0765, +0.0007] |
| vs closing line | 200 | 0.6547 | 0.5448 | +0.1099 [+0.0653, +0.1557] |

## Method (6 outcomes)
Answered 200/200. Top-pick accuracy 0.340, Brier 0.7872.

| Comparison | Bouts | Model log loss | Other log loss | Difference [95% CI] |
|---|---|---|---|---|
| vs base rates from earlier years | 200 | 1.6647 | 1.7606 | -0.0959 [-0.1872, -0.0109] |

**After confidence scaling** (temperature 0.74; scored out of fold):

| Comparison | Bouts | Model log loss | Other log loss | Difference [95% CI] |
|---|---|---|---|---|
| vs base rates from earlier years | 200 | 1.6619 | 1.7606 | -0.0987 [-0.1675, -0.0353] |

## Round (finish round or decision)
Answered 200/200. Top-pick accuracy 0.480, Brier 0.6697.

| Comparison | Bouts | Model log loss | Other log loss | Difference [95% CI] |
|---|---|---|---|---|
| vs base rates from earlier years | 200 | 1.2359 | 1.2721 | -0.0362 [-0.1004, +0.0250] |

**After confidence scaling** (temperature 0.78; scored out of fold):

| Comparison | Bouts | Model log loss | Other log loss | Difference [95% CI] |
|---|---|---|---|---|
| vs base rates from earlier years | 200 | 1.2323 | 1.2721 | -0.0398 [-0.0900, +0.0067] |

