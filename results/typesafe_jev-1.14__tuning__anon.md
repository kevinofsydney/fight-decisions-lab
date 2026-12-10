# typesafe_jev-1.14__tuning__anon

- Bouts answered: 200 (errors: 0)
- Cost: $0.0179 (mean 2130 input tokens per bout)
- Latency: median 0.44s, p95 0.52s

## Winner
Answered 200/200. Accuracy 0.628, Brier 0.2669, mean |p - 0.5| 0.310.

| Comparison | Bouts | Model log loss | Other log loss | Difference [95% CI] |
|---|---|---|---|---|
| vs coin flip (0.5) | 200 | 0.8391 | 0.6931 | +0.1460 [+0.0071, +0.2989] |
| vs closing line | 200 | 0.8391 | 0.5448 | +0.2943 [+0.1659, +0.4353] |

- Same 200 bouts: closing line accuracy 0.726, model 0.628
- Ranking (AUC): model 0.670, closing line 0.819

| Model said | Bouts | Average said | Actually won |
|---|---|---|---|
| 0%–20% | 48 | 0.09 | 0.35 |
| 20%–40% | 40 | 0.28 | 0.28 |
| 40%–60% | 23 | 0.49 | 0.61 |
| 60%–80% | 27 | 0.70 | 0.59 |
| 80%–100% | 62 | 0.94 | 0.66 |

**After confidence scaling** (temperature 0.28 on all bouts; scored out of fold):

| Comparison | Bouts | Model log loss | Other log loss | Difference [95% CI] |
|---|---|---|---|---|
| vs coin flip (0.5) | 200 | 0.6606 | 0.6931 | -0.0326 [-0.0732, +0.0099] |
| vs closing line | 200 | 0.6606 | 0.5448 | +0.1157 [+0.0726, +0.1606] |

## Method (6 outcomes)
Answered 200/200. Top-pick accuracy 0.330, Brier 0.8514.

| Comparison | Bouts | Model log loss | Other log loss | Difference [95% CI] |
|---|---|---|---|---|
| vs base rates from earlier years | 200 | 1.9326 | 1.7606 | +0.1720 [+0.0064, +0.3464] |

**After confidence scaling** (temperature 0.36; scored out of fold):

| Comparison | Bouts | Model log loss | Other log loss | Difference [95% CI] |
|---|---|---|---|---|
| vs base rates from earlier years | 200 | 1.7174 | 1.7606 | -0.0433 [-0.1076, +0.0218] |

## Round (finish round or decision)
Answered 200/200. Top-pick accuracy 0.345, Brier 0.7486.

| Comparison | Bouts | Model log loss | Other log loss | Difference [95% CI] |
|---|---|---|---|---|
| vs base rates from earlier years | 200 | 1.3926 | 1.2721 | +0.1205 [+0.0291, +0.2126] |

**After confidence scaling** (temperature 0.50; scored out of fold):

| Comparison | Bouts | Model log loss | Other log loss | Difference [95% CI] |
|---|---|---|---|---|
| vs base rates from earlier years | 200 | 1.3586 | 1.2721 | +0.0865 [+0.0201, +0.1523] |

