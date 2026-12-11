
import pytest

from src.llm_evaluator import validate_assessment, evaluate_evidence


def make_assessment(
    is_sufficient,
    relevance,
    missing_information,
    refined_query,
):
    return {
        "is_sufficient": is_sufficient,
        "relevance": relevance,
        "reason": "Test assessment.",
        "missing_information": missing_information,
        "refined_query": refined_query,
    }


def test_relevant_and_sufficient_assessment():
    assessment = make_assessment(
        True,
        "relevant",
        [],
        "",
    )

    assert validate_assessment(assessment) == assessment


def test_relevant_but_insufficient_assessment():
    assessment = make_assessment(
        False,
        "relevant",
        ["Redirect limit handling"],
        "Find redirect limit handling in the session implementation.",
    )

    assert validate_assessment(assessment) == assessment


def test_partially_relevant_and_insufficient_assessment():
    assessment = make_assessment(
        False,
        "partially_relevant",
        ["Request reconstruction"],
        "Find how redirect requests are reconstructed.",
    )

    assert validate_assessment(assessment) == assessment


def test_irrelevant_and_insufficient_assessment():
    assessment = make_assessment(
        False,
        "irrelevant",
        ["Relevant redirect implementation"],
        "Find the HTTP redirect implementation.",
    )

    assert validate_assessment(assessment) == assessment


def test_sufficient_but_partially_relevant_is_invalid():
    assessment = make_assessment(
        True,
        "partially_relevant",
        [],
        "",
    )

    with pytest.raises(ValueError):
        validate_assessment(assessment)


def test_insufficient_without_missing_information_is_invalid():
    assessment = make_assessment(
        False,
        "relevant",
        [],
        "Find more information.",
    )

    with pytest.raises(ValueError):
        validate_assessment(assessment)


def test_insufficient_without_refined_query_is_invalid():
    assessment = make_assessment(
        False,
        "relevant",
        ["Redirect limit handling"],
        "",
    )

    with pytest.raises(ValueError):
        validate_assessment(assessment)


def test_empty_evidence_returns_insufficient_assessment(monkeypatch):
    def unexpected_llm_call(**kwargs):
        raise AssertionError("LLM should not be called for empty evidence.")

    monkeypatch.setattr(
        "src.llm_evaluator.generate_structured_response",
        unexpected_llm_call,
    )

    result = evaluate_evidence({
        "original_query": "How are redirects handled?",
        "evidence": [],
    })

    assert result["is_sufficient"] is False
    assert result["relevance"] == "irrelevant"
    assert result["missing_information"]
    assert result["refined_query"] == "How are redirects handled?"
