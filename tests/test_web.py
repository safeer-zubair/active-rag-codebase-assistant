import sys
from pathlib import Path

import pytest

sys.path.append(str(Path(__file__).resolve().parent.parent / "web"))

import demo
import repositories
import results


@pytest.mark.parametrize("link", [
    "https://github.com/pallets/flask",
    "https://github.com/pallets/flask.git",
    "github.com/pallets/flask/",
    "pallets/flask",
])
def test_parse_link(link):
    assert repositories.parse_link(link) == "pallets/flask"


@pytest.mark.parametrize("link", [
    "", "flask", "https://example.com/pallets/flask", "--upload-pack=x", "../../etc/passwd",
])
def test_parse_link_rejects_other_text(link):
    with pytest.raises(repositories.RepositoryError):
        repositories.parse_link(link)


def test_other_repositories_never_share_the_evaluation_index():
    default = repositories.folders("psf/requests")
    other = repositories.folders("pallets/flask")
    assert default[1] == repositories.DATA / "chroma_db"
    assert not set(default) & set(other)


def make_source(number, name, location):
    return {"number": number, "name": name, "location": location}


def test_citations_become_buttons_once_per_line():
    sources = [make_source(1, "__init__", "src/a/__init__.py:1-2")]
    page = results.render_answer(
        "One [src/a/__init__.py:1-2] and again [src/a/__init__.py:1-2].", sources
    )
    assert page.count("<button") == 1
    assert "and again." in page


def test_answer_html_is_escaped():
    page = results.render_answer("<script>x</script> ![a](http://b/c.png)", [])
    assert "<script>" not in page
    assert "<img" not in page


def test_every_saved_answer_can_be_shown():
    for saved in demo.SAVED.values():
        page = results.for_page(saved, 1.0)
        assert page["sources"] and page["requirements"] and page["steps"]
        assert page["answered"] == bool(page["answer_html"])


def test_quota_error_is_explained():
    error = RuntimeError("Gemini HTTP 429")
    error.status_code = 429
    assert "limit" in results.explain_error(error)["title"]
