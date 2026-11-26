from pathlib import Path

from src.active import load_retrieval_resources
from src.pipeline import ask_question


def main():
    project_root = Path(__file__).resolve().parents[1]

    print("Loading retrieval resources...")
    resources = load_retrieval_resources(project_root)

    query = "Where are HTTP redirects handled in the Requests library?"

    print("\nRunning complete Active RAG pipeline...")
    result = ask_question(
        query=query,
        resources=resources,
    )

    print("\n" + "=" * 65)
    print("PIPELINE RESULT")
    print("=" * 65)

    print(f"Status: {result['status']}")

    retrieval = result["retrieval"]

    print(f"Retrieval attempts: {retrieval['total_attempts']}")

    if result["status"] == "success":
        print("\nGENERATED ANSWER\n")
        print(result["answer"])

        print("\nCitations used:", result["citation_count"])

    else:
        print("\nINSUFFICIENT EVIDENCE")
        print(retrieval["final_assessment"]["reason"])

    print("\n" + "=" * 65)


if __name__ == "__main__":
    main()