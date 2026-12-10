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

## Method (6 outcomes)
Answered 200/200. Top-pick accuracy 0.330, Brier 0.8514.

| Comparison | Bouts | Model log loss | Other log loss | Difference [95% CI] |
|---|---|---|---|---|
| vs base rates from earlier years | 200 | 1.9326 | 1.7606 | +0.1720 [+0.0064, +0.3464] |

## Round (finish round or decision)
Answered 200/200. Top-pick accuracy 0.345, Brier 0.7486.

| Comparison | Bouts | Model log loss | Other log loss | Difference [95% CI] |
|---|---|---|---|---|
| vs base rates from earlier years | 200 | 1.3926 | 1.2721 | +0.1205 [+0.0291, +0.2126] |

