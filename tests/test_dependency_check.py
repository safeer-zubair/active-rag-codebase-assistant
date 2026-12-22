import src.dependency_check as dc

METADATAS = [
    {"qualified_name": "Session.prepare_request"},
    {"qualified_name": "PreparedRequest.prepare"},
    {"qualified_name": "PreparedRequest.prepare_cookies"},
    {"qualified_name": "merge_cookies"},
    {"qualified_name": "Session.send"},
    {"qualified_name": "HTTPAdapter.send"},
    {"qualified_name": "BaseAdapter.send"},
    {"qualified_name": "A.send"},
    {"qualified_name": "B.send"},
    {"qualified_name": "Thing.__init__"},
]

CODE = '''Symbol: Session.prepare_request
    def prepare_request(self, request):
        merged = merge_cookies(request.cookies, self.cookies)
        p = PreparedRequest()
        p.prepare(cookies=merged)
        self.helper_not_in_repo()
        logging.debug("x")
        return Thing()
'''

EVIDENCE = [{"symbol": "Session.prepare_request", "code": CODE}]


def make_result(coverage="covered", deps=("PreparedRequest.prepare",)):
    return {
        "is_sufficient": coverage == "covered", "relevance": "relevant",
        "reason": "r", "required_aspects": [],
        "aspect_assessments": [{
            "aspect_id": "R1", "aspect": "cookies", "coverage": coverage,
            "supporting_evidence_ranks": [1], "explanation": "e",
            "unseen_dependencies": list(deps),
        }],
        "missing_information": [], "refined_query": "",
    }


def setup_function():
    dc.ENABLED = True
    dc.register_known_symbols(METADATAS)


def test_candidates_come_from_calls_in_the_evidence_code():
    names = dc.find_unseen_calls(EVIDENCE)

    assert "merge_cookies" in names
    assert "PreparedRequest.prepare" in names      # p.prepare: unique name
    assert "Thing" not in names and "logging.debug" not in names


def test_functions_already_shown_are_not_candidates():
    shown = EVIDENCE + [{"symbol": "merge_cookies", "code": "def merge_cookies(): pass"}]

    assert "merge_cookies" not in dc.find_unseen_calls(shown)


def test_ambiguous_short_names_and_dunders_are_not_candidates():
    code = "def f(self, o):\n    o.send()\n    o.__init__()\n"
    names = dc.find_unseen_calls([{"symbol": "X.f", "code": code}])

    assert names == []


def test_chosen_dependency_downgrades_covered_aspect():
    result, flagged = dc.apply_dependency_check(make_result(), EVIDENCE)

    assert result["aspect_assessments"][0]["coverage"] == "partially_covered"
    assert result["is_sufficient"] is False
    assert "unseen_dependencies" not in result["aspect_assessments"][0]
    assert result["refined_query"] == "PreparedRequest.prepare"
    assert flagged == {"cookies": ["PreparedRequest.prepare"]}


def test_names_not_offered_are_ignored():
    result, flagged = dc.apply_dependency_check(
        make_result(deps=("urllib3.make_headers", "PreparedRequest.prepare_cookies")),
        EVIDENCE,
    )

    assert result["is_sufficient"] is True and not flagged


def test_incomplete_aspects_are_left_alone():
    result = make_result("partially_covered")
    result["refined_query"] = "cookie header"
    result, flagged = dc.apply_dependency_check(result, EVIDENCE)

    assert not flagged and result["refined_query"] == "cookie header"


def test_candidate_block_lists_names_and_respects_the_switch():
    assert "- merge_cookies" in dc.candidate_block(EVIDENCE)

    dc.ENABLED = False
    assert dc.candidate_block(EVIDENCE) == ""


def test_disabled_check_changes_nothing_but_removes_field():
    dc.ENABLED = False
    result, flagged = dc.apply_dependency_check(make_result(), EVIDENCE)

    assert result["is_sufficient"] is True and not flagged
    assert "unseen_dependencies" not in result["aspect_assessments"][0]


def test_schema_gets_the_new_required_field():
    schema = dc.extend_schema({
        "properties": {"aspect_assessments": {"items": {
            "properties": {}, "required": []}}}
    })
    items = schema["properties"]["aspect_assessments"]["items"]

    assert "unseen_dependencies" in items["properties"]
    assert "unseen_dependencies" in items["required"]


def test_test_files_and_constructors_are_ignored():
    dc.register_known_symbols(
        METADATAS + [{"qualified_name": "httpbin", "file_path": "tests/conftest.py"}]
    )
    code = "def f():\n    httpbin()\n    requests.Session()\n    merge_cookies()\n"
    in_tests = {"symbol": "T.f", "code": code, "file_path": "tests/test_x.py"}
    in_src = {"symbol": "X.f", "code": code, "file_path": "src/x.py"}

    assert dc.find_unseen_calls([in_tests]) == []
    assert dc.find_unseen_calls([in_src]) == ["merge_cookies"]