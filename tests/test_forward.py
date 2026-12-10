import numpy as np

from lab.forward import _pick, corrected


def test_pick_names_the_favourite():
    assert _pick(0.7, "Charles Oliveira", "Diego Lopes") == "Oliveira 70%"
    assert _pick(0.3, "Charles Oliveira", "Diego Lopes") == "Lopes 70%"
    assert _pick(None, "A B", "C D") == "–"
    assert _pick(float("nan"), "A B", "C D") == "–"


def test_correction_pulls_certainty_towards_even():
    answer = {"type": "choice", "probabilities": {"A": 1.0, "B": 0.0}}
    p = corrected(answer, ["A", "B"], 0.04)
    assert 0.6 < p["A"] < 0.7
    assert np.isclose(p["A"] + p["B"], 1.0)
    assert corrected(answer, ["A", "B"], 1.0)["A"] > 0.99
    assert corrected({"type": "refusal"}, ["A", "B"], 0.5) is None
