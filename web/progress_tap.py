"""
Live progress for the interface, without changing anything in src/.

The functions the active loop calls are wrapped once, and each wrapper reports
what is happening to whatever is assigned to `listener`.
"""

import time

BUSY_CODES = (500, 502, 503, 504)
LONGEST_WAIT = 30  # seconds

listener = None  # callable(event, **info), set by the app for each question


def emit(event: str, **info) -> None:
    if listener is not None:
        listener(event, **info)


def is_temporary(error: Exception) -> bool:
    """True when Gemini is busy or unreachable, so trying again can help."""
    status = getattr(error, "status_code", None)

    if status is None:
        return isinstance(error.__cause__, OSError)  # no reply at all

    return status in BUSY_CODES


def keep_trying(function):
    """Repeat a call to Gemini until it works or fails for a lasting reason."""

    def call(*args, **kwargs):
        wait, tries = 2, 1

        while True:
            try:
                return function(*args, **kwargs)
            except Exception as error:
                if not is_temporary(error):
                    raise  # for example 429, or a wrong API key
                code = getattr(error, "status_code", None)

            emit("busy", code=code, wait=wait, tries=tries)
            time.sleep(wait)
            wait, tries = min(wait * 2, LONGEST_WAIT), tries + 1

    return call


def install() -> None:
    import src.active as active
    import src.llm_client as llm_client
    import src.pipeline as pipeline

    if getattr(active, "_progress_tap_installed", False):
        return

    active._progress_tap_installed = True
    llm_client._gemini_generate = keep_trying(llm_client._gemini_generate)

    retrieve = active.retrieve_hybrid
    extract = active.extract_required_aspects
    evaluate = active.evaluate_evidence
    generate = pipeline.generate_grounded_answer

    def retrieve_hybrid(*args, **kwargs):
        emit("search", query=kwargs.get("query", args[0] if args else ""))
        results = retrieve(*args, **kwargs)
        emit("found", count=len(results), ids=[r["chunk_id"] for r in results])
        return results

    def extract_required_aspects(*args, **kwargs):
        emit("aspects_start")
        aspects = extract(*args, **kwargs)
        emit("aspects", aspects=aspects)
        return aspects

    def evaluate_evidence(*args, **kwargs):
        emit("check")
        assessment = evaluate(*args, **kwargs)
        emit("verdict", assessment=assessment)
        return assessment

    def generate_grounded_answer(*args, **kwargs):
        emit("writing")
        return generate(*args, **kwargs)

    active.retrieve_hybrid = retrieve_hybrid
    active.extract_required_aspects = extract_required_aspects
    active.evaluate_evidence = evaluate_evidence
    pipeline.generate_grounded_answer = generate_grounded_answer