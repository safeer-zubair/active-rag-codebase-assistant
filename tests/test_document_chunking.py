"""
Tests for the document chunking in the module document_chunking.py.
"""

import pytest

from src.document_chunking import chunk_document_file


def test_empty_document():
    file_data = {
        "file_path": "README.md",
        "content": "",
    }

    assert chunk_document_file(file_data) == []


def test_single_heading():
    file_data = {
        "file_path": "README.md",
        "content": "# Installation\nInstall using pip.\n",
    }

    chunks = chunk_document_file(file_data)

    assert len(chunks) == 1
    assert chunks[0]["section_title"] == "Installation"
    assert chunks[0]["section_hierarchy"] == ["Installation"]
    assert chunks[0]["start_line"] == 1
    assert chunks[0]["end_line"] == 2


def test_nested_heading_hierarchy():
    file_data = {
        "file_path": "README.md",
        "content": (
            "# Requests\n"
            "Introduction\n"
            "## Usage\n"
            "Usage information\n"
            "### Authentication\n"
            "Authentication information\n"
        ),
    }

    chunks = chunk_document_file(file_data)

    authentication_chunk = next(
        chunk for chunk in chunks
        if chunk["section_title"] == "Authentication"
    )

    assert authentication_chunk["section_hierarchy"] == [
        "Requests",
        "Usage",
        "Authentication",
    ]


def test_document_without_headings():
    file_data = {
        "file_path": "notes.txt",
        "content": "First line\nSecond line\nThird line",
    }

    chunks = chunk_document_file(file_data)

    assert len(chunks) == 1
    assert chunks[0]["section_title"] == "Introduction"
    assert chunks[0]["start_line"] == 1
    assert chunks[0]["end_line"] == 3


def test_oversized_section():
    content = "\n".join(
        f"Line {number}" for number in range(1, 101)
    )

    file_data = {
        "file_path": "README.md",
        "content": "# Large Section\n" + content,
    }

    chunks = chunk_document_file(
        file_data,
        chunk_size=40,
        overlap=8,
    )

    assert len(chunks) > 1
    assert all(len(chunk["content"].splitlines()) <= 40 for chunk in chunks)


def test_chunk_line_numbers():
    file_data = {
        "file_path": "README.md",
        "content": (
            "# Introduction\n"
            "Line 2\n"
            "## Installation\n"
            "Line 4\n"
        ),
    }

    chunks = chunk_document_file(file_data)

    installation_chunk = next(
        chunk for chunk in chunks
        if chunk["section_title"] == "Installation"
    )

    assert installation_chunk["start_line"] == 3
    assert installation_chunk["end_line"] == 4


@pytest.mark.parametrize(
    "chunk_size, overlap",
    [
        (0, 0),
        (-1, 0),
        (10, -1),
        (10, 10),
    ],
)
def test_invalid_chunk_parameters(chunk_size, overlap):
    file_data = {
        "file_path": "README.md",
        "content": "# Introduction\nSome text",
    }

    with pytest.raises(ValueError):
        chunk_document_file(
            file_data,
            chunk_size=chunk_size,
            overlap=overlap,
        )