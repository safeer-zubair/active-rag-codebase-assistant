"""
Experimenting with the actual repository.
"""

from collections import Counter

from src.ingest import load_repository_files
from src.repository_chunking import chunk_repository_files


def main():
    from pathlib import Path

    project_root = Path(__file__).resolve().parents[1]
    repo_path = project_root / "data" / "requests"

    print("Loading repository files...")
    loaded_files = load_repository_files(repo_path)

    print(f"Loaded files: {len(loaded_files)}")

    print("\nChunking repository...")
    chunks = chunk_repository_files(loaded_files)

    print(f"Total chunks: {len(chunks)}")

    print("\nChunks by file type:")
    for file_type, count in Counter(
        chunk["file_type"] for chunk in chunks
    ).items():
        print(f"- {file_type}: {count}")

    print("\nChunks by strategy:")
    for strategy, count in Counter(
        chunk["chunk_strategy"] for chunk in chunks
    ).items():
        print(f"- {strategy}: {count}")

    print("\nFirst 10 chunks:")

    for chunk in chunks[:10]:
        print(
            f"\n{chunk['chunk_id']}"
            f"\nType: {chunk['file_type']}"
            f"\nStrategy: {chunk['chunk_strategy']}"
            f"\nLines: {chunk['start_line']}-{chunk['end_line']}"
            f"\nContent preview: {chunk['content'][:150]}"
        )


if __name__ == "__main__":
    main()