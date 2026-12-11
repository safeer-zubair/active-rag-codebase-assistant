"""
Chunking -> Vectorization -> Storage in ChromaDB.
"""

import json
from pathlib import Path

import chromadb


COLLECTION_NAME = "active_rag_repository_chunks"


def create_vector_store(
    persist_directory: Path,
    collection_name: str = COLLECTION_NAME,
):
    client = chromadb.PersistentClient(
        path=str(persist_directory)
    )

    collection = client.get_or_create_collection(
        name=collection_name,
        metadata={"hnsw:space": "cosine"},
    )

    return collection


def _serialize_metadata_value(value):
    """Convert complex metadata into Chroma-compatible values."""

    if value is None:
        return None

    if isinstance(value, (list, dict)):
        return json.dumps(value)

    return value


def prepare_chunk_document(chunk: dict) -> str:
    """Create context-rich text for embedding."""

    context_parts = []

    qualified_name = chunk.get("qualified_name")
    section_title = chunk.get("section_title")
    section_hierarchy = chunk.get("section_hierarchy")
    symbol_name = chunk.get("symbol_name")

    if qualified_name:
        context_parts.append(f"Symbol: {qualified_name}")
    elif symbol_name and symbol_name != "__module__":
        context_parts.append(f"Symbol: {symbol_name}")

    if section_hierarchy:
        context_parts.append(
            f"Section hierarchy: {' > '.join(section_hierarchy)}"
        )

    if section_title:
        context_parts.append(f"Section: {section_title}")

    return "\n".join(context_parts + [chunk["content"]])


def prepare_chunk_metadata(chunk: dict) -> dict:
    """Build metadata shared across heterogeneous chunks."""

    metadata = {
        "file_path": chunk["file_path"],
        "start_line": int(chunk["start_line"]),
        "end_line": int(chunk["end_line"]),
        "file_type": chunk.get("file_type", "unknown"),
        "language": chunk.get("language", "unknown"),
        "chunk_type": chunk.get("chunk_type", "unknown"),
        "chunk_strategy": chunk.get("chunk_strategy", "unknown"),
    }

    optional_fields = [
        "symbol_name",
        "qualified_name",
        "symbol_type",
        "parent_symbol",
        "control_context",
        "section_title",
        "section_hierarchy",
        "extension",
    ]

    for field in optional_fields:
        value = chunk.get(field)

        if value is not None:
            metadata[field] = _serialize_metadata_value(value)

    return metadata


def add_chunks(collection, chunks: list[dict], embeddings):
    """Insert or update repository chunks in ChromaDB."""

    if len(chunks) != len(embeddings):
        raise ValueError(
            "The number of chunks must match the number of embeddings."
        )

    if not chunks:
        return

    ids = [
        chunk["chunk_id"]
        for chunk in chunks
    ]

    documents = [
        prepare_chunk_document(chunk)
        for chunk in chunks
    ]

    metadatas = [
        prepare_chunk_metadata(chunk)
        for chunk in chunks
    ]

    collection.upsert(
        ids=ids,
        documents=documents,
        embeddings=embeddings.tolist(),
        metadatas=metadatas,
    )


def search_collection(
    collection,
    query_embedding,
    top_k: int = 10,
    where: dict | None = None,
) -> dict:
    """
    Retrieve the most similar repository chunks using vector similarity.
    """

    if top_k <= 0:
        raise ValueError("top_k must be greater than zero.")

    if collection.count() == 0:
        return {
            "ids": [[]],
            "documents": [[]],
            "metadatas": [[]],
            "distances": [[]],
        }

    query_vector = query_embedding.tolist()

    query_arguments = {
        "query_embeddings": [query_vector],
        "n_results": min(top_k, collection.count()),
        "include": [
            "documents",
            "metadatas",
            "distances",
        ],
    }

    if where is not None:
        query_arguments["where"] = where

    results = collection.query(**query_arguments)

    return results