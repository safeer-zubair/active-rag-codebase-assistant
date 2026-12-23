"""
Missing-dependency check for the evidence evaluator.

An aspect cannot count as "covered" while the evidence only calls a
repository function that does part of the work, without showing it.

The code finds the unshown functions by reading the evidence (find_unseen_calls);
the model only chooses which of them are essential. The chosen names go into
the refined query, so the next search can find them.

Switch off with UNSEEN_DEPENDENCY_CHECK=off in .env (default: on).
"""

import ast
import copy
import os
import textwrap
from collections import Counter

from dotenv import load_dotenv

from src.hybrid_retreival import tokenize_code
from src.retreival_quality import STOP_WORDS

load_dotenv()

ENABLED = os.getenv("UNSEEN_DEPENDENCY_CHECK", "off").strip().lower() != "off"

MAX_PER_ASPECT = 3
MAX_CANDIDATES = 12
MAX_AMBIGUOUS_MATCHES = 3

_ADDENDUM_TEXT = """

UNSEEN DEPENDENCIES:

The user message ends with a list of repository functions that the
evidence CALLS but whose code is NOT shown. For every aspect, set
unseen_dependencies to those listed functions whose code is ESSENTIAL
to explain that aspect accurately.

- Choose only from the list, copying each name exactly.
- Choose a function when the evidence merely hands the work to it (for
  example, it passes cookies on to a function that builds the header).
- Do not choose helpers that are not needed to explain the aspect.
- Use an empty list when nothing in the list is essential.
"""

PROMPT_ADDENDUM = _ADDENDUM_TEXT if ENABLED else ""

# short name -> qualified names defined in the repository
# What the last call saw; the evaluation script records it for diagnosis.
last_report: dict = {}
_offered_in_prompt: list = []

_known: dict[str, list[str]] = {}
_qualified: set[str] = set()


def register_known_symbols(metadatas: list[dict]) -> None:
    """Remember every symbol in the index, so unknown names can be ignored."""
    _known.clear()
    _qualified.clear()

    for metadata in metadatas:
        qualified = metadata.get("qualified_name")
        if not qualified or _is_test_path(metadata.get("file_path", "")):
            continue

        _qualified.add(qualified)
        short = qualified.split(".")[-1]

        if qualified not in _known.setdefault(short, []):
            _known[short].append(qualified)


def extend_schema(schema: dict) -> dict:
    """Add unseen_dependencies to each aspect assessment."""
    if not ENABLED:
        return schema

    extended = copy.deepcopy(schema)
    items = extended["properties"]["aspect_assessments"]["items"]
    items["properties"]["unseen_dependencies"] = {
        "type": "array",
        "items": {"type": "string"},
    }
    items["required"].append("unseen_dependencies")
    return extended


def _clean(name: str) -> str:
    name = name.strip().removesuffix("()")

    for prefix in ("self.", "cls.", "super()."):
        name = name.removeprefix(prefix)

    return name


def _is_test_path(path: str) -> bool:
    name = path.rsplit("/", 1)[-1]
    return (
        path.startswith(("tests/", "test/"))
        or "/tests/" in path
        or name.startswith(("test_", "conftest"))
    )


HEADER_PREFIXES = ("Symbol: ", "Section hierarchy: ", "Section: ")


def _parse(code: str):
    # Indexed text starts with context lines that are not part of the code.
    lines = code.split("\n")

    while lines and lines[0].startswith(HEADER_PREFIXES):
        lines.pop(0)

    try:
        return ast.parse(textwrap.dedent("\n".join(lines)))
    except (SyntaxError, ValueError):
        return None  # docs, config, or a partial chunk


def _lookup(short: str) -> list[str]:
    matches = _known.get(short, [])
    return matches if 0 < len(matches) <= MAX_AMBIGUOUS_MATCHES else []


def _words(text: str) -> set[str]:
    """Words to compare, ignoring a final "s" so that cookies matches cookie."""
    return {word.rstrip("s") for word in tokenize_code(text) if word not in STOP_WORDS}


def find_unseen_calls(evidence: list[dict], question: str = "") -> list[str]:
    """
    Repository functions and properties that the evidence uses but does not
    show. Names sharing words with the question come first, then the most used.
    """
    seen = {item.get("symbol") for item in evidence if isinstance(item, dict)}
    counts = Counter()

    for item in evidence:
        if not isinstance(item, dict) or _is_test_path(item.get("file_path", "")):
            continue

        tree = _parse(item.get("code") or "")
        if tree is None:
            continue

        owner = item.get("symbol") or ""
        own_class = owner.rsplit(".", 1)[0] if "." in owner else None

        for node in ast.walk(tree):
            candidates = []

            # self.text may be a property, which runs code without a call.
            if isinstance(node, ast.Attribute):
                if isinstance(node.value, ast.Name) and node.value.id in ("self", "cls"):
                    own = f"{own_class}.{node.attr}"
                    candidates = [own] if own in _qualified else []

            function = node.func if isinstance(node, ast.Call) else None

            if isinstance(function, ast.Name):
                # A plain function call; capitalised names are constructors.
                if function.id in _qualified and not function.id[0].isupper():
                    candidates = [function.id]

            elif isinstance(function, ast.Attribute):
                name = function.attr
                base = function.value

                if name[:1].isupper():
                    continue  # a constructor call such as requests.Session()

                if isinstance(base, ast.Name) and base.id in ("self", "cls"):
                    # The class's own methods were already found above.
                    own = f"{own_class}.{name}"
                    candidates = [] if own in _qualified else _lookup(name)
                else:
                    # Another object: accept names with at most two homes.
                    matches = _lookup(name)
                    candidates = matches if len(matches) <= 2 else []

            for candidate in candidates:
                if candidate not in seen and not candidate.split(".")[-1].startswith("__"):
                    counts[candidate] += 1

    question_words = _words(question)
    ranked = sorted(
        counts,
        key=lambda name: (len(question_words & _words(name)), counts[name]),
        reverse=True,
    )
    return ranked[:MAX_CANDIDATES]


def candidate_block(evidence: list[dict], question: str = "") -> str:
    """Text appended to the user prompt: the functions the model chooses from."""
    if not ENABLED:
        return ""

    names = find_unseen_calls(evidence, question)
    _offered_in_prompt[:] = names
    listing = "\n".join(f"- {name}" for name in names) or "(none)"

    return (
        "\n\nREPOSITORY FUNCTIONS CALLED BY THE EVIDENCE BUT NOT SHOWN:\n"
        + listing
    )


def _resolve(name: str, candidates: list[str]) -> list[str]:
    """Match a name the model chose to the offered candidates."""
    name = name.strip().removesuffix("()")

    for prefix in ("self.", "cls.", "super()."):
        name = name.removeprefix(prefix)

    if name in candidates:
        return [name]

    short = [c for c in candidates if c.split(".")[-1] == name.split(".")[-1]]
    return short if len(short) == 1 else []


def apply_dependency_check(result: dict, evidence: list[dict], question: str = ""):
    """
    Downgrade "covered" aspects whose essential code is not in the evidence.

    Returns the (possibly changed) result and {aspect: [names]} for the
    aspects that were downgraded. The unseen_dependencies field is removed
    so the normal validator sees the usual shape.
    """
    if not isinstance(result, dict) or not isinstance(
        result.get("aspect_assessments"), list
    ):
        return result, {}

    candidates = find_unseen_calls(evidence, question) if ENABLED else []
    flagged = {}
    proposed = {}

    for item in result["aspect_assessments"]:
        if not isinstance(item, dict):
            continue

        dependencies = item.pop("unseen_dependencies", None)

        if isinstance(dependencies, list) and dependencies:
            proposed[str(item.get("aspect"))] = [str(d) for d in dependencies]

        if (
            not ENABLED
            or item.get("coverage") != "covered"
            or not isinstance(dependencies, list)
        ):
            continue

        names = []
        for dependency in dependencies[:MAX_PER_ASPECT]:
            if isinstance(dependency, str):
                names += [
                    n for n in _resolve(dependency, candidates) if n not in names
                ]

        if names:
            item["coverage"] = "partially_covered"
            item["explanation"] = (
                f"{item.get('explanation', '')} Not shown in the evidence: "
                f"{', '.join(names)}."
            ).strip()
            flagged[item["aspect"]] = names

    last_report.clear()
    last_report.update({
        "enabled": ENABLED,
        "known_symbols": len(_qualified),
        "candidates": candidates,
        "shown_to_model": list(_offered_in_prompt),
        "proposed": proposed,
        "flagged": flagged,
    })

    if flagged:
        every_name = list(dict.fromkeys(n for v in flagged.values() for n in v))
        notes = [
            f"Code for {', '.join(names)}, which performs part of "
            f"'{aspect}', is called but not shown."
            for aspect, names in flagged.items()
        ]

        result["is_sufficient"] = False
        result["missing_information"] = list(dict.fromkeys(
            list(result.get("missing_information") or []) + notes
        ))

        query = (result.get("refined_query") or "").strip()
        extra = [n for n in every_name if n not in query]
        result["refined_query"] = " ".join([query, *extra]).strip()

    return result, flagged