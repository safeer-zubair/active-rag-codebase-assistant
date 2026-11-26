from src.active import (
    active_retrieve,
    DEFAULT_TOP_K,
    DEFAULT_MAX_RETRIES,
)

from src.generate import generate_grounded_answer


def ask_question(
    query: str,
    resources: dict,
    top_k: int = DEFAULT_TOP_K,
    max_retries: int = DEFAULT_MAX_RETRIES,
) -> dict:
    """
    Run the complete Active RAG pipeline for a developer question.

    1. Retrieve relevant source-code evidence.
    2. Assess evidence sufficiency.
    3. Generate an answer if evidence is sufficient.
    4. Return the result with retrieval diagnostics.
    """

    if not query or not query.strip():
        raise ValueError("Question cannot be empty.")

    # Phase 1: Active retrieval
    retrieval_result = active_retrieve(
        original_query=query,
        resources=resources,
        top_k=top_k,
        max_retries=max_retries,
    )

    # Phase 2: Check evidence sufficiency
    if not retrieval_result["is_sufficient"]:
        return {
            "status": "insufficient_evidence",
            "question": query,
            "answer": None,
            "citations": {},
            "retrieval": retrieval_result,
        }

    # Phase 3: Generate a grounded answer
    answer_result = generate_grounded_answer(
        original_query=query,
        evidence=retrieval_result["answer_evidence"],
        assessment=retrieval_result["final_assessment"],
    )

    # Phase 4: Return the complete result
    return {
        "status": "success",
        "question": query,
        "answer": answer_result["answer"],
        "citations": answer_result["citations"],
        "citation_count": answer_result["citation_count"],
        "retrieval": retrieval_result,
    }