
import pytest

from src.llm_evaluator import validate_assessment, evaluate_evidence


def make_assessment(
    is_sufficient,
    relevance,
    missing_information,
    refined_query,
):
    required_aspects = [
        "Identify redirect targets",
        "Construct the next request",
        "Maintain redirect history",
    ]

    if is_sufficient:
        covered_aspects = required_aspects.copy()
        missing_aspects = []
    else:
        covered_aspects = required_aspects[:-1]
        missing_aspects = [required_aspects[-1]]

    return {
        "is_sufficient": is_sufficient,
        "relevance": relevance,
        "reason": "Test assessment.",
        "required_aspects": required_aspects,
        "covered_aspects": covered_aspects,
        "missing_aspects": missing_aspects,
        "missing_information": missing_information,
        "refined_query": refined_query,
    }


def test_assessment_rejects_aspect_not_in_required_aspects():
    assessment = make_assessment(
        True,
        "relevant",
        [],
        "",
    )

    assessment["covered_aspects"].append("Unknown aspect")

    with pytest.raises(ValueError):
        validate_assessment(assessment)


def test_assessment_rejects_unclassified_required_aspect():
    assessment = make_assessment(
        True,
        "relevant",
        [],
        "",
    )

    assessment["covered_aspects"].pop()

    with pytest.raises(ValueError):
        validate_assessment(assessment)


def test_assessment_rejects_aspect_marked_both_covered_and_missing():
    assessment = make_assessment(
        False,
        "relevant",
        ["Maintain redirect history"],
        "Find redirect history implementation.",
    )

    assessment["missing_aspects"].append(
        assessment["covered_aspects"][0]
    )

    with pytest.raises(ValueError):
        validate_assessment(assessment)