import copy

import src.dependency_check as dc
import src.llm_evaluator as evaluator
from src.hybrid_retreival import search_exact_symbol
from tests.test_evaluator_calls import ASPECTS, BUNDLE, reply


def test_exact_search_finds_plain_function_names():
    index = {
        "ids": ["1", "2"],
        "documents": ["a", "b"],
        "metadatas": [
            {"qualified_name": "parse_dict_header"},
            {"qualified_name": "Session.send"},
        ],
    }
    results = search_exact_symbol(index, "parse_dict_header Session.send")

    assert [r["chunk_id"] for r in results] == ["1", "2"]


def test_properties_are_offered_and_relevant_names_come_first(monkeypatch):
    monkeypatch.setattr(dc, "_known", {})
    monkeypatch.setattr(dc, "_qualified", set())
    monkeypatch.setattr(dc, "MAX_CANDIDATES", 2)
    dc.register_known_symbols([
        {"qualified_name": n}
        for n in ("Response.text", "log_it", "get_cookie_header")
    ])
    code = (
        "def json(self):\n    log_it()\n    log_it()\n"
        "    get_cookie_header()\n    return self.text\n"
    )
    evidence = [{"symbol": "Response.json", "code": code}]

    names = dc.find_unseen_calls(evidence, "How do cookies become text?")

    assert set(names) == {"Response.text", "get_cookie_header"}


def evaluate(monkeypatch, second_aspect):
    answer = reply()
    answer.update(
        is_sufficient=False,
        missing_information=["urllib3 internals"],
        refined_query="urllib3",
    )
    for item in answer["aspect_assessments"]:
        item["unseen_dependencies"] = []
        item["only_external_missing"] = False
    answer["aspect_assessments"][0].update(
        coverage="partially_covered", only_external_missing=True
    )
    answer["aspect_assessments"][1].update(second_aspect)
    monkeypatch.setattr(
        evaluator, "generate_structured_response",
        lambda **kwargs: copy.deepcopy(answer),
    )
    return evaluator.evaluate_evidence(BUNDLE, copy.deepcopy(ASPECTS))


def test_gap_only_in_an_external_library_is_accepted(monkeypatch):
    assert evaluate(monkeypatch, {})["is_sufficient"] is True


def test_real_gap_still_blocks(monkeypatch):
    result = evaluate(monkeypatch, {"coverage": "partially_covered"})

    assert result["is_sufficient"] is False
