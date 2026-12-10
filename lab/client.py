from __future__ import annotations

import time
from typing import Any

import httpx

from lab import config

RETRY_STATUSES = {429, 500, 502, 503, 524, 529}


class DecisionsError(RuntimeError):
    def __init__(self, status: int, message: str) -> None:
        super().__init__(f"HTTP {status}: {message}")
        self.status = status


class DecisionsClient:
    """Thin client for OpenRouter's POST /api/alpha/decisions."""

    def __init__(
        self,
        api_key: str,
        *,
        url: str = config.OPENROUTER_URL,
        transport: httpx.BaseTransport | None = None,
        max_retries: int = 5,
        backoff_s: float = 2.0,
    ) -> None:
        self._url = url
        self._max_retries = max_retries
        self._backoff_s = backoff_s
        self._http = httpx.Client(
            transport=transport,
            timeout=httpx.Timeout(60.0),
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json",
                "X-Title": "fight-decisions-lab",
            },
        )

    def decide(self, model: str, state: Any, questions: dict[str, dict]) -> dict:
        body = {"model": model, "state": state, "questions": questions}
        for attempt in range(self._max_retries + 1):
            resp = self._http.post(self._url, json=body)
            if resp.status_code == 200:
                return resp.json()
            try:
                message = resp.json().get("error", {}).get("message", resp.text)
            except ValueError:
                message = resp.text
            if resp.status_code not in RETRY_STATUSES or attempt == self._max_retries:
                raise DecisionsError(resp.status_code, message)
            time.sleep(self._backoff_s * 2**attempt)
        raise AssertionError("unreachable")

    def close(self) -> None:
        self._http.close()


def choice_probs(answer: dict | None, options: list[str]) -> dict[str, float] | None:
    """Probabilities for a choice answer, or None if it was refused or malformed."""
    if not answer or answer.get("type") != "choice":
        return None
    probs = answer.get("probabilities")
    if not probs:
        pick = answer.get("choice")
        if pick not in options:
            return None
        return {o: float(o == pick) for o in options}
    total = sum(float(probs.get(o, 0.0)) for o in options)
    if total <= 0:
        return None
    return {o: float(probs.get(o, 0.0)) / total for o in options}
