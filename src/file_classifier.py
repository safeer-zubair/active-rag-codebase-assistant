"""
Provides the functionality to classify the file types in the repository.
The classification is based on the extension of the files.
"""

from pathlib import Path


DOCUMENTATION_EXTENSIONS = {
    ".md",
    ".markdown",
    ".rst",
    ".txt",
}

CONFIGURATION_EXTENSIONS = {
    ".toml",
    ".yaml",
    ".yml",
    ".json",
    ".ini",
    ".cfg",
    ".properties",
}

SPECIAL_FILES = {
    "dockerfile": ("configuration", "dockerfile"),
    "makefile": ("configuration", "makefile"),
    "requirements.txt": ("configuration", "requirements"),
    "pyproject.toml": ("configuration", "toml"),
    "setup.py": ("source_code", "python"),
}


def classify_file(file_path: Path) -> dict:
    """
    Identify the category and language of a repository file.
    """

    filename = file_path.name.lower()
    extension = file_path.suffix.lower()

    # Handle special filenames first
    if filename in SPECIAL_FILES:
        file_type, language = SPECIAL_FILES[filename]

    elif extension == ".py":
        file_type = "source_code"
        language = "python"

    elif extension in DOCUMENTATION_EXTENSIONS:
        file_type = "documentation"

        language = {
            ".md": "markdown",
            ".markdown": "markdown",
            ".rst": "restructuredtext",
            ".txt": "text",
        }[extension]

    elif extension in CONFIGURATION_EXTENSIONS:
        file_type = "configuration"

        language = {
            ".toml": "toml",
            ".yaml": "yaml",
            ".yml": "yaml",
            ".json": "json",
            ".ini": "ini",
            ".cfg": "ini",
            ".properties": "properties",
        }[extension]

    else:
        file_type = "unsupported"
        language = "unknown"

    return {
        "file_type": file_type,
        "language": language,
        "extension": extension,
    }
