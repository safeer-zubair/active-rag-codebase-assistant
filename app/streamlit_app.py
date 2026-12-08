from pathlib import Path

import streamlit as st

from src.active import load_retrieval_resources
from src.pipeline import ask_question


# --------------------------------------------------
# Application configuration
# --------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parents[1]

st.set_page_config(
    page_title="Active RAG Codebase Assistant",
    page_icon="🔎",
    layout="wide",
)

st.title("🔎 Active RAG Codebase Assistant")
st.caption(
    "Ask questions about a Python codebase and receive "
    "answers grounded in source code."
)


# --------------------------------------------------
# Load resources once and reuse them
# --------------------------------------------------

@st.cache_resource(show_spinner="Loading codebase and retrieval models...")
def get_resources():
    return load_retrieval_resources(PROJECT_ROOT)


try:
    resources = get_resources()
except Exception as error:
    st.error(f"Could not load retrieval resources: {error}")
    st.info(
        "Make sure the repository has been indexed and "
        "the vector database exists."
    )
    st.stop()


# --------------------------------------------------
# Sidebar
# --------------------------------------------------

with st.sidebar:
    st.header("Repository")

    st.write("**Current repository:**")
    st.code("psf/requests")

    st.write("**Retrieval settings**")
    top_k = st.slider("Results per search", 3, 20, 10)
    max_retries = st.slider("Maximum refinement retries", 0, 2, 2)

    st.divider()

    st.caption("Active RAG · Python codebase assistant")


# --------------------------------------------------
# Question interface
# --------------------------------------------------

st.subheader("Ask your codebase")

question = st.text_area(
    "What would you like to understand?",
    placeholder=(
        "Example: Where are HTTP redirects handled "
        "in the Requests library?"
    ),
    height=100,
)

ask_button = st.button(
    "Ask question",
    type="primary",
    disabled=not question.strip(),
)


# --------------------------------------------------
# Run the pipeline
# --------------------------------------------------

if ask_button:
    with st.spinner("Retrieving evidence and generating answer..."):
        try:
            result = ask_question(
                query=question,
                resources=resources,
                top_k=top_k,
                max_retries=max_retries,
            )

        except Exception as error:
            st.error(f"An error occurred: {error}")
            st.stop()

    st.divider()

    if result["status"] == "success":

        st.success("Answer generated with sufficient evidence.")

        st.markdown(result["answer"])

        st.caption(
            f"{result['citation_count']} citations used"
        )

    else:
        st.warning(
            "I couldn't find sufficient evidence to answer "
            "this question reliably."
        )

        assessment = result["retrieval"]["final_assessment"]

        st.write(assessment["reason"])

        if assessment["missing_information"]:
            st.write("**Missing information:**")
            for item in assessment["missing_information"]:
                st.write(f"- {item}")

    # --------------------------------------------------
    # Retrieval diagnostics
    # --------------------------------------------------

    retrieval = result["retrieval"]

    with st.expander("🔍 Retrieval diagnostics"):
        st.metric(
            "Retrieval attempts",
            retrieval["total_attempts"],
        )

        st.write("**Retrieval history**")

        for attempt in retrieval["retrieval_attempts"]:
            st.markdown(
                f"**Attempt {attempt['attempt']}**"
            )

            st.code(attempt["search_query"])

            st.write(
                f"Retrieved: {attempt['retrieved_count']} chunks"
            )

            st.write(
                f"Unique evidence: {attempt['total_unique_evidence']} chunks"
            )

            st.write(
                "**LLM assessment:** "
                + attempt["llm_assessment"]["reason"]
            )

            st.divider()

    # --------------------------------------------------
    # Retrieved evidence
    # --------------------------------------------------

    with st.expander("📚 Retrieved source-code evidence"):
        for index, item in enumerate(
            retrieval["answer_evidence"],
            start=1,
        ):
            metadata = item["metadata"]

            symbol = (
                metadata.get("qualified_name")
                or metadata.get("symbol_name")
                or "__module__"
            )

            st.markdown(
                f"**{index}. {symbol}**"
            )

            st.caption(
                f"{metadata['file_path']}:"
                f"{metadata['start_line']}-"
                f"{metadata['end_line']}"
            )

            st.code(
                item["document"],
                language="python",
            )

            st.divider()