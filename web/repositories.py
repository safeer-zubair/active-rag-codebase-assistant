"""
Opening a repository: download it, split it into chunks, and index it.

Each repository keeps its own code and its own index:

    data/requests + data/chroma_db      the original Requests repo, used by eval/
    data/repos/<owner>__<name>/         every repository opened from a link
"""

import os
import re
import subprocess
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA = PROJECT_ROOT / "data"

DEFAULT_REPO = "psf/requests"
GITHUB_LINK = re.compile(
    r"^(?:https?://)?(?:www\.)?(?:github\.com/)?([\w-]+)/([\w.-]+?)(?:\.git)?/?$"
)

EMBEDDING_BATCH = 64
STORE_BATCH = 1000

_embedder = None  # the embedding model is slow to load, so it is loaded once


class RepositoryError(RuntimeError):
    """A repository could not be opened. The message is shown to the user."""


# ----------------------------------------------------------------------
# Names and folders
# ----------------------------------------------------------------------

def parse_link(link: str) -> str:
    """'https://github.com/pallets/flask' becomes 'pallets/flask'."""
    match = GITHUB_LINK.match(link.strip())

    if not match:
        raise RepositoryError(
            "That is not a GitHub repository link. "
            "It should look like https://github.com/owner/name"
        )

    return f"{match[1]}/{match[2]}"


def folders(repo: str) -> tuple[Path, Path]:
    """Where the code and the index of a repository are kept."""
    if repo.lower() == DEFAULT_REPO:
        return DATA / "requests", DATA / "chroma_db"

    folder = DATA / "repos" / repo.lower().replace("/", "__")
    return folder / "code", folder / "index"


def is_indexed(repo: str) -> bool:
    return (folders(repo)[1] / "chroma.sqlite3").exists()


def indexed_repositories() -> list[str]:
    """Every repository that can be opened without indexing it again."""
    saved = [
        folder.name.replace("__", "/", 1)
        for folder in sorted((DATA / "repos").glob("*__*"))
    ]
    return [repo for repo in [DEFAULT_REPO, *saved] if is_indexed(repo)]


def commit_of(code: Path) -> str:
    # Without its own .git, git would answer for the project around it.
    if not (code / ".git").exists():
        return "unknown"

    result = subprocess.run(
        ["git", "-C", str(code), "rev-parse", "--short", "HEAD"],
        capture_output=True, text=True,
    )
    return result.stdout.strip() or "unknown"


# ----------------------------------------------------------------------
# Download and index
# ----------------------------------------------------------------------

def download(repo: str, code: Path) -> None:
    code.parent.mkdir(parents=True, exist_ok=True)

    try:
        result = subprocess.run(
            # Links inside a repository could point at private files on this
            # computer, so git stores them as plain text instead.
            ["git", "clone", "--depth", "1", "-c", "core.symlinks=false",
             f"https://github.com/{repo}.git", str(code)],
            capture_output=True, text=True,
            env={**os.environ, "GIT_TERMINAL_PROMPT": "0"},
        )
    except FileNotFoundError:
        raise RepositoryError("Git is not installed on this computer.") from None

    if result.returncode != 0:
        raise RepositoryError(
            f"Could not download {repo}. Check that the link is right, "
            f"that the repository is public, and that you are online."
        )


def build_index(code: Path, index: Path, model, report) -> None:
    from src.ingest import load_repository_files
    from src.repository_chunking import chunk_repository_files
    from src.vector_store import (
        add_chunks, create_vector_store, prepare_chunk_document,
    )

    report("Reading and chunking the files")
    chunks = chunk_repository_files(load_repository_files(code))
    chunks = list({chunk["chunk_id"]: chunk for chunk in chunks}.values())

    if not chunks:
        raise RepositoryError(
            "No Python, documentation or configuration files were found."
        )

    # Embed everything before storing anything, so that an interrupted run
    # never leaves a half-finished index behind.
    documents = [prepare_chunk_document(chunk) for chunk in chunks]
    batches = []

    for start in range(0, len(documents), EMBEDDING_BATCH):
        report("Embedding the chunks", done=start, total=len(documents))
        batches.append(model.encode(
            documents[start:start + EMBEDDING_BATCH],
            convert_to_numpy=True, normalize_embeddings=True,
        ))

    import numpy
    embeddings = numpy.concatenate(batches)

    report("Saving the index")
    collection = create_vector_store(index)

    for start in range(0, len(chunks), STORE_BATCH):
        end = start + STORE_BATCH
        add_chunks(collection, chunks[start:end], embeddings[start:end])


def open_repository(repo: str, report=lambda text, **progress: None) -> dict:
    """
    Load a repository, downloading and indexing it first if necessary.
    `report` is called with a short text before each step.
    """
    global _embedder

    from src.dependency_check import register_known_symbols
    from src.embeddings import EmbeddingModel
    from src.hybrid_retreival import build_bm25_index
    from src.vector_store import create_vector_store

    code, index = folders(repo)

    if not is_indexed(repo) and not code.exists():
        report(f"Downloading {repo} from GitHub")
        download(repo, code)

    if _embedder is None:
        report("Loading the embedding model")
        _embedder = EmbeddingModel()

    if not is_indexed(repo) or create_vector_store(index).count() == 0:
        build_index(code, index, _embedder.model, report)

    report("Opening the index")
    collection = create_vector_store(index)
    bm25_index = build_bm25_index(collection)
    register_known_symbols(bm25_index["metadatas"])

    return {
        "name": repo,
        "commit": commit_of(code),
        "chunks": collection.count(),
        # What src.pipeline.ask_question needs to search this repository.
        "resources": {
            "model": _embedder.model,
            "collection": collection,
            "bm25_index": bm25_index,
        },
    }
