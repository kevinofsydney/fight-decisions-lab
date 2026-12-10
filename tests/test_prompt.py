import json
import math

import pytest

from lab.extract import EXCLUDED_KEYS, shown_as_a
from lab.prompt import build_questions, build_state

GLOSSARY = {
    "slpm": {"label": "Sig. strikes landed / min", "unit": "per min", "group": "Striking"},
    "win_pct": {"label": "UFC win %", "unit": "%", "group": "Record"},
}

ROW = {
    "event_date": "2010-03-27",
    "weight_class": "Lightweight",
    "sex": "M",
    "is_title": False,
    "scheduled_rounds": 3,
    "a_name": "Alpha Fighter",
    "b_name": "Bravo Fighter",
    "a_stance": "Orthodox",
    "b_stance": "Southpaw",
    "a_slpm": 3.14159,
    "b_slpm": float("nan"),
    "a_win_pct": 0.5,
    "b_win_pct": None,
}


def test_anon_state_hides_names_and_dates():
    text = json.dumps(build_state(ROW, GLOSSARY, "anon"))
    assert "Alpha" not in text and "Bravo" not in text and "2010" not in text


def test_named_state_includes_names_and_date():
    state = build_state(ROW, GLOSSARY, "named")
    assert state["bout"]["fighter_a"] == "Alpha Fighter"
    assert state["bout"]["date"] == "2010-03-27"
    assert "stats" in state


def test_names_only_has_no_stats():
    state = build_state(ROW, GLOSSARY, "names_only")
    assert "stats" not in state


def test_missing_values_become_null_not_zero():
    stats = build_state(ROW, GLOSSARY, "anon")["stats"]
    slpm = next(v for k, v in stats.items() if k.startswith("Sig. strikes"))
    assert slpm == {"A": 3.142, "B": None}
    assert stats["UFC win %"] == {"A": 0.5, "B": None}


def test_unknown_variant_rejected():
    with pytest.raises(ValueError):
        build_state(ROW, GLOSSARY, "spoiler")


@pytest.mark.parametrize("rounds", [3, 5])
def test_round_options_follow_scheduled_rounds(rounds):
    q = build_questions(rounds)
    assert list(q["round"]["criteria"]) == [f"r{i}" for i in range(1, rounds + 1)] + ["decision"]
    assert len(q["method"]["criteria"]) == 6


def test_side_flip_is_deterministic_and_balanced():
    ids = [f"bout{i}" for i in range(2000)]
    assert [shown_as_a(b, True) for b in ids] == [shown_as_a(b, True) for b in ids]
    assert all(shown_as_a(b, True) != shown_as_a(b, False) for b in ids)
    share = sum(shown_as_a(b, True) for b in ids) / len(ids)
    assert math.isclose(share, 0.5, abs_tol=0.05)


def test_wear_related_keys_excluded():
    assert {"last_ko_loss", "last_five_round_war"} <= EXCLUDED_KEYS


def test_state_is_strict_json_when_bout_fields_are_missing():
    import pandas as pd

    row = ROW | {"weight_class": float("nan"), "sex": pd.NA, "a_stance": None}
    for variant in ("anon", "named", "names_only"):
        json.dumps(build_state(row, GLOSSARY, variant), allow_nan=False)
