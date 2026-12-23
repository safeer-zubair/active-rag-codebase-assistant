"""
Demo mode: replays saved answers, so the interface works without an index,
a model or an API key. Start it with:  python web/server.py --demo
"""

import json
import time
from pathlib import Path

import progress_tap

SAVED = json.loads(
    (Path(__file__).parent / "demo_data.json").read_text(encoding="utf-8")
)

REPOSITORY = {"name": "psf/requests", "commit": "3c7baaa", "chunks": 1140,
              "resources": None}
QUESTIONS = list(SAVED)


class DemoOnly(RuntimeError):
    """The question has no saved answer."""


def ask_question(query: str, **_) -> dict:
    """Same result and same progress events as src.pipeline.ask_question."""
    if query not in SAVED:
        raise DemoOnly("Demo mode can only answer the example questions.")

    result = SAVED[query]
    retrieval = result["retrieval"]

    progress_tap.emit("aspects_start")
    time.sleep(0.6)
    progress_tap.emit("aspects", aspects=retrieval["required_aspects"])

    for attempt in retrieval["retrieval_attempts"]:
        progress_tap.emit("search", query=attempt["search_query"])
        time.sleep(0.4)
        progress_tap.emit("found", count=attempt["retrieved_count"], ids=[])
        progress_tap.emit("check")
        time.sleep(0.8)
        progress_tap.emit("verdict", assessment=attempt["llm_assessment"])

    if result["status"] == "success":
        progress_tap.emit("writing")
        time.sleep(0.8)

    return result
