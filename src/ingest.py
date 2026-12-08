"""
Module for ingesting and loading files from the repository.
Previous version had only the functionality to discover the Python source files in the repository.
Now it has been extended to discover and load all the supported files, so that the assisstant
can answer questions about the entire database, including documentations and configuration files.
"""

from pathlib import Path

from src.file_classifier import classify_file

EXCLUDED_DIRS = {
    ".git",
    ".venv",
    "venv",
    "__pycache__",
    ".pytest_cache",
    ".mypy_cache",
    ".ruff_cache",
    "build",
    "dist",
    "vendor",
    "node_modules",
}


def discover_repository_files(repo_path: Path) -> list[Path]:
    """
    Discover all supported files inside a repository.

    Excludes generated, cached, virtual-environment and vendor directories.
    Documentation and test files are intentionally included.
    """
    if not repo_path.exists():
        raise FileNotFoundError(f"Expected a directory: {repo_path}")

    if not repo_path.is_dir():
        raise NotADirectoryError(f"Expected a directory: {repo_path}")

    discovered_files = []

    for file_path in repo_path.rglob("*"):
        if not file_path.is_file():
            continue

        relative_path = file_path.relative_to(repo_path)

        # Skip files inside excluded directories.
        if any(part in EXCLUDED_DIRS for part in relative_path.parts[:-1]):
            continue

        classification = classify_file(file_path)

        if classification["file_type"] == "unsupported":
            continue

        discovered_files.append(file_path)

    return sorted(discovered_files)


def load_repository_files(repo_path: Path) -> list[dict]:
    """
    Read supported repository files and attach classification metadata.
    """
    repository_files = discover_repository_files(repo_path)
    loaded_files = []

    for file_path in repository_files:
        relative_path = file_path.relative_to(repo_path).as_posix()

        try:
            content = file_path.read_text(
                encoding="utf-8",
                errors="replace",
            )
        except OSError:
            # Skip files that cannot be read.
            continue

        classification = classify_file(file_path)

        loaded_files.append({
            "file_path": relative_path,
            "content": content,
            "line_count": len(content.splitlines()),
            "file_type": classification["file_type"],
            "language": classification["language"],
            "extension": classification["extension"],
        })

    return loaded_files


def discover_python_files(repo_path: Path) -> list[Path]:
    """
    Backward-compatible function for discovering Python source files.
    """
    return [
        file_path
        for file_path in discover_repository_files(repo_path)
        if file_path.suffix.lower() == ".py"
    ]


def load_python_files(repo_path: Path) -> list[dict]:
    """
    Backward-compatible function for loading Python files.
    """
    return [
        file_data
        for file_data in load_repository_files(repo_path)
        if file_data["language"] == "python"
        and file_data["file_type"] == "source_code"
    ]


def main():
    project_root = Path(__file__).resolve().parents[1]
    repo_path = project_root / "data" / "requests"

    print("Starting repository ingestion...")

    loaded_files = load_repository_files(repo_path)

    print(f"\nTotal supported files loaded: {len(loaded_files)}")

    for file_data in loaded_files[:15]:
        print(
            f"- {file_data['file_path']} "
            f"| {file_data['file_type']} "
            f"| {file_data['language']}"
        )

    print("\nRepository ingestion completed.")


if __name__ == "__main__":
    main()