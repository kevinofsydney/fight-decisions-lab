from collections import Counter

import numpy as np
import pandas as pd

from lab.score import baseline_round, brier, logloss, walk_forward_rates


def test_logloss_and_brier():
    assert np.isclose(logloss(np.array([1.0]))[0], 0.0)
    assert np.isclose(logloss(np.array([0.5]))[0], np.log(2))
    assert np.isclose(brier([{"a": 1.0, "b": 0.0}], ["a"])[0], 0.0)
    assert np.isclose(brier([{"a": 0.5, "b": 0.5}], ["a"])[0], 0.5)


def test_walk_forward_rates_ignore_same_and_later_years():
    bouts = pd.DataFrame(
        {
            "year": [2010, 2011, 2011, 2012],
            "scheduled_rounds": [3, 3, 3, 3],
            "round_label": ["r1", "decision", "decision", "r2"],
        }
    )
    rates = walk_forward_rates(bouts, "round_label", "scheduled_rounds")
    assert rates[(2011, 3)] == Counter({"r1": 1})
    assert rates[(2012, 3)] == Counter({"r1": 1, "decision": 2})
    row = pd.Series({"year": 2011, "scheduled_rounds": 3})
    probs = baseline_round(row, rates)
    assert np.isclose(sum(probs.values()), 1.0)
    assert probs["r1"] > probs["r2"]


def test_tempering_softens_an_overconfident_model():
    from lab.score import auc, tempered

    rng = np.random.default_rng(1)
    true_p = rng.uniform(0.3, 0.7, 2000)
    won = rng.uniform(size=2000) < true_p
    # Reports 0.95 / 0.05 whenever the real chance is above / below 0.5.
    said = np.where(true_p > 0.5, 0.95, 0.05)
    probs = [{"A": s, "B": 1 - s} for s in said]
    truth = ["A" if w else "B" for w in won]
    ll, t = tempered(probs, truth)
    raw = logloss(np.where(won, said, 1 - said))
    assert t < 0.5
    assert ll.mean() < raw.mean()
    assert 0.5 < auc(said, won.astype(int)) < 0.7
