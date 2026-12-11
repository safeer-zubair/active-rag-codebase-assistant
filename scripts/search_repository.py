from pathlib import Path

from src.embeddings import EmbeddingModel
from src.vector_store import (
    create_vector_store,
    search_collection,
    COLLECTION_NAME,
)


def main():
    project_root = Path(__file__).resolve().parents[1]

    # 1. Load embedding model
    print("Loading embedding model...")

    embedding_model = EmbeddingModel()

    # 2. Connect to ChromaDB
    database_path = project_root / "data" / "chroma_db"

    collection = create_vector_store(
        persist_directory=database_path,
        collection_name=COLLECTION_NAME,
    )

    print(f"Indexed chunks: {collection.count()}")

    if collection.count() == 0:
        print("The vector database is empty. Index the repository first.")
        return

    # 3. Interactive search loop
    while True:
        query = input(
            "\nAsk a question about the repository (or type 'exit'): "
        ).strip()

        if query.lower() == "exit":
            print("Exiting semantic search.")
            break

        if not query:
            print("Please enter a valid question.")
            continue

        # 4. Generate query embedding
        query_embedding = embedding_model.encode(
            [query],
            batch_size=1,
        )[0]

        # 5. Retrieve relevant chunks
        results = search_collection(
            collection=collection,
            query_embedding=query_embedding,
            top_k=10,
        )

        retrieved_ids = results["ids"][0]

        if not retrieved_ids:
            print("No results found.")
            continue

        # 6. Display retrieved evidence
        print("\nSEMANTIC SEARCH RESULTS")
        print("=" * 60)

        for index, chunk_id in enumerate(retrieved_ids):
            metadata = results["metadatas"][0][index]
            document = results["documents"][0][index]
            distance = results["distances"][0][index]

            similarity = 1 - distance

            symbol = (
                metadata.get("qualified_name")
                or metadata.get("symbol_name")
                or metadata.get("section_title")
                or metadata.get("chunk_type")
                or "N/A"
            )

            print("\n" + "=" * 60)
            print(f"Result: {index + 1}")
            print(f"Chunk ID: {chunk_id}")
            print(f"Similarity: {similarity:.4f}")
            print(f"File: {metadata.get('file_path', 'N/A')}")
            print(f"Type: {metadata.get('file_type', 'N/A')}")
            print(f"Chunk type: {metadata.get('chunk_type', 'N/A')}")
            print(f"Symbol / Section: {symbol}")

            print(
                f"Lines: {metadata.get('start_line', '?')}-"
                f"{metadata.get('end_line', '?')}"
            )

            print(f"Strategy: {metadata.get('chunk_strategy', 'N/A')}")

            print("\nRetrieved content:")
            print(document[:1000])

        print("\nSearch completed.")


if __name__ == "__main__":
    main()