"""
Evaluate single-pass retrieval, the active retrieval loop and answer generation.

Every run writes to its own directory: eval/runs/<timestamp>[_label]/
Nothing in src/ is modified; the pipeline is observed by wrapping functions.

Run from the project root:
    python eval/run_evaluation.py --validate-only
    python eval/run_evaluation.py --retrieval-only --label baseline
    python eval/run_evaluation.py --split dev --label baseline
    python eval/run_evaluation.py --resume eval/runs/<directory>
"""

import argparse
import contextlib
import csv
import hashlib
import json
import os
import re
import shutil
import statistics
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

import src.active as active  # noqa: E402
import src.generate as generate  # noqa: E402
import src.dependency_check as dependency_check  # noqa: E402
import src.llm_client as llm_client  # noqa: E402
import src.llm_evaluator as llm_evaluator  # noqa: E402
from src.hybrid_retreival import (  # noqa: E402
    reciprocal_rank_fusion,
    search_bm25,
    search_exact_symbol,
)
from src.vector_store import search_collection  # noqa: E402

EXPECTED_REPO_COMMIT = "3c7baaa05ab4aa49cc819ce3a819d260de19c157"
KS = (3, 5, 10)
RETRY_WAITS = (20, 40, 60, 90)
MAX_CONSECUTIVE_API_ERRORS = 3


# ----------------------------------------------------------------------
# Dataset and gold matching
# ----------------------------------------------------------------------

def load_jsonl(path: Path) -> list[dict]:
    if not path.exists():
        return []
    with path.open(encoding="utf-8") as file:
        return [json.loads(line) for line in file if line.strip()]


def matches(target: str, document: str, metadata: dict) -> bool:
    """
    A gold target is either
      "path::qualified_name"  (code symbol), or
      "path~~text"            (chunk of that file containing the text).
    """
    if "~~" in target:
        path, text = target.split("~~", 1)
        return metadata["file_path"] == path and text.lower() in document.lower()

    name = metadata.get("qualified_name") or metadata.get("symbol_name")
    return f"{metadata['file_path']}::{name}" == target


def gold_ranks(results: list[dict], gold: list[list[str]]) -> list:
    """First rank at which each gold group is satisfied (None if never)."""
    return [
        next(
            (
                rank
                for rank, item in enumerate(results, start=1)
                if any(
                    matches(t, item["document"], item["metadata"])
                    for t in group
                )
            ),
            None,
        )
        for group in gold
    ]


def recall(ranks: list, k: int | None = None) -> float:
    found = [r for r in ranks if r is not None and (k is None or r <= k)]
    return len(found) / len(ranks)


def validate_dataset(questions: list[dict], records: dict) -> list[str]:
    problems = []
    seen = set()

    for q in questions:
        if q["id"] in seen:
            problems.append(f"{q['id']}: duplicate ID")
        seen.add(q["id"])

        if q["answerable"] != bool(q["gold"]):
            problems.append(f"{q['id']}: 'answerable' and 'gold' disagree")

        for group in q["gold"]:
            for target in group:
                if not any(
                    matches(target, doc, meta)
                    for doc, meta in zip(records["documents"], records["metadatas"])
                ):
                    problems.append(f"{q['id']}: no indexed chunk matches {target}")

    return problems


# ----------------------------------------------------------------------
# Run directory and configuration snapshot
# ----------------------------------------------------------------------

def git(directory: Path, *args: str) -> str:
    try:
        return subprocess.run(
            ["git", "-C", str(directory), *args],
            capture_output=True, text=True, encoding="utf-8",
            errors="replace", check=True,
        ).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return "unknown"


def create_run_directory(label: str | None) -> Path:
    name = datetime.now().strftime("%Y%m%d-%H%M%S")
    if label:
        name += "_" + re.sub(r"[^A-Za-z0-9_-]+", "-", label)

    base = PROJECT_ROOT / "eval" / "runs"
    run_dir, suffix = base / name, 2

    while run_dir.exists():
        run_dir, suffix = base / f"{name}-{suffix}", suffix + 1

    (run_dir / "logs").mkdir(parents=True)
    return run_dir


def write_json(path: Path, data) -> None:
    path.write_text(json.dumps(data, indent=2, default=str), encoding="utf-8")


def write_csv(path: Path, rows: list[dict]) -> None:
    if not rows:
        return
    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


# ----------------------------------------------------------------------
# Instrumentation
# ----------------------------------------------------------------------

class Recorder:
    """Wraps pipeline functions to capture what happens inside the loop."""

    def __init__(self):
        self.original_retrieve = active.retrieve_hybrid
        self.reset()

        active.retrieve_hybrid = self._retrieve
        active.extract_required_aspects = self._capture_aspects(
            active.extract_required_aspects
        )
        active.evaluate_evidence = self._capture_assessment(
            active.evaluate_evidence
        )
        llm_evaluator.generate_structured_response = self._with_retry(
            llm_evaluator.generate_structured_response
        )
        generate.generate_response = self._with_retry(
            generate.generate_response
        )

    def reset(self):
        self.retrievals = []
        self.aspects = []
        self.assessments = []
        self.reports = []
        self.llm_calls = 0
        self.waited = 0
        self.raw_answer = None

    def _retrieve(self, *args, **kwargs):
        results = self.original_retrieve(*args, **kwargs)
        self.retrievals.append((kwargs.get("query"), results))
        return results

    def _capture_aspects(self, function):
        def wrapper(*args, **kwargs):
            self.aspects = function(*args, **kwargs)
            return self.aspects
        return wrapper

    def _capture_assessment(self, function):
        def wrapper(*args, **kwargs):
            assessment = function(*args, **kwargs)
            self.assessments.append(assessment)
            self.reports.append(dict(dependency_check.last_report))
            return assessment
        return wrapper

    def _with_retry(self, function):
        """Back off on rate limits and temporary server failures only."""
        def wrapper(*args, **kwargs):
            for wait in (*RETRY_WAITS, None):
                try:
                    self.llm_calls += 1
                    response = function(*args, **kwargs)
                    if isinstance(response, str):
                        self.raw_answer = response
                    return response
                except Exception as error:
                    status = getattr(error, "status_code", None)
                    temporary = (
                        status in (429, 500, 502, 503)
                        or type(error).__name__ in (
                            "APIConnectionError", "APITimeoutError"
                        )
                    )
                    if not temporary or wait is None:
                        raise
                    print(f"  API busy ({status}); waiting {wait}s", file=sys.stderr)
                    time.sleep(wait)
                    self.waited += wait
        return wrapper


def error_status(error: Exception) -> str:
    """Separate infrastructure failures from bad model output."""
    status = getattr(error, "status_code", None)
    module = type(error).__module__

    if status == 413:
        return "request_too_large"
    if status == 400 or isinstance(error, (ValueError, KeyError, TypeError)):
        return "model_output_error"
    if module.startswith(("groq", "httpx")) or isinstance(
        error, llm_client.ProviderError
    ):
        return "api_error"
    return "pipeline_error"


# ----------------------------------------------------------------------
# Single-pass retrieval
# ----------------------------------------------------------------------

def evaluate_retrieval(question, resources, recorder, top_k) -> list[dict]:
    query = question["question"]
    model, collection = resources["model"], resources["collection"]
    bm25_index = resources["bm25_index"]

    embedding = model.encode(
        [query], convert_to_numpy=True, normalize_embeddings=True
    )
    raw = search_collection(collection, embedding, top_k=top_k)
    vector = [
        {"chunk_id": i, "document": d, "metadata": m}
        for i, d, m in zip(raw["ids"][0], raw["documents"][0], raw["metadatas"][0])
    ]
    bm25 = search_bm25(bm25_index, query, top_k=top_k)
    exact = search_exact_symbol(bm25_index, query, top_k=top_k)

    methods = {
        "vector": lambda: vector,
        "bm25": lambda: bm25,
        # Exactly what active.py does today.
        "current": lambda: recorder.original_retrieve(
            query=query, model=model, collection=collection,
            bm25_index=bm25_index, top_k=top_k,
        ),
        # Reference: RRF with exact-symbol matching at weight 3.
        "rrf_exact": lambda: reciprocal_rank_fusion(
            vector, bm25, exact_results=exact, exact_weight=3.0
        )[:top_k],
    }

    rows = []
    for name, search in methods.items():
        started = time.perf_counter()
        results = search()
        seconds = time.perf_counter() - started
        ranks = gold_ranks(results, question["gold"])
        best = min((r for r in ranks if r is not None), default=None)

        rows.append({
            "id": question["id"],
            "category": question["category"],
            "split": question["split"],
            "method": name,
            **{f"recall@{k}": recall(ranks, k) for k in KS if k <= top_k},
            "mrr": 1 / best if best else 0.0,
            "rank@1": float(best == 1),
            "gold_ranks": json.dumps(ranks),
            "seconds": round(seconds, 4),
        })
    return rows


# ----------------------------------------------------------------------
# Active loop and answer generation
# ----------------------------------------------------------------------

def evaluate_answer(question, result, recorder) -> dict:
    evidence = result["answer_evidence"]
    try:
        output = generate.generate_grounded_answer(
            original_query=question["question"],
            evidence=evidence,
            assessment=result["final_assessment"],
        )
    except Exception as error:
        return {
            "status": error_status(error),
            "error": f"{type(error).__name__}: {error}",
            "text": recorder.raw_answer,
        }

    text = output["answer"]
    cited = [
        item for item in evidence
        if "[{file_path}:{start_line}-{end_line}]".format(**item["metadata"]) in text
    ]
    return {
        "status": "ok",
        "text": text,
        "cited_recall": (
            recall(gold_ranks(cited, question["gold"]))
            if question["gold"] else None
        ),
        "unresolved_markers": re.findall(r"\[E\d+[^\]]*\]|【[^】]*】", text),
    }


def evaluate_active(question, resources, recorder, args, log_path) -> dict:
    recorder.reset()
    gold = question["gold"]
    result, answer = None, None
    status, error_text = "ok", None
    started = time.perf_counter()

    with log_path.open("w", encoding="utf-8") as log, contextlib.redirect_stdout(log):
        try:
            result = active.active_retrieve(
                original_query=question["question"],
                resources=resources,
                top_k=args.top_k,
                max_retries=args.max_retries,
            )
        except Exception as error:
            status = error_status(error)
            error_text = f"{type(error).__name__}: {error}"

        if result and result["is_sufficient"] and not args.no_answers:
            answer = evaluate_answer(question, result, recorder)

    seconds = time.perf_counter() - started - recorder.waited

    # Rebuilt from captured calls, so it survives a mid-loop failure.
    collected, attempts = {}, []
    for number, (query, results) in enumerate(recorder.retrievals, start=1):
        for item in results:
            collected.setdefault(item["chunk_id"], item)

        attempts.append({
            "attempt": number,
            "query": query,
            "chunk_ids": [item["chunk_id"] for item in results],
            "recall": (
                recall(gold_ranks(list(collected.values()), gold))
                if gold else None
            ),
            "assessment": (
                recorder.assessments[number - 1]
                if number <= len(recorder.assessments) else None
            ),
            "dependency_report": (
                recorder.reports[number - 1]
                if number <= len(recorder.reports) else None
            ),
        })

    evidence = list(collected.values())

    # Control: one search with the original query and the same evidence budget.
    same_budget = None
    if gold and evidence:
        with contextlib.redirect_stdout(open(os.devnull, "w", encoding="utf-8")):
            single = recorder.original_retrieve(
                query=question["question"],
                model=resources["model"],
                collection=resources["collection"],
                bm25_index=resources["bm25_index"],
                top_k=len(evidence),
            )
        same_budget = recall(gold_ranks(single, gold))

    final_recall = attempts[-1]["recall"] if attempts else None
    sufficient = result["is_sufficient"] if result else None
    verdict = None

    if status == "ok":
        complete = bool(gold) and final_recall == 1.0
        if sufficient:
            verdict = "true_sufficient" if complete else "false_sufficient"
        else:
            verdict = "false_insufficient" if complete else "true_insufficient"

    return {
        "status": status,
        "error": error_text,
        "is_sufficient": sufficient,
        "verdict": verdict,
        "aspects": recorder.aspects,
        "attempts": attempts,
        "first_recall": attempts[0]["recall"] if attempts else None,
        "final_recall": final_recall,
        "same_budget_recall": same_budget,
        "evidence_count": len(evidence),
        "evidence_chars": sum(len(item["document"]) for item in evidence),
        "llm_calls": recorder.llm_calls,
        "seconds": round(seconds, 2),
        "answer": answer,
    }


# ----------------------------------------------------------------------
# Reporting
# ----------------------------------------------------------------------

def mean(values) -> float | None:
    values = [v for v in values if v is not None]
    return round(statistics.mean(values), 4) if values else None


def counts(values) -> dict:
    values = list(values)
    return {v: values.count(v) for v in sorted(set(values))}


def markdown_table(rows: list[dict]) -> str:
    if not rows:
        return "_No data._\n"
    headers = list(rows[0])
    lines = [
        "| " + " | ".join(headers) + " |",
        "|" + "---|" * len(headers),
    ]
    lines += [
        "| " + " | ".join(str(row[h]) for h in headers) + " |" for row in rows
    ]
    return "\n".join(lines) + "\n"


def summarize_retrieval(rows: list[dict]) -> list[dict]:
    groups = {}
    for row in rows:
        for scope in ("ALL", f"split:{row['split']}", row["category"]):
            groups.setdefault((scope, row["method"]), []).append(row)

    metrics = [m for m in rows[0] if m.startswith("recall@")] + ["mrr", "rank@1"]
    return [
        {
            "scope": scope,
            "method": method,
            "n": len(group),
            **{m: mean(r[m] for r in group) for m in metrics},
        }
        for (scope, method), group in sorted(groups.items())
    ]


def summarize_active(records: list[dict]) -> list[dict]:
    scopes = (
        ["ALL"]
        + [f"split:{s}" for s in sorted({r["split"] for r in records})]
        + sorted({r["category"] for r in records})
    )
    summary = []

    for category in scopes:
        group = [
            r for r in records
            if category in ("ALL", r["category"], f"split:{r['split']}")
        ]
        ok = [r for r in group if r["status"] == "ok"]
        verdicts = [r["verdict"] for r in ok]
        summary.append({
            "category": category,
            "runs": len(group),
            "failed": len(group) - len(ok),
            "first_recall": mean(r["first_recall"] for r in ok),
            "final_recall": mean(r["final_recall"] for r in ok),
            "same_budget_recall": mean(r["same_budget_recall"] for r in ok),
            "true_suff": verdicts.count("true_sufficient"),
            "false_suff": verdicts.count("false_sufficient"),
            "true_insuff": verdicts.count("true_insufficient"),
            "false_insuff": verdicts.count("false_insufficient"),
            "attempts": mean(len(r["attempts"]) for r in ok),
            "evidence": mean(r["evidence_count"] for r in ok),
            "llm_calls": mean(r["llm_calls"] for r in ok),
            "seconds": mean(r["seconds"] for r in ok),
        })
    return summary


def write_reports(run_dir: Path, retrieval: list[dict], records: list[dict]):
    report = [f"# Evaluation run: {run_dir.name}\n"]

    if retrieval:
        summary = summarize_retrieval(retrieval)
        write_csv(run_dir / "retrieval_results.csv", retrieval)
        write_csv(run_dir / "retrieval_summary.csv", summary)
        report += [
            "## Single-pass retrieval (answerable questions)\n",
            markdown_table(summary),
        ]

    if records:
        summary = summarize_active(records)
        write_csv(run_dir / "active_summary.csv", summary)
        write_csv(run_dir / "active_results.csv", [
            {
                **{k: r[k] for k in (
                    "id", "repeat", "category", "split", "status", "verdict",
                    "first_recall", "final_recall", "same_budget_recall",
                    "evidence_count", "evidence_chars", "llm_calls", "seconds",
                )},
                "attempts": len(r["attempts"]),
                "aspects": len(r["aspects"]),
                "answer_status": (r["answer"] or {}).get("status"),
                "error": r["error"],
            }
            for r in records
        ])

        answers = [r["answer"] for r in records if r["answer"]]
        report += [
            "## Active retrieval loop\n",
            markdown_table(summary),
            "`first_recall` is after attempt 1, `final_recall` after the loop. "
            "`same_budget_recall` is ONE search returning as many chunks as the "
            "loop collected; the loop only adds value where it beats this.\n",
            "Sufficiency verdicts are judged against the gold list, so check "
            "them by hand before drawing conclusions.\n",
            "## Run and answer status\n",
            f"- Runs: {counts(r['status'] for r in records)}",
            f"- Answers: {counts(a['status'] for a in answers)}",
            f"- Mean cited recall: {mean(a.get('cited_recall') for a in answers)}",
            "- Answers with unresolved citation markers: "
            f"{sum(bool(a.get('unresolved_markers')) for a in answers)}\n",
        ]

        by_id = {}
        for r in records:
            by_id.setdefault(r["id"], []).append(r)

        unstable = [
            {
                "id": i,
                "aspect_counts": [len(r["aspects"]) for r in group],
                "sufficient": [r["is_sufficient"] for r in group],
            }
            for i, group in by_id.items()
            if len({(len(r["aspects"]), r["is_sufficient"]) for r in group}) > 1
        ]
        if any(len(group) > 1 for group in by_id.values()):
            report += ["## Unstable across repeats\n", markdown_table(unstable)]

        problems = [
            {
                "id": r["id"],
                "status": r["status"],
                "verdict": r["verdict"],
                "final_recall": r["final_recall"],
                "error": (r["error"] or "").replace("\n", " ").replace("|", "/")[:120],
            }
            for r in records
            if r["status"] != "ok" or r["verdict"].startswith("false")
            or (r["answerable"] and r["final_recall"] < 1)
        ]
        report += ["## Questions to inspect\n", markdown_table(problems)]

        review = [f"# Manual review: {run_dir.name}\n"]
        for r in records:
            answer = r["answer"] or {}
            gold = "; ".join(" OR ".join(g) for g in r["gold"]) or "(unanswerable)"
            review += [
                f"## {r['id']} (repeat {r['repeat']})\n",
                f"**Question:** {r['question']}\n",
                f"**Expected evidence:** {gold}\n",
                f"**Verdict:** {r['verdict']} | **Recall:** {r['final_recall']}\n",
                answer.get("text") or f"_No answer. {r['error'] or ''}_",
                "\n- Correct (yes / partly / no):\n"
                "- Every claim supported by its citation:\n- Notes:\n",
            ]
        (run_dir / "review.md").write_text("\n".join(review), encoding="utf-8")

    (run_dir / "report.md").write_text("\n".join(report), encoding="utf-8")


def print_scores(retrieval: list[dict], records: list[dict]) -> None:
    if retrieval:
        print("\n\nRETRIEVAL (single search)")
        for row in summarize_retrieval(retrieval):
            if row["scope"] == "ALL":
                scores = "  ".join(
                    f"{key}={value}" for key, value in row.items()
                    if key.startswith(("recall@", "mrr", "rank@"))
                )
                print(f"{row['method']:<10} {scores}")

    if records:
        keys = (
            "first_recall", "final_recall", "same_budget_recall",
            "true_suff", "false_suff", "true_insuff", "false_insuff",
            "attempts",
        )
        for row in summarize_active(records):
            if row["category"] == "ALL" or row["category"].startswith("split:"):
                print(f"\nACTIVE LOOP: {row['category']} "
                      f"({row['runs']} runs, {row['failed']} failed)")
                for key in keys:
                    print(f"{key:<20} {row[key]}")


# ----------------------------------------------------------------------
# Main
# ----------------------------------------------------------------------

def parse_args():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", default="eval/benchmark_v2.jsonl")
    parser.add_argument("--label", help="suffix for the run directory name")
    parser.add_argument("--split", choices=["all", "dev", "test"], default="all")
    parser.add_argument("--category")
    parser.add_argument("--ids", nargs="+")
    parser.add_argument("--limit", type=int)
    parser.add_argument("--top-k", type=int, default=10)
    parser.add_argument("--max-retries", type=int, default=2, choices=[0, 1, 2])
    parser.add_argument("--repeats", type=int, default=1)
    parser.add_argument("--sleep", type=float, default=0, help="pause between questions")
    parser.add_argument("--retrieval-only", action="store_true", help="no LLM calls")
    parser.add_argument("--no-answers", action="store_true")
    parser.add_argument("--validate-only", action="store_true")
    parser.add_argument("--resume", help="existing run directory to continue")
    return parser.parse_args()


def main():
    args = parse_args()

    if args.resume:
        run_dir = Path(args.resume).resolve()
        saved = json.loads((run_dir / "config.json").read_text(encoding="utf-8"))
        args = argparse.Namespace(**{**saved["args"], "resume": args.resume})
        dataset_path = run_dir / "dataset.jsonl"
    else:
        run_dir = None
        dataset_path = PROJECT_ROOT / args.dataset

    questions = load_jsonl(dataset_path)
    if not questions:
        sys.exit(f"No questions found in {dataset_path}")

    print("Loading retrieval resources...")
    resources = active.load_retrieval_resources(PROJECT_ROOT)
    records_in_db = resources["collection"].get(include=["documents", "metadatas"])

    problems = validate_dataset(questions, records_in_db)
    if problems:
        sys.exit("Dataset validation failed:\n  " + "\n  ".join(problems))
    print(f"Dataset OK: {len(questions)} questions")

    if args.validate_only:
        return

    llm = f"{llm_client.get_provider()}:{llm_client.get_active_model()}"

    if not args.retrieval_only:
        if llm_client.get_provider() == "ollama":
            try:
                llm_client.check_ollama()
            except llm_client.OllamaError as error:
                sys.exit(str(error))
        elif llm_client.get_provider() == "gemini":
            try:
                llm_client.check_gemini()
            except (llm_client.ProviderError, ValueError) as error:
                sys.exit(str(error))
        elif not os.getenv("GROQ_API_KEY"):
            sys.exit("GROQ_API_KEY is not set. Add it to .env or use --retrieval-only.")
        print(f"LLM: {llm}")
        print(
            f"Dependency check: {'on' if dependency_check.ENABLED else 'off'}, "
            f"{len(dependency_check._qualified)} known symbols registered"
        )

        if args.resume:
            previous = saved.get("llm", f"groq:{saved.get('groq_model')}")
            if previous != llm:
                sys.exit(
                    f"This run used {previous}, but .env now selects {llm}. "
                    "Start a new run so the results are not mixed."
                )

    selected = [
        q for q in questions
        if args.split in ("all", q["split"])
        and args.category in (None, q["category"])
        and (not args.ids or q["id"] in args.ids)
    ][: args.limit]

    if not selected:
        sys.exit("The filters selected no questions.")

    if run_dir is None:
        run_dir = create_run_directory(args.label)
        shutil.copy(dataset_path, run_dir / "dataset.jsonl")

        repo_commit = git(PROJECT_ROOT / "data" / "requests", "rev-parse", "HEAD")
        if repo_commit != EXPECTED_REPO_COMMIT:
            print(f"WARNING: repository commit is {repo_commit}")

        write_json(run_dir / "config.json", {
            "args": vars(args),
            "started": datetime.now().isoformat(timespec="seconds"),
            "project_commit": git(PROJECT_ROOT, "rev-parse", "HEAD"),
            "repo_commit": repo_commit,
            "indexed_chunks": resources["collection"].count(),
            "embedding_model": active.MODEL_NAME,
            "llm": llm,
            "unseen_dependency_check": dependency_check.ENABLED,
            "max_prompt_chars": int(os.getenv("MAX_PROMPT_CHARS", 0)) or None,
            "ollama_num_ctx": llm_client.get_num_ctx(),
            "dataset_sha256": hashlib.sha256(dataset_path.read_bytes()).hexdigest(),
        })
        # Uncommitted source changes, so the run can be reproduced.
        (run_dir / "code_changes.patch").write_text(
            git(PROJECT_ROOT, "diff", "--ignore-space-at-eol", "--", "src"),
            encoding="utf-8",
        )

    print(f"Run directory: {run_dir}")
    recorder = Recorder()

    retrieval = []
    with (run_dir / "logs" / "retrieval.log").open("w", encoding="utf-8") as log:
        with contextlib.redirect_stdout(log):
            for question in selected:
                if question["answerable"]:
                    retrieval += evaluate_retrieval(
                        question, resources, recorder, args.top_k
                    )

    records_path = run_dir / "active_results.jsonl"
    # These failures are dropped here so that a resumed run retries them.
    records = [
        r for r in load_jsonl(records_path)
        if r["status"] not in ("api_error", "request_too_large")
    ]
    done = {(r["id"], r["repeat"]) for r in records}

    try:
        write_reports(run_dir, retrieval, records)

        if args.retrieval_only:
            return

        with records_path.open("w", encoding="utf-8") as file:
            for record in records:
                file.write(json.dumps(record, default=str) + "\n")

            api_errors = 0
            for repeat in range(1, args.repeats + 1):
                for number, question in enumerate(selected, start=1):
                    if (question["id"], repeat) in done:
                        continue

                    outcome = evaluate_active(
                        question, resources, recorder, args,
                        run_dir / "logs" / f"{question['id']}_r{repeat}.log",
                    )
                    record = {**question, "repeat": repeat, **outcome}
                    records.append(record)
                    file.write(json.dumps(record, default=str) + "\n")
                    file.flush()

                    print(
                        f"\rRepeat {repeat}: {number}/{len(selected)} done",
                        end="", flush=True,
                    )

                    failed_api = "api_error" in (
                        record["status"], (record["answer"] or {}).get("status")
                    )
                    api_errors = api_errors + 1 if failed_api else 0
                    if api_errors >= MAX_CONSECUTIVE_API_ERRORS:
                        print(
                            "Stopping after repeated API errors. Continue later "
                            f'with: --resume "{run_dir}"'
                        )
                        return

                    time.sleep(args.sleep)
    finally:
        write_reports(run_dir, retrieval, records)
        print_scores(retrieval, records)
        print(f"Report: {run_dir / 'report.md'}")


if __name__ == "__main__":
    main()