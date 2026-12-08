"""
Format-aware logical boundaries chunking configuration for the repository.
Then apply a maximum chunk size and overlap to ensure that the chunks are of manageable size for processing.
"""

import re


TOML_SECTION = re.compile(r"^\s*\[.+\]\s*(?:#.*)?$")
YAML_TOP_LEVEL_KEY = re.compile(r"^[^\s#][^:]*:\s*(?:.*)?$")
DOCKER_INSTRUCTION = re.compile(
    r"^(FROM|RUN|CMD|ENTRYPOINT|COPY|ADD|WORKDIR|ENV|ARG|"
    r"EXPOSE|USER|VOLUME|LABEL|HEALTHCHECK|SHELL|STOPSIGNAL)\b",
    re.IGNORECASE,
)


def _is_boundary(line: str, language: str) -> bool:
    """Identify logical block boundaries for supported config formats."""

    stripped = line.strip()

    if not stripped:
        return False

    if language == "toml":
        return bool(TOML_SECTION.match(line))

    if language == "ini":
        return bool(TOML_SECTION.match(line))

    if language == "yaml":
        return bool(YAML_TOP_LEVEL_KEY.match(line))

    if language == "dockerfile":
        return bool(DOCKER_INSTRUCTION.match(stripped))

    if language == "requirements":
        return True

    if language == "json":
        # Keep JSON intact as one logical document initially.
        return False

    if language == "properties":
        return True

    return False


def _split_oversized_block(
    lines: list[str],
    start_line: int,
    chunk_size: int,
    overlap: int,
) -> list[dict]:
    """Split a logical block while preserving original line numbers."""

    chunks = []
    step_size = chunk_size - overlap

    for start_index in range(0, len(lines), step_size):
        end_index = min(start_index + chunk_size, len(lines))

        chunk_lines = lines[start_index:end_index]

        if not chunk_lines:
            continue

        actual_start = start_line + start_index
        actual_end = actual_start + len(chunk_lines) - 1

        chunks.append({
            "start_line": actual_start,
            "end_line": actual_end,
            "content": "\n".join(chunk_lines),
        })

        if end_index == len(lines):
            break

    return chunks


def chunk_config_file(
    file_data: dict,
    chunk_size: int = 40,
    overlap: int = 8,
) -> list[dict]:
    """
    Split configuration files into logical blocks.

    TOML/INI: sections
    YAML: top-level keys
    Dockerfile: instructions
    Requirements/properties: individual entries
    JSON: document-level chunks
    """

    if chunk_size <= 0:
        raise ValueError("chunk_size must be greater than 0")

    if overlap < 0:
        raise ValueError("overlap cannot be negative")

    if overlap >= chunk_size:
        raise ValueError("overlap must be less than chunk_size")

    file_path = file_data["file_path"]
    content = file_data["content"]
    language = file_data.get("language", "unknown")

    lines = content.splitlines()

    if not lines:
        return []

    blocks = []
    current_block = []
    current_start = 1

    for line_number, line in enumerate(lines, start=1):

        is_boundary = _is_boundary(line, language)

        # Start a new logical block when a boundary is encountered.
        if is_boundary and current_block:
            blocks.append({
                "start_line": current_start,
                "lines": current_block,
            })

            current_block = []
            current_start = line_number

        elif not current_block:
            current_start = line_number

        current_block.append(line)

    if current_block:
        blocks.append({
            "start_line": current_start,
            "lines": current_block,
        })

    chunks = []

    for block_index, block in enumerate(blocks):
        block_chunks = _split_oversized_block(
            block["lines"],
            block["start_line"],
            chunk_size,
            overlap,
        )

        for part_index, part in enumerate(block_chunks):
            chunks.append({
                "chunk_id": (
                    f"{file_path}:"
                    f"{part['start_line']}-{part['end_line']}"
                    f":config{block_index}_{part_index}"
                ),
                "file_path": file_path,
                "start_line": part["start_line"],
                "end_line": part["end_line"],
                "content": part["content"],
                "chunk_type": "configuration",
                "section_title": f"{language} block {block_index + 1}",
                "section_hierarchy": [language],
                "language": language,
            })

    return chunks
