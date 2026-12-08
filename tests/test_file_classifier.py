"""
Test for the module file_classifier.py
"""

from pathlib import Path

from src.file_classifier import classify_file


def test_python_file():
    result = classify_file(Path("src/main.py"))

    assert result["file_type"] == "source_code"
    assert result["language"] == "python"


def test_markdown_file():
    result = classify_file(Path("README.md"))

    assert result["file_type"] == "documentation"
    assert result["language"] == "markdown"


def test_rst_file():
    result = classify_file(Path("docs/installation.rst"))

    assert result["file_type"] == "documentation"
    assert result["language"] == "restructuredtext"


def test_requirements_file():
    result = classify_file(Path("requirements.txt"))

    assert result["file_type"] == "configuration"
    assert result["language"] == "requirements"


def test_dockerfile():
    result = classify_file(Path("Dockerfile"))

    assert result["file_type"] == "configuration"
    assert result["language"] == "dockerfile"


def test_unsupported_file():
    result = classify_file(Path("image.png"))

    assert result["file_type"] == "unsupported"
    assert result["language"] == "unknown"