"""
Live progress for the interface, without changing anything in src/.

The functions the active loop calls are wrapped once, and each wrapper reports
what is happening to whatever is assigned to `listener`.
"""

listener = None  # callable(event, **info), set by the app for each question


def emit(event: str, **info) -> None:
    if listener is not None:
        listener(event, **info)


def install() -> None:
    import src.active as active
    import src.pipeline as pipeline

    if getattr(active, "_progress_tap_installed", False):
        return

    active._progress_tap_installed = True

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