from pathlib import Path

from src.ingest import load_repository_files
from src.repository_chunking import chunk_repository_files
from src.embeddings import EmbeddingModel
from src.vector_store import (
    COLLECTION_NAME,
    create_vector_store,
    prepare_chunk_document,
    add_chunks,
)


# Project paths
PROJECT_ROOT = Path(__file__).resolve().parents[1]

REPOSITORY_PATH = PROJECT_ROOT / "data" / "requests"
VECTOR_DB_PATH = PROJECT_ROOT / "data" / "chroma_db"

# Processing configuration
INDEX_BATCH_SIZE = 64
EMBEDDING_BATCH_SIZE = 32


def index_repository():
    print("=" * 60)
    print("ACTIVE RAG - REPOSITORY INDEXING")
    print("=" * 60)

    # 1. Load repository files
    print("\n[1/5] Loading repository files...")

    loaded_files = load_repository_files(REPOSITORY_PATH)

    if not loaded_files:
        raise ValueError("No supported repository files were found.")

    print(f"Loaded files: {len(loaded_files)}")

    # 2. Generate chunks
    print("\n[2/5] Chunking repository...")

    chunks = chunk_repository_files(loaded_files)

    if not chunks:
        raise ValueError("No chunks were generated.")

    print(f"Total chunks: {len(chunks)}")

    # 3. Initialize embedding model
    print("\n[3/5] Initializing embedding model...")

    embedding_model = EmbeddingModel()

    print(f"Model: {embedding_model.model_name}")
    print(f"Embedding dimension: {embedding_model.embedding_dimension}")

    # 4. Initialize vector store
    print("\n[4/5] Connecting to ChromaDB...")

    collection = create_vector_store(
        persist_directory=VECTOR_DB_PATH,
        collection_name=COLLECTION_NAME,
    )

    print(f"Collection: {COLLECTION_NAME}")

    # 5. Generate embeddings and store in batches
    print("\n[5/5] Generating embeddings and storing chunks...")

    total_chunks = len(chunks)

    for start in range(0, total_chunks, INDEX_BATCH_SIZE):
        batch_chunks = chunks[start:start + INDEX_BATCH_SIZE]

        # Prepare the exact text that will be embedded
        documents = [
            prepare_chunk_document(chunk)
            for chunk in batch_chunks
        ]

        # Generate embeddings
        embeddings = embedding_model.encode(
            documents,
            batch_size=EMBEDDING_BATCH_SIZE,
        )

        # Store chunks, embeddings and metadata
        add_chunks(
            collection=collection,
            chunks=batch_chunks,
            embeddings=embeddings,
        )

        processed = min(start + len(batch_chunks), total_chunks)

        print(
            f"Indexed {processed}/{total_chunks} chunks"
        )

    # Final verification
    print("\n" + "=" * 60)
    print("INDEXING COMPLETED")
    print("=" * 60)

    print(f"Expected chunks: {total_chunks}")
    print(f"Stored chunks:   {collection.count()}")
    print(f"Vector database: {VECTOR_DB_PATH}")

    if collection.count() != total_chunks:
        print(
            "\nWARNING: Stored count differs from the number "
            "of chunks generated. Check whether the collection "
            "already contained records."
        )


if __name__ == "__main__":
    index_repository()