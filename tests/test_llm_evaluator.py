import pytest

from src.llm_evaluator import validate_assessment



def make_assessment(is_sufficient=True):

    required_aspects = [
        {
            "id": "R1",
            "aspect": "Identify redirect targets",
            "description": "Identify redirect responses and extract their targets.",
        },
        {
            "id": "R2",
            "aspect": "Construct the next request",
            "description": "Explain how the next request is constructed.",
        },
        {
            "id": "R3",
            "aspect": "Maintain redirect history",
            "description": "Explain how redirect history is maintained.",
        },
    ]

    aspect_assessments = [
        {
            "aspect_id": "R1",
            "aspect": "Identify redirect targets",
            "coverage": "covered",
            "supporting_evidence_ranks": [1],
            "explanation": "The evidence identifies redirect responses.",
        },
        {
            "aspect_id": "R2",
            "aspect": "Construct the next request",
            "coverage": "covered",
            "supporting_evidence_ranks": [2],
            "explanation": "The evidence explains next request construction.",
        },
        {
            "aspect_id": "R3",
            "aspect": "Maintain redirect history",
            "coverage": "covered" if is_sufficient else "missing",
            "supporting_evidence_ranks": [3] if is_sufficient else [],
            "explanation": (
                "The evidence explains redirect history."
                if is_sufficient
                else "The evidence does not explain final history assembly."
            ),
        },
    ]

    return {
        "is_sufficient": is_sufficient,
        "relevance": "relevant",
        "reason": "Test assessment.",
        "required_aspects": required_aspects,
        "aspect_assessments": aspect_assessments,
        "missing_information": (
            []
            if is_sufficient
            else ["Final redirect history assembly."]
        ),
        "refined_query": (
            ""
            if is_sufficient
            else "How does Session.send assemble final redirect history?"
        ),
    }


def test_valid_sufficient_assessment():
    assessment = make_assessment(True)

    assert validate_assessment(assessment) == assessment


def test_valid_insufficient_assessment():
    assessment = make_assessment(False)

    assert validate_assessment(assessment) == assessment


def test_rejects_aspect_not_in_required_aspects():
    assessment = make_assessment()

    assessment["aspect_assessments"][0]["aspect"] = "Unknown aspect"

    with pytest.raises(ValueError):
        validate_assessment(assessment)


def test_rejects_unassessed_required_aspect():
    assessment = make_assessment()

    assessment["aspect_assessments"].pop()

    with pytest.raises(ValueError):
        validate_assessment(assessment)


def test_rejects_duplicate_aspect_assessments():
    assessment = make_assessment()

    assessment["aspect_assessments"][1]["aspect"] = (
        assessment["aspect_assessments"][0]["aspect"]
    )

    with pytest.raises(ValueError):
        validate_assessment(assessment)


def test_rejects_invalid_coverage_value():
    assessment = make_assessment()

    assessment["aspect_assessments"][0]["coverage"] = "almost_covered"

    with pytest.raises(ValueError):
        validate_assessment(assessment)


def test_rejects_sufficient_assessment_with_partial_coverage():
    assessment = make_assessment()

    assessment["aspect_assessments"][0]["coverage"] = "partially_covered"

    with pytest.raises(ValueError):
        validate_assessment(assessment)


def test_rejects_covered_aspect_without_evidence():
    assessment = make_assessment()

    assessment["aspect_assessments"][0][
        "supporting_evidence_ranks"
    ] = []

    with pytest.raises(ValueError):
        validate_assessment(assessment)


def test_rejects_missing_aspect_with_evidence():
    assessment = make_assessment(False)

    assessment["aspect_assessments"][2][
        "supporting_evidence_ranks"
    ] = [3]

    with pytest.raises(ValueError):
        validate_assessment(assessment)


def test_rejects_nonexistent_evidence_rank():
    assessment = make_assessment()

    with pytest.raises(ValueError):
        validate_assessment(
            assessment,
            valid_evidence_ranks={1, 2},
        )


def test_rejects_duplicate_evidence_ranks():
    assessment = make_assessment()

    assessment["aspect_assessments"][0][
        "supporting_evidence_ranks"
    ] = [1, 1]

    with pytest.raises(ValueError):
        validate_assessment(assessment)


def test_rejects_insufficient_assessment_without_refined_query():
    assessment = make_assessment(False)
    assessment["refined_query"] = ""

    with pytest.raises(ValueError):
        validate_assessment(assessment)


from src.llm_evaluator import validate_assessment, evaluate_evidence


def test_empty_evidence_returns_insufficient_assessment():
    result = evaluate_evidence({
        "original_query": "How does redirect handling work?",
        "evidence": [],
    })

    assert result["is_sufficient"] is False
    assert result["relevance"] == "irrelevant"
    assert result["aspect_assessments"][0]["coverage"] == "missing"
    assert result["aspect_assessments"][0]["supporting_evidence_ranks"] == []

import pytest

from unittest.mock import patch

from src.llm_evaluator import extract_required_aspects


def test_extract_required_aspects_assigns_ids():

    mock_response = {
        "required_aspects": [
            {
                "aspect": "Redirect detection",
                "description": "Explain how redirect responses are identified."
            },
            {
                "aspect": "History maintenance",
                "description": "Explain how redirect history is maintained."
            }
        ]
    }

    with patch(
        "src.llm_evaluator.generate_structured_response",
        return_value=mock_response
    ):

        result = extract_required_aspects(
            "Explain how Requests handles redirects."
        )

    assert result == [
        {
            "id": "R1",
            "aspect": "Redirect detection",
            "description": "Explain how redirect responses are identified."
        },
        {
            "id": "R2",
            "aspect": "History maintenance",
            "description": "Explain how redirect history is maintained."
        }
    ]


def test_extract_required_aspects_rejects_empty_query():

    with pytest.raises(ValueError):
        extract_required_aspects("   ")


def test_extract_required_aspects_rejects_empty_result():

    with patch(
        "src.llm_evaluator.generate_structured_response",
        return_value={"required_aspects": []}
    ):

        with pytest.raises(ValueError):
            extract_required_aspects(
                "Explain how Requests handles redirects."
            )


def test_extract_required_aspects_rejects_duplicate_aspects():

    mock_response = {
        "required_aspects": [
            {
                "aspect": "Redirect detection",
                "description": "Identify redirect responses."
            },
            {
                "aspect": "Redirect detection",
                "description": "Explain redirect identification."
            }
        ]
    }

    with patch(
        "src.llm_evaluator.generate_structured_response",
        return_value=mock_response
    ):

        with pytest.raises(ValueError):
            extract_required_aspects(
                "Explain how Requests handles redirects."
            )