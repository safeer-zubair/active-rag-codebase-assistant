
import pytest

from src.evaluation import (
    recall_at_k,
    reciprocal_rank,
    rank_at_one,
    evaluate_query,
    aggregate_metrics,
)


def test_recall_at_k():
    retrieved = ["A", "B", "C", "D"]
    relevant = ["B", "D"]

    assert recall_at_k(retrieved, relevant, 3) == 0.5
    assert recall_at_k(retrieved, relevant, 5) == 1.0


def test_reciprocal_rank():
    retrieved = ["A", "B", "C"]
    relevant = ["B"]

    assert reciprocal_rank(retrieved, relevant) == 0.5


def test_reciprocal_rank_no_relevant_result():
    retrieved = ["A", "B", "C"]
    relevant = ["D"]

    assert reciprocal_rank(retrieved, relevant) == 0.0


def test_rank_at_one():
    assert rank_at_one(["A", "B"], ["A"]) == 1.0
    assert rank_at_one(["A", "B"], ["B"]) == 0.0


def test_evaluate_query():
    retrieved = ["A", "B", "C", "D"]
    relevant = ["B", "D"]

    result = evaluate_query(retrieved, relevant)

    assert result["recall@3"] == 0.5
    assert result["recall@5"] == 1.0
    assert result["mrr"] == 0.5
    assert result["rank@1"] == 0.0
    assert result["first_relevant_rank"] == 2


def test_invalid_k():
    with pytest.raises(ValueError):
        recall_at_k(["A"], ["A"], 0)


def test_empty_relevant_symbols():
    with pytest.raises(ValueError):
        reciprocal_rank(["A"], [])


def test_aggregate_metrics():
    results = [
        {
            "recall@3": 1.0,
            "recall@5": 1.0,
            "mrr": 1.0,
            "rank@1": 1.0,
        },
        {
            "recall@3": 0.0,
            "recall@5": 1.0,
            "mrr": 0.5,
            "rank@1": 0.0,
        },
    ]

    summary = aggregate_metrics(results)

    assert summary["recall@3"] == 0.5
    assert summary["recall@5"] == 1.0
    assert summary["mrr"] == 0.75
    assert summary["rank@1"] == 0.5
