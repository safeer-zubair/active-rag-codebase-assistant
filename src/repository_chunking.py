"""
Update: We have extended the functionality of the module to discover and
load all the supported files, so that the assistant can answer questions
about the entire database, including documentations and configuration files.
The chunking strategies have been updated accordingly to handle different
file types appropriately.
"""

from src.ast_chunking import create_ast_chunks
from src.chunking import chunk_python_file
from src.document_chunking import chunk_document_file
from src.config_chunking import chunk_config_file


def chunk_repository_files(
    loaded_files: list[dict],
    document_chunk_size: int = 40,
    document_overlap: int = 8,
    config_chunk_size: int = 40,
    config_overlap: int = 8,
) -> list[dict]:
    """
    Chunk repository files using the appropriate strategy.

    Python:
        AST-aware chunking, with line-based fallback.

    Documentation:
        Heading-aware chunking.

    Configuration:
        Format-aware logical chunking.

    Returns a unified list of chunks with consistent metadata.
    """

    all_chunks = []

    for file_data in loaded_files:
        file_type = file_data["file_type"]
        language = file_data["language"]

        if file_type == "source_code" and language == "python":
            try:
                file_chunks = create_ast_chunks(file_data)
                chunk_strategy = "python_ast"

            except SyntaxError:
                # Preserve ingestibility when Python parsing fails.
                file_chunks = chunk_python_file(
                    file_data,
                    chunk_size=document_chunk_size,
                    overlap=document_overlap,
                )
                chunk_strategy = "python_line_fallback"

        elif file_type == "documentation":
            file_chunks = chunk_document_file(
                file_data,
                chunk_size=document_chunk_size,
                overlap=document_overlap,
            )
            chunk_strategy = "document_structure"

        elif file_type == "configuration":
            file_chunks = chunk_config_file(
                file_data,
                chunk_size=config_chunk_size,
                overlap=config_overlap,
            )
            chunk_strategy = "configuration_structure"

        else:
            # Unsupported or unimplemented file categories.
            continue

        for chunk in file_chunks:
            # Attach common repository metadata without removing
            # the metadata produced by the specialized chunker.
            chunk["file_type"] = file_type
            chunk["language"] = language
            chunk["chunk_strategy"] = chunk_strategy

            # Keep a consistent chunk_type field.
            chunk.setdefault(
                "chunk_type",
                chunk.get("symbol_type", file_type)
            )

        all_chunks.extend(file_chunks)

    return all_chunks
