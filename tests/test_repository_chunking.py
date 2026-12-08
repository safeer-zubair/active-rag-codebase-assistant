"""
New tests for the module repository_chunking.py, which is responsible for chunking
the files in the repository based on their type. The tests cover various scenarios.
"""

from src.repository_chunking import chunk_repository_files


def test_python_file_uses_ast_chunker():
    loaded_files = [{
        "file_path": "src/example.py",
        "content": (
            "class Example:\n"
            "    def hello(self):\n"
            "        return 'hello'\n"
        ),
        "file_type": "source_code",
        "language": "python",
    }]

    chunks = chunk_repository_files(loaded_files)

    assert len(chunks) >= 2

    method_chunk = next(
        chunk for chunk in chunks
        if chunk.get("qualified_name") == "Example.hello"
    )

    assert method_chunk["symbol_type"] == "method"
    assert method_chunk["chunk_strategy"] == "python_ast"
    assert method_chunk["file_type"] == "source_code"


def test_documentation_uses_document_chunker():
    loaded_files = [{
        "file_path": "README.md",
        "content": (
            "# Project\n"
            "Project introduction\n"
            "## Installation\n"
            "Install using pip\n"
        ),
        "file_type": "documentation",
        "language": "markdown",
    }]

    chunks = chunk_repository_files(loaded_files)

    assert len(chunks) == 2

    installation_chunk = next(
        chunk for chunk in chunks
        if chunk["section_title"] == "Installation"
    )

    assert installation_chunk["chunk_strategy"] == "document_structure"
    assert installation_chunk["language"] == "markdown"


def test_configuration_uses_config_chunker():
    loaded_files = [{
        "file_path": "pyproject.toml",
        "content": (
            "[project]\n"
            'name = "example"\n'
            "\n"
            "[tool.pytest.ini_options]\n"
            'testpaths = ["tests"]\n'
        ),
        "file_type": "configuration",
        "language": "toml",
    }]

    chunks = chunk_repository_files(loaded_files)

    assert len(chunks) == 2
    assert all(
        chunk["chunk_strategy"] == "configuration_structure"
        for chunk in chunks
    )
    assert all(chunk["file_type"] == "configuration" for chunk in chunks)


def test_python_syntax_error_uses_line_fallback():
    loaded_files = [{
        "file_path": "broken.py",
        "content": (
            "def broken(:\n"
            "    return True\n"
        ),
        "file_type": "source_code",
        "language": "python",
    }]

    chunks = chunk_repository_files(loaded_files)

    assert len(chunks) == 1
    assert chunks[0]["chunk_strategy"] == "python_line_fallback"
    assert chunks[0]["file_type"] == "source_code"


def test_empty_repository():
    assert chunk_repository_files([]) == []


def test_unsupported_file_type_is_skipped():
    loaded_files = [{
        "file_path": "image.png",
        "content": "not supported",
        "file_type": "unsupported",
        "language": "unknown",
    }]

    assert chunk_repository_files(loaded_files) == []


def test_all_chunks_have_common_metadata():
    loaded_files = [
        {
            "file_path": "example.py",
            "content": "def hello():\n    return 'hi'\n",
            "file_type": "source_code",
            "language": "python",
        },
        {
            "file_path": "README.md",
            "content": "# Project\nDescription\n",
            "file_type": "documentation",
            "language": "markdown",
        },
        {
            "file_path": "config.toml",
            "content": "[project]\nname = 'example'\n",
            "file_type": "configuration",
            "language": "toml",
        },
    ]

    chunks = chunk_repository_files(loaded_files)

    assert len(chunks) > 0

    for chunk in chunks:
        assert chunk["file_path"]
        assert chunk["start_line"] > 0
        assert chunk["end_line"] >= chunk["start_line"]
        assert chunk["content"]
        assert chunk["file_type"]
        assert chunk["language"]
        assert chunk["chunk_type"]
        assert chunk["chunk_strategy"]