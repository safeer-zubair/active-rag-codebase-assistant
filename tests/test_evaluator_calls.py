import copy

import src.dependency_check as dependency_check
import src.llm_evaluator as evaluator

ASPECTS = [
    {"id": "R1", "aspect": "sending", "description": "how it is sent"},
    {"id": "R2", "aspect": "hooks", "description": "how hooks run"},
]
BUNDLE = {
    "original_query": "How is a request sent?",
    "evidence": [{
        "rank": 1, "symbol": "send", "file_path": "src/app.py",
        "code": "def send():\n    return build_header()",
    }],
}


def reply():
    return {
        "is_sufficient": True,
        "relevance": "relevant",
        "reason": "Shown.",
        "required_aspects": copy.deepcopy(ASPECTS),
        "aspect_assessments": [
            {
                "aspect_id": item["id"], "aspect": item["aspect"],
                "coverage": "covered", "supporting_evidence_ranks": [1],
                "explanation": "Shown.",
                "unseen_dependencies": ["build_header"] if item["id"] == "R1" else [],
            }
            for item in ASPECTS
        ],
        "missing_information": [],
        "refined_query": "",
    }


def test_one_call_with_instructions_and_flagged_names_kept(monkeypatch):
    calls = []

    def fake_model(**kwargs):
        calls.append(kwargs)
        return reply()

    monkeypatch.setattr(evaluator, "generate_structured_response", fake_model)
    monkeypatch.setattr(evaluator, "PROMPT_ADDENDUM", "DEPENDENCY RULES")
    monkeypatch.setattr(dependency_check, "ENABLED", True)
    monkeypatch.setattr(dependency_check, "_known", {})
    monkeypatch.setattr(dependency_check, "_qualified", set())
    dependency_check.register_known_symbols([
        {"qualified_name": "build_header", "file_path": "src/app.py"},
    ])

    result = evaluator.evaluate_evidence(BUNDLE, copy.deepcopy(ASPECTS))

    assert len(calls) == 1
    assert "DEPENDENCY RULES" in calls[0]["system_prompt"]
    assert result["unseen_dependencies"] == {"sending": ["build_header"]}
    assert result["is_sufficient"] is False
    assert "build_header" in result["refined_query"]
