"""
Tests for the config file chunking in the module config_chunking.py.
"""

import pytest

from src.config_chunking import chunk_config_file


def test_empty_config():
    file_data = {
        "file_path": "config.toml",
        "content": "",
        "language": "toml",
    }

    assert chunk_config_file(file_data) == []


def test_toml_sections():
    file_data = {
        "file_path": "pyproject.toml",
        "language": "toml",
        "content": (
            "[project]\n"
            'name = "example"\n'
            'version = "1.0"\n'
            "\n"
            "[tool.pytest.ini_options]\n"
            'testpaths = ["tests"]\n'
        ),
    }

    chunks = chunk_config_file(file_data)

    assert len(chunks) == 2
    assert "[project]" in chunks[0]["content"]
    assert "[tool.pytest.ini_options]" in chunks[1]["content"]


def test_ini_sections():
    file_data = {
        "file_path": "pytest.ini",
        "language": "ini",
        "content": (
            "[pytest]\n"
            "testpaths = tests\n"
            "\n"
            "[coverage]\n"
            "branch = True\n"
        ),
    }

    chunks = chunk_config_file(file_data)

    assert len(chunks) == 2
    assert "[pytest]" in chunks[0]["content"]
    assert "[coverage]" in chunks[1]["content"]


def test_yaml_top_level_keys():
    file_data = {
        "file_path": "config.yml",
        "language": "yaml",
        "content": (
            "name: CI\n"
            "jobs:\n"
            "  test:\n"
            "    steps:\n"
            "      - run: pytest\n"
            "on: push\n"
        ),
    }

    chunks = chunk_config_file(file_data)

    assert len(chunks) == 3
    assert "jobs:" in chunks[1]["content"]
    assert "      - run: pytest" in chunks[1]["content"]


def test_dockerfile_instructions():
    file_data = {
        "file_path": "Dockerfile",
        "language": "dockerfile",
        "content": (
            "FROM python:3.12\n"
            "WORKDIR /app\n"
            "COPY . .\n"
            "RUN pip install -r requirements.txt\n"
        ),
    }

    chunks = chunk_config_file(file_data)

    assert len(chunks) == 4
    assert chunks[0]["content"] == "FROM python:3.12"
    assert chunks[1]["content"] == "WORKDIR /app"


def test_requirements_entries():
    file_data = {
        "file_path": "requirements.txt",
        "language": "requirements",
        "content": (
            "fastapi\n"
            "uvicorn\n"
            "pytest\n"
        ),
    }

    chunks = chunk_config_file(file_data)

    assert len(chunks) == 3
    assert chunks[0]["content"] == "fastapi"
    assert chunks[1]["content"] == "uvicorn"


def test_json_document():
    file_data = {
        "file_path": "config.json",
        "language": "json",
        "content": (
            '{\n'
            '  "name": "example",\n'
            '  "version": "1.0"\n'
            '}\n'
        ),
    }

    chunks = chunk_config_file(file_data)

    assert len(chunks) == 1
    assert '"name": "example"' in chunks[0]["content"]


def test_oversized_block():
    content = "\n".join(
        f"setting_{number} = {number}"
        for number in range(100)
    )

    file_data = {
        "file_path": "config.toml",
        "language": "toml",
        "content": content,
    }

    chunks = chunk_config_file(
        file_data,
        chunk_size=20,
        overlap=5,
    )

    assert len(chunks) > 1
    assert all(
        len(chunk["content"].splitlines()) <= 20
        for chunk in chunks
    )


def test_line_number_preservation():
    file_data = {
        "file_path": "config.toml",
        "language": "toml",
        "content": (
            "# Project settings\n"
            "\n"
            "[project]\n"
            'name = "example"\n'
        ),
    }

    chunks = chunk_config_file(file_data)

    assert len(chunks) == 2

    # Comment block
    assert chunks[0]["start_line"] == 1
    assert chunks[0]["end_line"] == 2

    # Project section
    assert chunks[1]["start_line"] == 3
    assert chunks[1]["end_line"] == 4

@pytest.mark.parametrize(
    "chunk_size, overlap",
    [
        (0, 0),
        (-1, 0),
        (10, -1),
        (10, 10),
    ],
)
def test_invalid_parameters(chunk_size, overlap):
    file_data = {
        "file_path": "config.toml",
        "language": "toml",
        "content": "[project]\nname = 'example'",
    }

    with pytest.raises(ValueError):
        chunk_config_file(
            file_data,
            chunk_size=chunk_size,
            overlap=overlap,
        )