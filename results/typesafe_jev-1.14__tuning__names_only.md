# typesafe_jev-1.14__tuning__names_only

- Bouts answered: 200 (errors: 0)
- Cost: $0.0060 (mean 711 input tokens per bout)
- Latency: median 0.42s, p95 0.49s

## Winner
Answered 200/200. Accuracy 0.751, Brier 0.1711, mean |p - 0.5| 0.172.

| Comparison | Bouts | Model log loss | Other log loss | Difference [95% CI] |
|---|---|---|---|---|
| vs coin flip (0.5) | 200 | 0.5188 | 0.6931 | -0.1744 [-0.2152, -0.1307] |
| vs closing line | 200 | 0.5188 | 0.5448 | -0.0261 [-0.0738, +0.0242] |

- Same 200 bouts: closing line accuracy 0.726, model 0.751
- Ranking (AUC): model 0.844, closing line 0.819

| Model said | Bouts | Average said | Actually won |
|---|---|---|---|
| 0%–20% | 15 | 0.14 | 0.07 |
| 20%–40% | 51 | 0.30 | 0.20 |
| 40%–60% | 62 | 0.51 | 0.48 |
| 60%–80% | 59 | 0.69 | 0.76 |
| 80%–100% | 13 | 0.85 | 1.00 |

**After confidence scaling** (temperature 1.84 on all bouts; scored out of fold):

| Comparison | Bouts | Model log loss | Other log loss | Difference [95% CI] |
|---|---|---|---|---|
| vs coin flip (0.5) | 200 | 0.4959 | 0.6931 | -0.1973 [-0.2676, -0.1226] |
| vs closing line | 200 | 0.4959 | 0.5448 | -0.0490 [-0.1177, +0.0268] |

## Method (6 outcomes)
Answered 200/200. Top-pick accuracy 0.375, Brier 0.7471.

| Comparison | Bouts | Model log loss | Other log loss | Difference [95% CI] |
|---|---|---|---|---|
| vs base rates from earlier years | 200 | 1.5497 | 1.7606 | -0.2109 [-0.2762, -0.1467] |

**After confidence scaling** (temperature 1.38; scored out of fold):

| Comparison | Bouts | Model log loss | Other log loss | Difference [95% CI] |
|---|---|---|---|---|
| vs base rates from earlier years | 200 | 1.5343 | 1.7606 | -0.2264 [-0.3128, -0.1410] |

## Round (finish round or decision)
Answered 200/200. Top-pick accuracy 0.475, Brier 0.6608.

| Comparison | Bouts | Model log loss | Other log loss | Difference [95% CI] |
|---|---|---|---|---|
| vs base rates from earlier years | 200 | 1.2235 | 1.2721 | -0.0486 [-0.1023, +0.0025] |

**After confidence scaling** (temperature 1.38; scored out of fold):

| Comparison | Bouts | Model log loss | Other log loss | Difference [95% CI] |
|---|---|---|---|---|
| vs base rates from earlier years | 200 | 1.2152 | 1.2721 | -0.0569 [-0.1187, +0.0027] |

