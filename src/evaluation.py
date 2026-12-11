"""
Evaluation module for the retrieved results.
Used metrics: Recall@3, Recall@5, Mean Reciprocal Rank (MRR), Rank@1, latency and First Relevant Rank.
"""

def _validate_relevant_symbols(relevant_symbols: list[str]) -> set[str]:
    relevant = set(relevant_symbols)

    if not relevant:
        raise ValueError("relevant_symbols cannot be empty.")

    return relevant


def recall_at_k(
    retrieved_symbols: list[str],
    relevant_symbols: list[str],
    k: int,
) -> float:
    if k <= 0:
        raise ValueError("k must be greater than 0.")

    relevant = _validate_relevant_symbols(relevant_symbols)
    retrieved_top_k = set(retrieved_symbols[:k])

    return len(retrieved_top_k & relevant) / len(relevant)


def reciprocal_rank(
    retrieved_symbols: list[str],
    relevant_symbols: list[str],
) -> float:
    relevant = _validate_relevant_symbols(relevant_symbols)

    for rank, symbol in enumerate(retrieved_symbols, start=1):
        if symbol in relevant:
            return 1.0 / rank

    return 0.0


def rank_at_one(
    retrieved_symbols: list[str],
    relevant_symbols: list[str],
) -> float:
    relevant = _validate_relevant_symbols(relevant_symbols)

    if not retrieved_symbols:
        return 0.0

    return float(retrieved_symbols[0] in relevant)


def evaluate_query(
    retrieved_symbols: list[str],
    relevant_symbols: list[str],
) -> dict:
    relevant = _validate_relevant_symbols(relevant_symbols)

    first_relevant_rank = next(
        (
            rank
            for rank, symbol in enumerate(retrieved_symbols, start=1)
            if symbol in relevant
        ),
        None,
    )

    return {
        "recall@3": recall_at_k(retrieved_symbols, list(relevant), 3),
        "recall@5": recall_at_k(retrieved_symbols, list(relevant), 5),
        "mrr": reciprocal_rank(retrieved_symbols, list(relevant)),
        "rank@1": rank_at_one(retrieved_symbols, list(relevant)),
        "first_relevant_rank": first_relevant_rank,
    }


def aggregate_metrics(query_results: list[dict]) -> dict:
    if not query_results:
        raise ValueError("query_results cannot be empty.")

    number_of_queries = len(query_results)

    metric_names = ["recall@3", "recall@5", "mrr", "rank@1"]

    return {
        metric: sum(
            result[metric] for result in query_results
        ) / number_of_queries
        for metric in metric_names
    }


def aggregate_category_metrics(
    detailed_results: list[dict],
) -> list[dict]:
    grouped_results = {}

    for result in detailed_results:
        key = (result["category"], result["method"])
        grouped_results.setdefault(key, []).append(result)

    summaries = []

    for (category, method), results in grouped_results.items():
        summaries.append({
            "category": category,
            "method": method,
            "question_count": len(results),
            **aggregate_metrics(results),
        })

    return summaries

def find_gold_ranks(results, relevant_symbols):
    ranks = {}

    for gold_symbol in relevant_symbols:
        rank = None

        for index, result in enumerate(results, start=1):
            metadata = result["metadata"]

            canonical_id = (
                f"{metadata.get('file_path')}::"
                f"{metadata.get('qualified_name') or metadata.get('symbol_name')}"
            )

            if canonical_id == gold_symbol:
                rank = index
                break

        ranks[gold_symbol] = rank

    return ranks