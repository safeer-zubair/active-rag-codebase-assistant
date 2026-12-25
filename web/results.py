"""
Turns what the pipeline returns into what the page shows.
Nothing here needs a model, an index or a browser.
"""

import html
import re
from pathlib import Path

from markdown_it import MarkdownIt

CITATION = re.compile(r"\[([\w./\-]+\.\w+:\d+-\d+)\]")
HEADER_PREFIXES = ("Symbol: ", "Section hierarchy: ", "Section: ")

COVERAGE_LABELS = {
    "covered": "Covered",
    "partially_covered": "Partly covered",
    "missing": "Not found",
}

# This preset escapes any HTML in the answer. Images are off as well, so an
# answer can never make the page load something from the internet.
markdown = MarkdownIt("js-default").disable("image")


# ----------------------------------------------------------------------
# Sources
# ----------------------------------------------------------------------

def symbol_of(item: dict) -> str:
    """The function or class name, or the file name when there is none."""
    metadata = item["metadata"]
    name = metadata.get("qualified_name") or metadata.get("symbol_name")

    if not name or name == "__module__":
        return Path(metadata["file_path"]).name

    return name


def location_of(item: dict) -> str:
    metadata = item["metadata"]
    return f"{metadata['file_path']}:{metadata['start_line']}-{metadata['end_line']}"


def strip_header(document: str) -> str:
    """Remove the context lines that were added in front of indexed code."""
    lines = document.split("\n")

    while lines and lines[0].startswith(HEADER_PREFIXES):
        lines.pop(0)

    return "\n".join(lines)


def list_sources(evidence: list[dict], answer: str) -> list[dict]:
    """
    The evidence, cited sources first. Each source keeps the number it had
    in the search, because the model's explanations refer to those numbers.
    """
    cited = set(CITATION.findall(answer))

    sources = [
        {
            "number": number,
            "name": symbol_of(item),
            "location": location_of(item),
            "code": strip_header(item["document"]),
            "cited": location_of(item) in cited,
        }
        for number, item in enumerate(evidence, start=1)
    ]
    return sorted(sources, key=lambda source: not source["cited"])


# ----------------------------------------------------------------------
# Answer
# ----------------------------------------------------------------------

def render_answer(answer: str, sources: list[dict]) -> str:
    """Markdown to HTML, with [path:start-end] turned into numbered buttons."""
    by_location = {source["location"]: source for source in sources}
    by_number = {source["number"]: source for source in sources}
    lines = []

    for line in answer.split("\n"):
        shown = set()

        def mark(match):
            source = by_location.get(match[1])
            if source is None:
                return match[0]
            if source["number"] in shown:
                return ""  # cite each source once per line
            shown.add(source["number"])
            # Placeholder characters that Markdown leaves alone.
            return f"\ue000{source['number']}\ue001"

        line = CITATION.sub(mark, line)
        lines.append(re.sub(r"(?<=\S) +(?=[.,;:](?:\s|$))", "", line))

    def button(match):
        source = by_number[int(match[1])]
        title = html.escape(f"{source['name']}, {source['location']}", quote=True)
        return (
            f'<button class="cite" data-action="show-source" '
            f'data-number="{match[1]}" title="{title}">{match[1]}</button>'
        )

    page = markdown.render("\n".join(lines))
    return re.sub("\ue000(\\d+)\ue001", button, page)


def markdown_export(question: str, answer: str, sources: list[dict]) -> str:
    """A saveable record of the question, the answer and its sources."""
    lines = [f"# {question}", "", answer, "", "## Sources", ""]

    for source in sources:
        mark = "cited" if source["cited"] else "retrieved"
        lines.append(f"- {source['name']} ({source['location']}), {mark}")

    return "\n".join(lines) + "\n"


# ----------------------------------------------------------------------
# Requirements and search steps
# ----------------------------------------------------------------------

def list_requirements(retrieval: dict) -> list[dict]:
    """What the answer had to cover, and which sources support each part."""
    evidence = retrieval["answer_evidence"]
    assessment = retrieval["final_assessment"]

    return [
        {
            "aspect": item["aspect"],
            "coverage": item["coverage"],
            "label": COVERAGE_LABELS.get(item["coverage"], item["coverage"]),
            "explanation": item.get("explanation", ""),
            "sources": [
                symbol_of(evidence[rank - 1])
                for rank in item.get("supporting_evidence_ranks", [])
                if 1 <= rank <= len(evidence)
            ],
        }
        for item in assessment.get("aspect_assessments", [])
    ]


def list_steps(attempts: list[dict]) -> list[dict]:
    """What was searched, what was found, and what was still missing."""
    steps = []

    for attempt in attempts:
        assessment = attempt["llm_assessment"]
        missing = assessment.get("missing_information") or []

        if assessment["is_sufficient"]:
            note = "The evidence was judged sufficient."
        else:
            note = f"Still missing: {missing[0]}" if missing else "Not sufficient yet."

        steps.append({
            "query": attempt["search_query"],
            "found": attempt["retrieved_count"],
            "total": attempt["total_unique_evidence"],
            "sufficient": assessment["is_sufficient"],
            "note": note,
        })

    return steps


# ----------------------------------------------------------------------
# The complete result
# ----------------------------------------------------------------------

def for_page(result: dict, seconds: float) -> dict:
    """Everything the page needs to show one answered question."""
    retrieval = result["retrieval"]
    assessment = retrieval["final_assessment"]
    answer = result["answer"] or ""
    sources = list_sources(retrieval["answer_evidence"], answer)

    return {
        "question": result["question"],
        "answered": result["status"] == "success",
        "answer_html": render_answer(answer, sources),
        "markdown": markdown_export(result["question"], answer, sources),
        "reason": assessment["reason"],
        "missing": assessment.get("missing_information") or [],
        "sources": sources,
        "requirements": list_requirements(retrieval),
        "steps": list_steps(retrieval["retrieval_attempts"]),
        "seconds": round(seconds, 1),
    }


# ----------------------------------------------------------------------
# Errors
# ----------------------------------------------------------------------

def explain_error(error: Exception) -> dict:
    """A plain title and a next step for anything that can go wrong."""
    status = getattr(error, "status_code", None)
    kind = type(error).__name__
    text = str(error).lower()

    if kind == "RepositoryError":
        title, advice = "The repository could not be opened", str(error)

    elif kind == "DemoOnly":
        title, advice = "This is demo mode", str(error)

    elif ".env" in text or ("api_key" in text and "not set" in text):
        title = "The model is not set up"
        advice = "Add the API key and model name to the .env file, then restart the server."

    elif status in (401, 403) or "api key not valid" in text:
        title = "The API key was rejected"
        advice = "Check the key in the .env file, then restart the server."

    elif status == 413 or "request too large" in text or "does not fit" in text:
        title = "The evidence was too large for one request"
        advice = "Lower “Chunks per search” in Search Settings and ask again."

    elif status == 429 or "rate limit" in text:
        provider = "Gemini" if kind == "GeminiError" else "model"
        title = f"The {provider} limit has been reached"
        advice = (
            "Wait a minute and ask again. If it keeps happening, the daily "
            "quota is used up and you need to wait for it to reset."
        )

    elif status in (500, 502, 503, 504) or "timed out" in text:
        title = "The model provider is busy"
        advice = "This usually clears up on its own. Ask again in a moment."

    elif isinstance(error, (ValueError, KeyError)):
        title = "The model’s reply could not be used"
        advice = "This happens now and then. Ask again, or rephrase the question."

    else:
        title = "Something went wrong"
        advice = "Try again. If it keeps happening, the details below show what failed."

    return {"title": title, "advice": advice, "details": f"{kind}: {error}"}
