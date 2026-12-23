"""
Active RAG codebase assistant: Streamlit interface.

    streamlit run app/streamlit_app.py

Set ACTIVE_RAG_DEMO=1 to browse the interface with saved results.
No index, model or API key is needed in that mode.
"""

import html
import json
import os
import subprocess
import sys
import time
from pathlib import Path

import streamlit as st

APP_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = APP_DIR.parent
sys.path[:0] = [str(PROJECT_ROOT), str(APP_DIR)]

import progress_tap  # noqa: E402
import ui_helpers as ui  # noqa: E402
import ui_style  # noqa: E402

DEMO = os.getenv("ACTIVE_RAG_DEMO") == "1"
REPOSITORY = "psf/requests"

EXAMPLES = [
    "How are redirect responses processed, and how is the history recorded?",
    "Where is the Basic authorization header built?",
    "How do cookies get from a session into a request and back?",
    "What stops the library from redirecting forever?",
]

DEMO_EXAMPLES = [
    "How does a session choose the adapter for a URL, and where are the default adapters set up?",
    "How does Requests implement HTTP/2 multiplexing?",
    "Simulate error: show the rate limit message",
]

st.set_page_config(page_title="Codebase assistant", layout="wide")
ui_style.inject(st)


# ----------------------------------------------------------------------
# Resources
# ----------------------------------------------------------------------

@st.cache_resource(show_spinner="Loading the index and search models...")
def get_resources():
    from src.active import load_retrieval_resources

    return load_retrieval_resources(PROJECT_ROOT)


@st.cache_data(show_spinner=False)
def repository_commit() -> str:
    try:
        return subprocess.run(
            ["git", "-C", str(PROJECT_ROOT / "data" / "requests"),
             "rev-parse", "--short", "HEAD"],
            capture_output=True, text=True, check=True,
        ).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return "unknown"


def load_demo() -> dict:
    return json.loads((APP_DIR / "demo_data.json").read_text(encoding="utf-8"))


if DEMO:
    resources, chunk_count = None, 1140
    model_name, provider_name = "none (saved results)", "demo"
    commit = "3c7baaa"
else:
    try:
        resources = get_resources()
    except Exception as error:
        st.markdown('<h1 class="page-title">Index not found</h1>', unsafe_allow_html=True)
        st.markdown(
            f'<p class="page-lede">The app could not load the index: {error}<br>'
            "Run scripts/index_repository.py first, then restart the app.</p>",
            unsafe_allow_html=True,
        )
        st.stop()

    import src.llm_client as llm_client
    from src.pipeline import ask_question

    progress_tap.install()
    chunk_count = resources["collection"].count()
    model_name = llm_client.get_active_model() or "not set"
    provider_name = llm_client.get_provider()
    commit = repository_commit()


def demo_ask(query: str, **_):
    """Replays a saved result with the same progress events as the real run."""
    if "simulate error" in query.lower():
        error = RuntimeError("429 Too Many Requests: rate limit reached")
        error.status_code = 429
        raise error

    data = load_demo()
    wants_none = "http/2" in query.lower() or "http2" in query.lower()
    result = dict(data["insufficient" if wants_none else "success"])

    attempts = result["retrieval"]["retrieval_attempts"]
    progress_tap.emit("aspects_start")
    time.sleep(0.5)
    progress_tap.emit("aspects", aspects=result["retrieval"]["required_aspects"])

    for attempt in attempts:
        progress_tap.emit("search", query=attempt["search_query"])
        time.sleep(0.5)
        progress_tap.emit("found", count=attempt["retrieved_count"], ids=[])
        progress_tap.emit("check")
        time.sleep(0.5)
        progress_tap.emit("verdict", assessment=attempt["llm_assessment"])

    if result["status"] == "success":
        progress_tap.emit("writing")
        time.sleep(0.6)

    return result


if DEMO:
    ask_question = demo_ask


# ----------------------------------------------------------------------
# Session state
# ----------------------------------------------------------------------

state = st.session_state
state.setdefault("history", [])
state.setdefault("viewing", None)
state.setdefault("run_request", None)
state.setdefault("next_id", 1)
state.setdefault("question_text", "")


def queue_question(question: str) -> None:
    state.question_text = question
    state.run_request = question


def view_entry(entry_id: int) -> None:
    state.viewing = entry_id


def clear_history() -> None:
    state.history, state.viewing = [], None


# ----------------------------------------------------------------------
# Sidebar
# ----------------------------------------------------------------------

with st.sidebar:
    st.markdown(
        '<div class="side-title first">Repository</div>'
        f'<div class="side-main">{REPOSITORY}</div>'
        f'<div class="side-line">Commit <code>{commit}</code></div>'
        f'<div class="side-line">{chunk_count:,} indexed chunks</div>'
        '<div class="side-title">Model</div>'
        f'<div class="side-main">{model_name}</div>'
        f'<div class="side-line">Provider: {provider_name}</div>'
        '<div class="side-title">Search</div>',
        unsafe_allow_html=True,
    )
    top_k = st.slider(
        "Chunks per search", 3, 20, 10,
        help="How many pieces of code each search returns.",
    )
    max_retries = st.slider(
        "Extra searches allowed", 0, 2, 2,
        help="How many times the assistant may search again when the "
             "evidence falls short.",
    )

    st.markdown('<div class="side-title">Recent questions</div>', unsafe_allow_html=True)
    history_slot = st.container(key="history")  # filled after a question runs

    if DEMO:
        st.markdown(
            '<div class="side-title">Demo mode</div>'
            '<div class="side-line">Showing saved results. No model is called.</div>',
            unsafe_allow_html=True,
        )


# ----------------------------------------------------------------------
# Header and question form
# ----------------------------------------------------------------------

st.markdown(
    '<h1 class="page-title">Ask the codebase</h1>'
    '<p class="page-lede">Answers come from the indexed source and cite the '
    "lines they rely on. When the evidence falls short, the assistant says so "
    "instead of guessing.</p>",
    unsafe_allow_html=True,
)

with st.form("ask_form", border=False):
    typed = st.text_area(
        "Question", key="question_text", height=104,
        label_visibility="collapsed",
        placeholder="For example: how does a session choose which adapter to use for a URL?",
    )
    submitted = st.form_submit_button("Ask", type="primary")

if submitted and typed.strip():
    state.run_request = typed.strip()


# ----------------------------------------------------------------------
# Running a question
# ----------------------------------------------------------------------

def make_listener(status, tracker: dict):
    """Turns pipeline events into short lines in the status panel."""

    def listener(event: str, **info):
        if event == "aspects_start":
            status.write("Reading the question and listing what the answer must cover.")
        elif event == "aspects":
            names = "; ".join(a["aspect"] for a in info["aspects"])
            status.write(f"The answer needs: {names}.")
        elif event == "search":
            tracker["searches"] += 1
            status.write(f"Search {tracker['searches']}: `{info['query']}`")
        elif event == "found":
            tracker["seen"].update(info["ids"])
            extra = f", {len(tracker['seen'])} distinct so far" if tracker["seen"] else ""
            status.write(f"Found {info['count']} chunks{extra}.")
        elif event == "check":
            status.write("Checking the evidence against those requirements.")
        elif event == "verdict":
            assessment = info["assessment"]
            if assessment["is_sufficient"]:
                status.write("The evidence covers every requirement.")
            else:
                missing = (assessment.get("missing_information") or ["something"])[0]
                status.write(f"Still missing: {missing}")
        elif event == "writing":
            status.write("Writing the answer from the evidence.")

    return listener


def run_question(question: str, slot) -> dict:
    started = time.time()
    entry = {
        "id": state.next_id, "question": question, "result": None,
        "error": None, "seconds": 0.0,
    }
    state.next_id += 1

    with slot:
        status = st.status("Working on it", expanded=True)

    progress_tap.listener = make_listener(status, {"searches": 0, "seen": set()})

    try:
        entry["result"] = ask_question(
            query=question, resources=resources,
            top_k=top_k, max_retries=max_retries,
        )
        entry["seconds"] = time.time() - started
        status.update(label=f"Finished in {entry['seconds']:.1f} s",
                      state="complete", expanded=False)
    except Exception as error:
        entry["seconds"] = time.time() - started
        entry["error"] = {
            **ui.explain_error(error),
            "details": f"{type(error).__name__}: {error}",
        }
        status.update(label="Stopped", state="error", expanded=False)
    finally:
        progress_tap.listener = None

    return entry


status_slot = st.container()

if state.run_request:
    question = state.run_request
    state.run_request = None
    entry = run_question(question, status_slot)
    state.history.insert(0, entry)
    state.viewing = entry["id"]


# ----------------------------------------------------------------------
# Showing a result
# ----------------------------------------------------------------------

def show_sources(evidence: list[dict], cited: set[str]) -> None:
    groups = (
        ("Cited in the answer", [e for e in evidence if ui.location_of(e) in cited]),
        ("Also retrieved", [e for e in evidence if ui.location_of(e) not in cited]),
    )

    for title, items in groups:
        if not items:
            continue
        st.markdown(f'<div class="src-group">{title}</div>', unsafe_allow_html=True)

        for item in items:
            name = ui.symbol_of(item).replace("_", "\\_")
            label = f"**{name}**  `{ui.location_of(item)}`"
            with st.expander(label):
                st.code(ui.strip_header(item["document"]), language=ui.language_of(item))


def show_evidence_tabs(retrieval: dict, cited: set[str]) -> None:
    evidence = retrieval["answer_evidence"]
    rows = ui.coverage_rows(retrieval["final_assessment"], evidence)

    with st.container(key="evidence"):
        sources_tab, reqs_tab, steps_tab = st.tabs([
            f"Sources ({len(evidence)})",
            f"Requirements ({len(rows)})",
            f"Search steps ({retrieval['total_attempts']})",
        ])

        with sources_tab:
            show_sources(evidence, cited)
        with reqs_tab:
            st.markdown(ui.coverage_html(rows), unsafe_allow_html=True)
        with steps_tab:
            st.markdown(ui.trace_html(retrieval["retrieval_attempts"]),
                        unsafe_allow_html=True)


def show_error(entry: dict) -> None:
    error = entry["error"]

    with st.container(key="notice"):
        st.markdown(
            f'<div class="notice-title">{error["title"]}</div>'
            f'<div class="notice-body">{error["advice"]}</div>',
            unsafe_allow_html=True,
        )
        if error["retry"]:
            st.button("Ask again", key=f"retry_{entry['id']}",
                      on_click=queue_question, args=(entry["question"],))
        with st.expander("Technical details"):
            st.code(error["details"], language="text")


def show_result(entry: dict) -> None:
    if entry["error"]:
        show_error(entry)
        return

    result = entry["result"]
    retrieval = result["retrieval"]
    evidence = retrieval["answer_evidence"]

    if result["status"] == "success":
        cited = ui.cited_locations(result["answer"])
        searches = retrieval["total_attempts"]
        meta = (
            f"Answered from {len(cited) or len(evidence)} sources after "
            f"{searches} search{'es' if searches != 1 else ''}, "
            f"in {entry['seconds']:.1f} seconds."
        )

        with st.container(key="answer"):
            st.markdown(f'<p class="answer-meta">{meta}</p>', unsafe_allow_html=True)
            st.markdown(ui.render_citations(result["answer"], evidence),
                        unsafe_allow_html=True)
            st.download_button(
                "Save as Markdown", data=ui.markdown_export(entry),
                file_name="answer.md", mime="text/markdown",
                key=f"save_{entry['id']}",
            )
    else:
        assessment = retrieval["final_assessment"]
        cited = set()
        missing = "".join(
            f"<li>{html.escape(m)}</li>"
            for m in assessment.get("missing_information", [])
        )
        reason = html.escape(assessment["reason"])

        with st.container(key="notice"):
            st.markdown(
                '<div class="notice-title">Not enough evidence to answer</div>'
                f'<div class="notice-body">{reason}'
                f"<ul>{missing}</ul>"
                "Try naming a function or class, or raise &quot;Extra searches "
                "allowed&quot; in the sidebar.</div>",
                unsafe_allow_html=True,
            )

    show_evidence_tabs(retrieval, cited)


def show_history() -> None:
    with history_slot:
        if not state.history:
            st.markdown('<div class="side-line">Nothing asked yet.</div>',
                        unsafe_allow_html=True)
        for entry in state.history[:12]:
            label = entry["question"]
            label = label if len(label) <= 52 else label[:50].rstrip() + "..."
            if entry["result"] is None:
                label += " (failed)"
            elif entry["result"]["status"] != "success":
                label += " (no answer)"
            st.button(label, key=f"history_{entry['id']}",
                      on_click=view_entry, args=(entry["id"],))

        if state.history:
            st.button("Clear history", key="clear", on_click=clear_history)


show_history()
current = next((e for e in state.history if e["id"] == state.viewing), None)

if current:
    show_result(current)
else:
    with st.container(key="examples"):
        st.markdown('<p class="hint">Not sure where to start? Try one of these.</p>',
                    unsafe_allow_html=True)
        for number, example in enumerate(DEMO_EXAMPLES if DEMO else EXAMPLES):
            st.button(example, key=f"example_{number}",
                      on_click=queue_question, args=(example,))