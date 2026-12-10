# typesafe_jev-1.14__tuning__named

- Bouts answered: 200 (errors: 0)
- Cost: $0.0182 (mean 2170 input tokens per bout)
- Latency: median 0.44s, p95 0.49s

## Winner
Answered 200/200. Accuracy 0.684, Brier 0.2216, mean |p - 0.5| 0.283.

| Comparison | Bouts | Model log loss | Other log loss | Difference [95% CI] |
|---|---|---|---|---|
| vs coin flip (0.5) | 200 | 0.6514 | 0.6931 | -0.0417 [-0.1373, +0.0617] |
| vs closing line | 200 | 0.6514 | 0.5448 | +0.1066 [+0.0197, +0.1971] |

- Same 200 bouts: closing line accuracy 0.726, model 0.684
- Ranking (AUC): model 0.741, closing line 0.819

| Model said | Bouts | Average said | Actually won |
|---|---|---|---|
| 0%–20% | 41 | 0.10 | 0.22 |
| 20%–40% | 40 | 0.29 | 0.30 |
| 40%–60% | 26 | 0.50 | 0.62 |
| 60%–80% | 36 | 0.69 | 0.53 |
| 80%–100% | 57 | 0.92 | 0.75 |

**After confidence scaling** (temperature 0.52 on all bouts; scored out of fold):

| Comparison | Bouts | Model log loss | Other log loss | Difference [95% CI] |
|---|---|---|---|---|
| vs coin flip (0.5) | 200 | 0.6015 | 0.6931 | -0.0916 [-0.1438, -0.0379] |
| vs closing line | 200 | 0.6015 | 0.5448 | +0.0567 [+0.0043, +0.1078] |

## Method (6 outcomes)
Answered 200/200. Top-pick accuracy 0.340, Brier 0.8168.

| Comparison | Bouts | Model log loss | Other log loss | Difference [95% CI] |
|---|---|---|---|---|
| vs base rates from earlier years | 200 | 1.7705 | 1.7606 | +0.0099 [-0.1339, +0.1495] |

**After confidence scaling** (temperature 0.50; scored out of fold):

| Comparison | Bouts | Model log loss | Other log loss | Difference [95% CI] |
|---|---|---|---|---|
| vs base rates from earlier years | 200 | 1.6607 | 1.7606 | -0.0999 [-0.1752, -0.0281] |

## Round (finish round or decision)
Answered 200/200. Top-pick accuracy 0.375, Brier 0.7367.

| Comparison | Bouts | Model log loss | Other log loss | Difference [95% CI] |
|---|---|---|---|---|
| vs base rates from earlier years | 200 | 1.3672 | 1.2721 | +0.0951 [+0.0102, +0.1732] |

**After confidence scaling** (temperature 0.60; scored out of fold):

| Comparison | Bouts | Model log loss | Other log loss | Difference [95% CI] |
|---|---|---|---|---|
| vs base rates from earlier years | 200 | 1.3508 | 1.2721 | +0.0787 [+0.0117, +0.1405] |

