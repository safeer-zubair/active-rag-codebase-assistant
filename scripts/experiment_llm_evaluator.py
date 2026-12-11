from pathlib import Path
import json

from src.active import load_retrieval_resources, retrieve_hybrid
from src.retreival_quality import prepare_evidence
from src.llm_evaluator import evaluate_evidence


PROJECT_ROOT = Path(__file__).resolve().parents[1]


def run_experiment(
    name: str,
    original_question: str,
    retrieval_query: str,
    model,
    collection,
    bm25_index,
    top_k: int,
):
    print("\n" + "=" * 80)
    print(f"EXPERIMENT: {name}")
    print("=" * 80)

    # diagnostic code
    # print("\nDEBUG: Model object")
    # print("Type:", type(model))
    # print("Value:", repr(model))
    # print("Has encode:", hasattr(model, "encode"))

    retrieved_results = retrieve_hybrid(
        query=retrieval_query,
        model=model,
        collection=collection,
        bm25_index=bm25_index,
        top_k=top_k,
    )

    evidence_bundle = prepare_evidence(
        query=original_question,
        retrieved_results=retrieved_results,
    )

    print(f"\nOriginal question: {original_question}")
    print(f"Retrieval query:   {retrieval_query}")
    print(f"Evidence count:    {len(evidence_bundle['evidence'])}")

    for item in evidence_bundle["evidence"]:
        print(
            f"\n[{item['rank']}] {item['symbol']} "
            f"({item['file_path']}:{item['start_line']}-"
            f"{item['end_line']})"
        )
        print(item["code"][:700])

    assessment = evaluate_evidence(evidence_bundle)
    # diagnostic code
    # import json

    # from src.llm_client import generate_structured_response
    # from src.llm_evaluator import ASSESSMENT_SCHEMA
    # from src.llm_evaluator import SYSTEM_PROMPT, ASSESSMENT_SCHEMA

    # assessment = generate_structured_response(
    #     system_prompt=SYSTEM_PROMPT,
    #     user_prompt=json.dumps(evidence_bundle, indent=2),
    #     schema=ASSESSMENT_SCHEMA,
    # )

    print("\nAssessment:")
    print(json.dumps(assessment, indent=2))

    print("\nLLM ASSESSMENT")
    print(json.dumps(assessment, indent=2))


def main():
    print("Loading retrieval resources...")

    resources = load_retrieval_resources(PROJECT_ROOT)

    # print("\nDEBUG: Resource keys:", resources.keys())

    model = resources["model"]
    collection = resources["collection"]
    bm25_index = resources["bm25_index"]

    # print("\nDEBUG: Extracted model type:", type(model))
    # print("DEBUG: Extracted model:", repr(model))

    # Experiment 1: Broad set of potentially relevant evidence.
    run_experiment(
        name="SUFFICIENT EVIDENCE CANDIDATE",
        original_question="How are HTTP redirects handled?",
        retrieval_query="How are HTTP redirects handled?",
        model=model,
        collection=collection,
        bm25_index=bm25_index,
        top_k=10,
    )

    # Experiment 2: Only the highest-ranked result.
    run_experiment(
        name="INCOMPLETE EVIDENCE CANDIDATE",
        original_question="How are HTTP redirects handled?",
        retrieval_query="How are HTTP redirects handled?",
        model=model,
        collection=collection,
        bm25_index=bm25_index,
        top_k=1,
    )

    # Experiment 3: Evidence retrieved for a different subject.
    run_experiment(
        name="IRRELEVANT EVIDENCE CANDIDATE",
        original_question="How are HTTP redirects handled?",
        retrieval_query="How is HTTP authentication implemented?",
        model=model,
        collection=collection,
        bm25_index=bm25_index,
        top_k=5,
    )


if __name__ == "__main__":
    main()