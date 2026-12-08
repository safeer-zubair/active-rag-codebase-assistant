"""
Module for chunking markdown documents into smaller pieces for processing.
"""

import re


HEADING_PATTERN = re.compile(r"^(#{1,6})\s+(.+?)\s*#*\s*$")


def chunk_document_file(
    file_data: dict,
    chunk_size: int = 40,
    overlap: int = 8,
) -> list[dict]:
    """
    Split a documentation file into heading-aware chunks.

    Each chunk preserves its section hierarchy and original line numbers.
    """

    if chunk_size <= 0:
        raise ValueError("chunk_size must be greater than 0")

    if overlap < 0:
        raise ValueError("overlap cannot be negative")

    if overlap >= chunk_size:
        raise ValueError("overlap must be less than chunk_size")

    content = file_data["content"]
    file_path = file_data["file_path"]

    lines = content.splitlines()

    if not lines:
        return []

    sections = []
    heading_stack = []
    current_section = None

    for line_number, line in enumerate(lines, start=1):
        match = HEADING_PATTERN.match(line)

        if match:
            level = len(match.group(1))
            title = match.group(2).strip()

            if current_section is not None:
                current_section["end_line"] = line_number - 1
                sections.append(current_section)

            heading_stack = [
                heading
                for heading in heading_stack
                if heading["level"] < level
            ]

            heading = {
                "level": level,
                "title": title,
            }

            heading_stack.append(heading)

            current_section = {
                "section_title": title,
                "section_hierarchy": [
                    item["title"] for item in heading_stack
                ],
                "start_line": line_number,
                "content_lines": [line],
            }

        elif current_section is None:
            current_section = {
                "section_title": "Introduction",
                "section_hierarchy": [],
                "start_line": line_number,
                "content_lines": [line],
            }

        else:
            current_section["content_lines"].append(line)

    if current_section is not None:
        current_section["end_line"] = len(lines)
        sections.append(current_section)

    chunks = []
    step_size = chunk_size - overlap

    for section_index, section in enumerate(sections):
        section_lines = section["content_lines"]
        section_start = section["start_line"]

        for start_index in range(0, len(section_lines), step_size):
            end_index = min(
                start_index + chunk_size,
                len(section_lines),
            )

            chunk_lines = section_lines[start_index:end_index]

            if not chunk_lines:
                continue

            actual_start_line = section_start + start_index
            actual_end_line = actual_start_line + len(chunk_lines) - 1

            chunks.append({
                "chunk_id": (
                    f"{file_path}:"
                    f"{actual_start_line}-{actual_end_line}"
                    f":doc{section_index}"
                ),
                "file_path": file_path,
                "start_line": actual_start_line,
                "end_line": actual_end_line,
                "content": "\n".join(chunk_lines),
                "chunk_type": "documentation",
                "section_title": section["section_title"],
                "section_hierarchy": section["section_hierarchy"],
            })

            if end_index == len(section_lines):
                break

    return chunks