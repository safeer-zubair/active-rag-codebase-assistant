"""
The web server for the codebase assistant.

    python web/server.py            then open http://127.0.0.1:5000
    python web/server.py --demo     saved answers, no model or index needed

The page talks to three addresses:

    GET  /api/status       which repository and model are in use
    POST /api/repository   open a repository from a link
    POST /api/ask          answer a question

The two POST addresses take a while, so they reply with one line of JSON per
event: first any number of "progress" events, then one "done" or "error".
"""

import json
import queue
import sys
import threading
import time
from pathlib import Path

from flask import Flask, Response, request

sys.path.append(str(Path(__file__).resolve().parent.parent))  # to find src/

import progress_tap  # noqa: E402
import repositories  # noqa: E402
import results  # noqa: E402

DEMO = "--demo" in sys.argv
PORT = 5000

REQUESTS_EXAMPLES = [
    "How are redirect responses processed, and how is the history recorded?",
    "Where is the Basic authorization header built?",
    "How do cookies get from a session into a request and back?",
    "What stops the library from redirecting forever?",
]
GENERAL_EXAMPLES = [
    "What does this project do, and where does it start?",
    "What are the main classes, and how do they work together?",
    "How are errors handled?",
    "How is the project configured?",
]

app = Flask(__name__)
current = None            # the open repository, as open_repository returns it
busy = threading.Lock()   # one question or one indexing run at a time

if DEMO:
    import demo
    current = demo.REPOSITORY


# ----------------------------------------------------------------------
# Sending progress to the page
# ----------------------------------------------------------------------

def stream(work) -> Response:
    """
    Run work(send, page_closed) in the background and pass on every event
    it sends.
    What work returns becomes the "done" event.
    """
    events = queue.Queue()
    page_closed = threading.Event()

    def run():
        with busy:
            try:
                events.put({"event": "done", **work(events.put, page_closed)})
            except Exception as error:
                app.logger.exception("The request failed")
                events.put({"event": "error", **results.explain_error(error)})
        events.put(None)  # nothing more to send

    def lines():
        try:
            while (event := events.get()) is not None:
                yield json.dumps(event) + "\n"
        finally:
            page_closed.set()  # finished, or the page was closed or reloaded

    threading.Thread(target=run, daemon=True).start()
    return Response(lines(), mimetype="application/x-ndjson")


def describe(event: str, info: dict) -> str | None:
    """One line of text for each step of the pipeline."""
    if event == "aspects_start":
        return "Working out what the answer must cover"
    if event == "aspects":
        return "Needed: " + "; ".join(a["aspect"] for a in info["aspects"])
    if event == "search":
        return f"Searching for “{info['query']}”"
    if event == "found":
        return f"Found {info['count']} chunks"
    if event == "check":
        return "Checking the evidence"
    if event == "verdict":
        if info["assessment"]["is_sufficient"]:
            return "The evidence covers everything needed"
        missing = info["assessment"].get("missing_information") or ["some details"]
        return f"Still missing: {missing[0]}"
    if event == "writing":
        return "Writing the answer"
    if event == "busy":
        reason = f"is busy (error {info['code']})" if info["code"] else "did not reply"
        return (
            f"Gemini {reason}. Trying again in {info['wait']} seconds, "
            f"retry {info['tries']}"
        )
    return None


# ----------------------------------------------------------------------
# Addresses
# ----------------------------------------------------------------------

@app.get("/")
def page():
    return app.send_static_file("index.html")


@app.get("/api/status")
def status():
    if DEMO:
        model, repos, examples = "demo", [current["name"]], demo.QUESTIONS
    else:
        from src.llm_client import get_active_model

        model = get_active_model() or "no model set"
        repos = repositories.indexed_repositories()
        is_requests = current and current["name"] == repositories.DEFAULT_REPO
        examples = REQUESTS_EXAMPLES if is_requests else GENERAL_EXAMPLES

    return {
        "repo": current and {
            key: current[key] for key in ("name", "commit", "chunks")
        },
        "model": model,
        "repos": repos,
        "examples": examples,
        "demo": DEMO,
    }


@app.post("/api/repository")
def open_repository():
    link = request.get_json()["link"]

    def work(send, page_closed):
        global current

        if DEMO:
            raise repositories.RepositoryError(
                "Demo mode only has psf/requests. Start the server without "
                "--demo to open other repositories."
            )

        def report(text, **progress):
            send({"event": "progress", "text": text, **progress})

        current = repositories.open_repository(repositories.parse_link(link), report)
        return {}

    return stream(work)


@app.post("/api/ask")
def ask():
    data = request.get_json()

    def work(send, page_closed):
        if DEMO:
            ask_question = demo.ask_question
        else:
            from src.pipeline import ask_question
            progress_tap.install()

        if current is None:
            raise repositories.RepositoryError("Open a repository first.")

        def listener(event, **info):
            if page_closed.is_set():
                raise RuntimeError("The page was closed, so the question was dropped.")
            text = describe(event, info)
            if text:
                send({"event": "progress", "text": text, "busy": event == "busy"})

        started = time.time()
        progress_tap.listener = listener

        try:
            result = ask_question(
                query=data["question"],
                resources=current["resources"],
                top_k=int(data["top_k"]),
                max_retries=int(data["max_retries"]),
            )
        finally:
            progress_tap.listener = None

        return {
            "repo": current["name"],
            "result": results.for_page(result, time.time() - started),
        }

    return stream(work)


if __name__ == "__main__":
    if not DEMO and repositories.is_indexed(repositories.DEFAULT_REPO):
        print("Loading the index and the embedding model...")
        current = repositories.open_repository(repositories.DEFAULT_REPO)

    print(f"\nReady. Open http://127.0.0.1:{PORT} in your browser.\n")
    app.run(host="127.0.0.1", port=PORT, threaded=True)
