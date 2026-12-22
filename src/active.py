print("ACTIVE MODULE LOADED FROM:", __file__, flush=True)

from pathlib import Path

from sentence_transformers import SentenceTransformer

from src.dependency_check import register_known_symbols

from src.hybrid_retreival import(
    build_bm25_index,
    reciprocal_rank_fusion,
    search_bm25,
    search_exact_symbol,
)

from src.retreival_quality import(
    prepare_evidence,
    assess_evidence,
)

from src.llm_evaluator import evaluate_evidence
from src.vector_store import create_vector_store, search_collection

from src.llm_evaluator import (
    extract_required_aspects,
    evaluate_evidence,
)

MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"

DEFAULT_TOP_K = 10
DEFAULT_MAX_RETRIES = 2

def load_retrieval_resources(project_root: Path):
    """
    This loads the embedding model, ChromaDB collection and the
    in memory BM25 index.

    This loads once when the application is loaded.
    """

    model = SentenceTransformer(MODEL_NAME)

    database_path = project_root / "data" / "chroma_db"

    collection = create_vector_store(database_path)

    if collection.count() == 0:
        raise ValueError(
            "The vector databse is empty, index a repository before asking a question."
        )

    bm25_index = build_bm25_index(collection)

    register_known_symbols(bm25_index["metadatas"])

    return{
        "model": model,
        "collection": collection,
        "bm25_index": bm25_index,
    }

# Diagnostic function
def print_ranking(title, results):
    print(f"\n===== {title} =====")

    if not results:
        print("No results found.")
        return

    for rank, item in enumerate(results, start=1):
        metadata = item["metadata"]

        print(
            f"Rank: {rank} | "
            f"File: {metadata.get('file_path')} | "
            f"Symbol: {metadata.get('symbol_name')} | "
            f"Type: {metadata.get('chunk_type')} | "
            f"Score: {item.get('rrf_score', item.get('score', item.get('vector_similarity')))}"
        )

def retrieve_hybrid(
    query: str,
    model,
    collection,
    bm25_index: dict,
    top_k: int = DEFAULT_TOP_K,
) -> list[dict]:
    """
    Retrieve code using vector search, BM25 and
    exact-symbol matching, then combine the rankings
    """

    print(">>> ENTERED retrieve_hybrid()", flush=True)
    # Diagnostic code
    # print("\nDEBUG: Inside retrieve_hybrid")
    # print("Model type:", type(model))
    # print("Model value:", repr(model))

    if not query.strip():
        raise ValueError("The search query cannot be empty.")

    if top_k <= 0:
        raise ValueError("top_k must be greater than zero.")

    # 1. Convert the query into an embedding
    query_embedding = model.encode(
        [query],
        convert_to_numpy=True,
        normalize_embeddings=True,
    )

    # 2. Perform vector search
    vector_response = search_collection(
        collection=collection,
        query_embedding=query_embedding,
        top_k=top_k,
    )

    # 3. Convert ChromaDB's nested response into
    # the flat result format expected by RRF
    vector_results = []

    for i, chunk_id in enumerate(vector_response["ids"][0]):
        distance = vector_response["distances"][0][i]

        vector_results.append({
            "chunk_id": chunk_id,
            "document": vector_response["documents"][0][i],
            "metadata": vector_response["metadatas"][0][i],
            "vector_similarity": 1 - distance,
        })

    # 4. Perform keyword retrieval
    bm25_results = search_bm25(
        index=bm25_index,
        query=query,
        top_k=top_k,
    )

    # 5. Find exact qualified identifiers
    exact_results = search_exact_symbol(bm25_index, query, top_k)

    # Diagnostic code
    from collections import Counter

    def inspect_duplicates(name, results):
        chunk_ids = [item["chunk_id"] for item in results]
        counts = Counter(chunk_ids)

        duplicates = {
            chunk_id: count
            for chunk_id, count in counts.items()
            if count > 1
        }

        print(f"\n{name}")
        print("Total results:", len(chunk_ids))
        print("Unique chunks:", len(set(chunk_ids)))
        print("Duplicates:", duplicates)


    inspect_duplicates("VECTOR", vector_results)
    inspect_duplicates("BM25", bm25_results)

    # Diagnostic code
    for result in vector_results:
        if result["metadata"].get("symbol_name") == "send":
            print("VECTOR SEND:", result["chunk_id"])

    for result in bm25_results:
        if result["metadata"].get("symbol_name") == "send":
            print("BM25 SEND:", result["chunk_id"])

    # 6. Combine all three rankings
    fused_results = reciprocal_rank_fusion(
        vector_results=vector_results,
        bm25_results=bm25_results,
        exact_results=exact_results,
        vector_weight=1.0,
        bm25_weight=1.0,
        exact_weight=3.0,
    )
    
    # TEMPORARY RETRIEVAL DIAGNOSTICS
    print("\n" + "=" * 60)
    print("SEARCH QUERY:", query)
    print("=" * 60)

    print_ranking("VECTOR RESULTS", vector_results)
    print_ranking("BM25 RESULTS", bm25_results)
    print_ranking("EXACT SYMBOL RESULTS", exact_results)
    print_ranking("FUSED RESULTS", fused_results)

    return fused_results[:top_k]



def active_retrieve(
    original_query: str,
    resources: dict,
    top_k: int = DEFAULT_TOP_K,
    max_retries: int = DEFAULT_MAX_RETRIES,
) -> dict:
    """
    Run the active retrieval loop.

    Requirements are extracted once from the original question
    and remain fixed throughout all retrieval attempts.

    The system retrieves evidence, evaluates it against the
    fixed requirements, refines the query when necessary,
    and retries.

    max_retries is limited to two, meaning at most
    three total retrieval attempts.
    """

    if not original_query.strip():
        raise ValueError("The original question cannot be empty.")

    if not 0 <= max_retries <= DEFAULT_MAX_RETRIES:
        raise ValueError("max_retries must be between 0 and 2.")

    model = resources["model"]
    collection = resources["collection"]
    bm25_index = resources["bm25_index"]

    # --------------------------------------------------
    # A. Extract requirements ONCE from the original query
    # --------------------------------------------------

    required_aspects = extract_required_aspects(original_query)

    print("\n" + "=" * 60)
    print("FIXED REQUIREMENTS")
    print("=" * 60)

    for aspect in required_aspects:
        print(
            f"{aspect['id']} | "
            f"{aspect['aspect']} | "
            f"{aspect['description']}"
        )

    # --------------------------------------------------
    # B. Initialize retrieval state
    # --------------------------------------------------

    current_query = original_query
    seen_queries = {original_query.strip().lower()}

    collected_evidence = {}
    retrieval_attempts = []

    final_assessment = None
    is_sufficient = False

    # --------------------------------------------------
    # C. Active retrieval loop
    # --------------------------------------------------

    for attempt_number in range(1, max_retries + 2):

        print("\n" + "=" * 60)
        print(f"RETRIEVAL ATTEMPT: {attempt_number}")
        print("SEARCH QUERY:", current_query)
        print("=" * 60)

        # 1. Retrieve using the current search query
        retrieved_results = retrieve_hybrid(
            query=current_query,
            model=model,
            collection=collection,
            bm25_index=bm25_index,
            top_k=top_k,
        )

        # 2. Preserve new evidence without duplicates
        for result in retrieved_results:
            chunk_id = result["chunk_id"]

            if chunk_id not in collected_evidence:
                collected_evidence[chunk_id] = result

        combined_results = list(collected_evidence.values())

        # 3. Prepare accumulated evidence against
        #    the developer's ORIGINAL question
        evidence_bundle = prepare_evidence(
            query=original_query,
            retrieved_results=combined_results,
        )

        # 4. Calculate deterministic retrieval diagnostics
        deterministic_assessment = assess_evidence(
            evidence_bundle
        )

        # 5. Evaluate evidence against the SAME fixed requirements
        final_assessment = evaluate_evidence(
            evidence_bundle,
            required_aspects=required_aspects,
        )

        # 6. Record this attempt
        retrieval_attempts.append({
            "attempt": attempt_number,
            "search_query": current_query,
            "retrieved_count": len(retrieved_results),
            "total_unique_evidence": len(combined_results),
            "deterministic_assessment": deterministic_assessment,
            "llm_assessment": final_assessment,
        })

        # 7. Stop if sufficient evidence has been found
        if final_assessment["is_sufficient"]:
            is_sufficient = True
            break

        # 8. Stop if all allowed attempts have been used
        if attempt_number == max_retries + 1:
            break

        # 9. Refine the search query
        refined_query = final_assessment["refined_query"].strip()
        normalized_query = refined_query.lower()

        # Prevent repeated queries
        if normalized_query in seen_queries:
            print("Repeated query detected. Stopping retrieval.")
            break

        seen_queries.add(normalized_query)
        current_query = refined_query

    # --------------------------------------------------
    # D. Return final retrieval results
    # --------------------------------------------------

    return {
        "original_query": original_query,
        "required_aspects": required_aspects,
        "answer_evidence": list(collected_evidence.values()),
        "final_assessment": final_assessment,
        "retrieval_attempts": retrieval_attempts,
        "total_attempts": len(retrieval_attempts),
        "is_sufficient": is_sufficient,
    }