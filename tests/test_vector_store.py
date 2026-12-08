
from src.vector_store import (
    prepare_chunk_document,
    prepare_chunk_metadata,
)


def test_python_chunk_metadata():
    chunk = {
        "file_path": "src/auth.py",
        "start_line": 10,
        "end_line": 20,
        "file_type": "source_code",
        "language": "python",
        "chunk_type": "function",
        "chunk_strategy": "python_ast",
        "qualified_name": "authenticate",
        "symbol_type": "function",
        "control_context": ["try"],
    }

    metadata = prepare_chunk_metadata(chunk)

    assert metadata["qualified_name"] == "authenticate"
    assert metadata["symbol_type"] == "function"
    assert metadata["control_context"] == '["try"]'


def test_documentation_chunk_metadata():
    chunk = {
        "file_path": "README.md",
        "start_line": 1,
        "end_line": 10,
        "file_type": "documentation",
        "language": "markdown",
        "chunk_type": "documentation",
        "chunk_strategy": "document_structure",
        "section_title": "Installation",
        "section_hierarchy": ["Getting Started", "Installation"],
    }

    metadata = prepare_chunk_metadata(chunk)

    assert metadata["section_title"] == "Installation"
    assert metadata["section_hierarchy"] == (
        '["Getting Started", "Installation"]'
    )
    assert "symbol_type" not in metadata


def test_configuration_chunk_metadata():
    chunk = {
        "file_path": "pyproject.toml",
        "start_line": 1,
        "end_line": 5,
        "file_type": "configuration",
        "language": "toml",
        "chunk_type": "configuration",
        "chunk_strategy": "configuration_structure",
    }

    metadata = prepare_chunk_metadata(chunk)

    assert metadata["file_type"] == "configuration"
    assert metadata["language"] == "toml"


def test_document_contains_section_context():
    chunk = {
        "content": "Install using pip.",
        "section_title": "Installation",
        "section_hierarchy": ["Getting Started", "Installation"],
    }

    document = prepare_chunk_document(chunk)

    assert "Installation" in document
    assert "Getting Started" in document
    assert "Install using pip." in document