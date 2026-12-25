# Active RAG Codebase Assistant

Ask a question about a Python repository in plain English and get an answer that cites the exact files and lines it came from. If the assistant can't find enough evidence, it searches again. If that still isn't enough, it says so instead of guessing.

![The interface: an answer on the left, and the source code it cites on the right](docs/images/screenshot.png)

On 20 test questions about the [Requests](https://github.com/psf/requests) library, each asked twice, the active loop found **91%** of the code needed to answer. A single search returning just as many results found 75%. See [Results](#results) for how this was measured.

## How it works

Most RAG systems search once and answer with whatever comes back. This one checks its evidence first.

```mermaid
flowchart TD
    Q["Question"] --> R["List what the answer must cover"]
    R --> S["Search the code"]
    S --> C{"Is everything covered?"}
    C -- "Yes" --> A["Write an answer with citations"]
    C -- "No, searches left" --> N["Write a new query for what is missing"]
    N --> S
    C -- "No, out of searches" --> X["Say what is missing"]
```

1. **Index.** Python files are split by function, method and class. Documentation is split by heading, and configuration files by section.
2. **List the requirements.** The model turns the question into a short checklist, which stays the same for every search.
3. **Search.** Three searches are combined: meaning (MiniLM embeddings in ChromaDB), keywords (BM25) and exact symbol names such as `Session.send`.
4. **Check the evidence.** The model marks each requirement as covered, partly covered or missing. An optional check also looks for functions that the evidence calls but doesn't show.
5. **Search again if needed.** The new query targets what is missing, and new results are added to the earlier ones. There are at most three searches per question.
6. **Answer.** The model may only use the evidence it was given. Its citations are checked and turned into file paths and line numbers.

## Run it

You need Python (developed on 3.12) and Git. From the project folder:

```bash
python -m venv .venv
source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

### Try the demo

The demo replays saved answers, so it needs no API key:

```bash
python web/server.py --demo
```

Open http://127.0.0.1:5000 and pick one of the example questions.

### Ask your own questions

1. Create a file called `.env` in the project folder, with a [Gemini API key](https://aistudio.google.com/apikey):

   ```ini
   LLM_PROVIDER=gemini
   GEMINI_API_KEY=your-key-here
   GEMINI_MODEL=gemini-3.5-flash-lite
   UNSEEN_DEPENDENCY_CHECK=on
   ```

2. Start the server and open http://127.0.0.1:5000:

   ```bash
   python web/server.py
   ```

3. Choose **File > Open Repository…** and paste a link to a public GitHub repository. The first time, it is downloaded and indexed on your computer, which can take a few minutes.

The index stays on your computer, but your question and the code found for it are sent to the model provider.

`UNSEEN_DEPENDENCY_CHECK` is the optional check from step 4 above. It is off unless you set it, and the results below were measured with it on.

<details>
<summary>Use Groq or Ollama instead of Gemini</summary>

Groq:

```ini
LLM_PROVIDER=groq
GROQ_API_KEY=your-key-here
GROQ_MODEL=openai/gpt-oss-20b
```

Ollama, which runs the model on your own computer:

```ini
LLM_PROVIDER=ollama
OLLAMA_MODEL=llama3.1:8b
```

With these two, long pieces of code are shortened to fit smaller limits. The results below apply only to Gemini.

</details>

## Results

The final test used 20 new questions about Requests, kept out of development. Each was asked twice, giving 40 runs with `gemini-3.5-flash-lite`. Of the 20, 17 can be answered from the repository and 3 can't.

**Finding the right code.** Recall is the share of the expected code that was found, averaged over the answerable questions.

| Question type | First search | One search, same number of results | Active loop |
|---|---|---|---|
| **All answerable** | 72% | 75% | **91%** |
| Exact symbol | 100% | 100% | 100% |
| Documentation and configuration | 100% | 100% | 100% |
| Natural language | 75% | 75% | 100% |
| Vague | 67% | 67% | 67% |
| Multi-step | 31% | 46% | 86% |

The middle column is the fair comparison: it shows that the loop does more than just return extra results.

**Answering.**

| Outcome | Runs |
|---|---|
| Answerable: fully correct | 27 of 34 |
| Answerable: partly correct | 3 of 34 |
| Answerable: no answer given | 4 of 34 |
| Unanswerable: correctly refused | 6 of 6 |

No answer was wrong overall, though one of the partly correct answers contains a false statement.

**How far to trust these numbers**

- Claude, an AI model, wrote the questions, the answer key and the grades. This was not an independent review. Every graded answer is in [docs/final_review.md](docs/final_review.md).
- It is a small test on one repository. Results on other codebases may differ.
- The answer key for one question (F13) turned out to be too strict. Correcting it would raise 91% to 93%, but 91% remains the official score.

<details>
<summary>Run the evaluation yourself</summary>

The questions are tied to one version of Requests, so download and index that version before opening Requests in the app:

```bash
git clone https://github.com/psf/requests.git data/requests
git -C data/requests checkout 3c7baaa05ab4aa49cc819ce3a819d260de19c157
python -m scripts.index_repository
```

Then, with the Gemini `.env` from above:

```bash
python eval/run_evaluation.py --dataset eval/benchmark_final.jsonl --repeats 2 --label final
```

Results are written to a new folder in `eval/runs/`. Add `--retrieval-only` to test just the single searches, without an API key. Scores vary a little between runs.

</details>

## Known limitations

- **Multi-step questions are the hardest.** All 6 wrong decisions about whether there was enough evidence came from these. Four accepted incomplete evidence, although two of those were the F13 answer key problem. The other two said "not enough" when everything needed had been found.
- **Vague questions can miss.** If a question shares little wording with the code, the right function may never be found.
- **Python only.** Other languages are not indexed, apart from documentation and configuration files.
- **Public GitHub repositories only.** Private ones can't be opened from a link.
- **Long functions** may be harder to find, because the embedding model reads only the beginning of each piece of code.

## Project layout

| Folder | What it holds |
|---|---|
| `web/` | The interface and its server |
| `src/` | Indexing, search, the active loop and answer writing |
| `eval/` | Test questions and the evaluation script |
| `tests/` | Automated tests. Run them with `python -m pytest` |
| `docs/` | Design decisions, development notes and the graded answers |
| `app/` | The earlier Streamlit interface |

Built with Python, Flask, ChromaDB, Sentence Transformers and Gemini.
