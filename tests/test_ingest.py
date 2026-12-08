"""
Test for the module ingest.py

After extending the functionality of the module to discover and load all the
supported files, the tests have been updated to cover the new functionality.
"""
from pathlib import Path

import pytest

from src.ingest import (
    discover_repository_files,
    discover_python_files,
    load_repository_files,
    load_python_files,
)


def create_file(base_path: Path, relative_path: str, content: str):
    file_path = base_path / relative_path
    file_path.parent.mkdir(parents=True, exist_ok=True)
    file_path.write_text(content, encoding="utf-8")
    return file_path


def test_discover_repository_files(tmp_path):
    create_file(tmp_path, "main.py", "print('hello')")
    create_file(tmp_path, "README.md", "# Project")
    create_file(tmp_path, "docs/guide.md", "# Guide")
    create_file(tmp_path, "config.toml", "[project]")
    create_file(tmp_path, "image.png", "not really an image")

    files = discover_repository_files(tmp_path)
    relative_paths = {
        file.relative_to(tmp_path).as_posix()
        for file in files
    }

    assert relative_paths == {
        "main.py",
        "README.md",
        "docs/guide.md",
        "config.toml",
    }


def test_documentation_and_tests_are_included(tmp_path):
    create_file(tmp_path, "docs/guide.md", "# Guide")
    create_file(tmp_path, "tests/test_app.py", "def test_app(): pass")

    files = discover_repository_files(tmp_path)

    assert len(files) == 2


def test_excluded_directories(tmp_path):
    create_file(tmp_path, "src/app.py", "print('app')")
    create_file(tmp_path, ".venv/lib/package.py", "print('ignored')")
    create_file(tmp_path, "__pycache__/cached.py", "print('ignored')")
    create_file(tmp_path, "build/generated.py", "print('ignored')")

    files = discover_repository_files(tmp_path)

    relative_paths = {
        file.relative_to(tmp_path).as_posix()
        for file in files
    }

    assert relative_paths == {"src/app.py"}


def test_discover_python_files(tmp_path):
    create_file(tmp_path, "main.py", "print('hello')")
    create_file(tmp_path, "README.md", "# Project")
    create_file(tmp_path, "src/app.py", "print('app')")

    files = discover_python_files(tmp_path)

    relative_paths = {
        file.relative_to(tmp_path).as_posix()
        for file in files
    }

    assert relative_paths == {"main.py", "src/app.py"}


def test_missing_repository(tmp_path):
    missing_path = tmp_path / "missing"

    with pytest.raises(FileNotFoundError):
        discover_repository_files(missing_path)


def test_repository_path_is_file(tmp_path):
    file_path = tmp_path / "not_a_directory"
    file_path.write_text("hello", encoding="utf-8")

    with pytest.raises(NotADirectoryError):
        discover_repository_files(file_path)


def test_load_repository_files_metadata(tmp_path):
    create_file(tmp_path, "main.py", "print('hello')\n")
    create_file(tmp_path, "README.md", "# Project\n")

    files = load_repository_files(tmp_path)

    assert len(files) == 2

    python_file = next(
        item for item in files if item["file_path"] == "main.py"
    )

    assert python_file["content"] == "print('hello')\n"
    assert python_file["line_count"] == 1
    assert python_file["file_type"] == "source_code"
    assert python_file["language"] == "python"
    assert python_file["extension"] == ".py"


def test_load_python_files_backward_compatibility(tmp_path):
    create_file(tmp_path, "main.py", "print('hello')")
    create_file(tmp_path, "README.md", "# Project")

    files = load_python_files(tmp_path)

    assert len(files) == 1
    assert files[0]["file_path"] == "main.py"
    assert files[0]["language"] == "python"
