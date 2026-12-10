import json

import httpx
import pytest

from lab.client import DecisionsClient, DecisionsError, choice_probs

OK = {
    "id": "gen-dec-1",
    "model": "typesafe/jev-1.14",
    "provider": "TypeSafe",
    "answers": {"winner": {"type": "choice", "choice": "A", "probabilities": {"A": 0.7, "B": 0.3}}},
    "usage": {"input_tokens": 900, "output_tokens": 0, "cost": 0.0000378},
}


def make(handler):
    return DecisionsClient("test-key", transport=httpx.MockTransport(handler), backoff_s=0)


def test_sends_model_state_questions_and_auth():
    seen = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen["auth"] = request.headers["Authorization"]
        seen["body"] = json.loads(request.content)
        return httpx.Response(200, json=OK)

    resp = make(handler).decide("typesafe/jev-1.14", {"x": 1}, {"q": {"type": "noul"}})
    assert resp["answers"]["winner"]["probabilities"]["A"] == 0.7
    assert seen["auth"] == "Bearer test-key"
    assert seen["body"] == {
        "model": "typesafe/jev-1.14",
        "state": {"x": 1},
        "questions": {"q": {"type": "noul"}},
    }


def test_retries_rate_limits_then_succeeds():
    calls = []

    def handler(request):
        calls.append(1)
        if len(calls) < 3:
            return httpx.Response(429, json={"error": {"code": 429, "message": "slow down"}})
        return httpx.Response(200, json=OK)

    make(handler).decide("m", {}, {})
    assert len(calls) == 3


def test_bad_request_raises_without_retry():
    calls = []

    def handler(request):
        calls.append(1)
        return httpx.Response(400, json={"error": {"code": 400, "message": "bad question"}})

    with pytest.raises(DecisionsError, match="bad question"):
        make(handler).decide("m", {}, {})
    assert len(calls) == 1


def test_choice_probs_normalises_and_handles_refusal():
    assert choice_probs({"type": "refusal"}, ["A", "B"]) is None
    assert choice_probs(None, ["A", "B"]) is None
    probs = choice_probs({"type": "choice", "probabilities": {"A": 2, "B": 2}}, ["A", "B"])
    assert probs == {"A": 0.5, "B": 0.5}
    hard = choice_probs({"type": "choice", "choice": "B"}, ["A", "B"])
    assert hard == {"A": 0.0, "B": 1.0}
