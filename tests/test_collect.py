from bear_mini.collect import Collector, Root, read_roots, scorecard_summary, source_repo
from fakes import FakeClient


def dataset():
    client = FakeClient()
    return Collector(client).collect([Root("pypi", "web", None), Root("pypi", "cli", "2.0")]), client


def test_read_roots(tmp_path):
    f = tmp_path / "roots.txt"
    f.write_text("# comment\npypi fastapi\n\nPyPI flask 3.0.0  # pinned\n")
    assert read_roots(f) == [Root("pypi", "fastapi", None), Root("pypi", "flask", "3.0.0")]


def test_self_node_is_the_root_not_a_dependency():
    ds, _ = dataset()
    web = ds["roots"][0]
    assert web["version"] == "1.0"          # default version was resolved and recorded
    assert web["score"] == 8.1
    assert [d["name"] for d in web["deps"]] == ["parser", "tiny"]


def test_dependency_fields():
    ds, _ = dataset()
    parser, tiny = ds["roots"][0]["deps"]
    assert parser["relation"] == "DIRECT" and parser["score"] == 3.2
    assert parser["advisories"] == ["GHSA-aaaa"]
    assert tiny["repo"] is None and tiny["score"] is None and tiny["relation"] == "INDIRECT"


def test_project_without_scorecard_is_unknown_not_zero():
    ds, _ = dataset()
    assert ds["roots"][1]["score"] is None


def test_each_repo_looked_up_once():
    _, client = dataset()
    assert client.project_calls == 4        # web, parser, cli, colors; parser not twice


def test_helpers_handle_missing_data():
    assert source_repo(None) is None
    assert scorecard_summary(None) == (None, {})
