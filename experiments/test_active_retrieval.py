from pathlib import Path

from src.active import load_retrieval_resources, active_retrieve

# Project root
PROJECT_ROOT = Path(__file__).resolve().parents[1]

# Load the indexed repository and retrieval resources
resources = load_retrieval_resources(PROJECT_ROOT)

# Test query
query = (
    "Explain the complete redirect handling process in Requests, "
    "including how redirect responses are processed, how the next "
    "request is constructed, and how redirect history is maintained."
)

# Run active retrieval
result = active_retrieve(
    query,
    resources,
    top_k=3,
    max_retries=2,
)

print("\nRESULT TYPE:", type(result))
print("RESULT LENGTH:", len(result))

for index, item in enumerate(result):
    print(f"\nITEM {index}:")
    print("TYPE:", type(item))
    print(item)

print("\n===== RETRIEVAL DIAGNOSTICS =====")

for attempt in result["retrieval_attempts"]:
    print(f"\nAttempt: {attempt['attempt']}")
    print(f"Query: {attempt['search_query']}")

    print("Assessment:")
    print(attempt["llm_assessment"])


print("\n===== FINAL RETRIEVED EVIDENCE =====")

for evidence in result["answer_evidence"]:
    metadata = evidence["metadata"]

    print("\nFile:", metadata["file_path"])
    print("Chunk ID:", evidence["chunk_id"])
    print("Lines:", metadata["start_line"], "-", metadata["end_line"])
    print("RRF Score:", evidence["rrf_score"])

    print("Evidence:")
    print(evidence["document"])

    print("-" * 80)


# Display results
print("\nFinal assessment:")
print(result["final_assessment"])

print("\nRetrieval attempts:")
for attempt in result["retrieval_attempts"]:
    print(attempt)
