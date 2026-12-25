import sys
from pathlib import Path

import pytest

sys.path.append(str(Path(__file__).resolve().parent.parent / "web"))

import progress_tap
import results
from src.llm_client import GeminiError


@pytest.fixture
def waits(monkeypatch):
    waits = []
    monkeypatch.setattr(progress_tap.time, "sleep", waits.append)
    return waits


def fails_then_answers(times, error):
    left = [error] * times

    def call():
        if left:
            raise left.pop()
        return "answer"

    return progress_tap.keep_trying(call)


def test_503_is_retried_until_it_works(waits):
    assert fails_then_answers(50, GeminiError("busy", 503))() == "answer"
    assert waits[:6] == [2, 4, 8, 16, 30, 30]
    assert len(waits) == 50


def test_no_reply_is_retried(waits):
    error = GeminiError("Gemini request failed")
    error.__cause__ = TimeoutError()
    assert fails_then_answers(3, error)() == "answer"


@pytest.mark.parametrize("error", [
    GeminiError("quota", 429),
    GeminiError("API key not valid", 400),
    GeminiError("GEMINI_API_KEY is not set."),
])
def test_other_errors_are_shown_at_once(waits, error):
    with pytest.raises(GeminiError):
        fails_then_answers(1, error)()
    assert waits == []


def test_429_names_the_gemini_limit():
    explained = results.explain_error(GeminiError("quota", 429))
    assert explained["title"] == "The Gemini limit has been reached"
