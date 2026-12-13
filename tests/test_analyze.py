from bear_mini.analyze import (advisory_rates, group_of, low_checks, per_root, report,
                               shared_weak, unique_deps, well_scored_with_weak)
from bear_mini.collect import Collector, Root
from fakes import FakeClient

DS = Collector(FakeClient()).collect([Root("pypi", "web", None), Root("pypi", "cli", None)])


def test_group_of():
    assert group_of(None, 5) == "unknown"
    assert group_of(4.9, 5) == "weak"
    assert group_of(5.0, 5) == "ok"


def test_shared_dependency_counted_once():
    assert sorted(unique_deps(DS)) == [("colors", "5.0"), ("parser", "0.3"), ("tiny", "1.1")]


def test_advisory_rates():
    rates = advisory_rates(DS, 5)
    assert rates["weak"] == {"versions": 1, "with_advisory": 1, "rate": 1.0}
    assert rates["ok"] == {"versions": 1, "with_advisory": 0, "rate": 0.0}
    assert rates["unknown"] == {"versions": 1, "with_advisory": 0, "rate": 0.0}


def test_per_root():
    web, cli = per_root(DS, 5)
    assert (web["weak"], web["ok"], web["unknown"], web["deps_with_advisory"]) == (1, 0, 1, 1)
    assert cli["own_score"] is None and cli["ok"] == 1


def test_threshold_changes_groups():
    assert well_scored_with_weak(DS, 5) == ["web"]
    assert well_scored_with_weak(DS, 3) == []   # parser (3.2) is no longer weak


def test_shared_weak():
    assert shared_weak(DS, 5) == [("parser", 2)]


def test_low_checks_skip_not_applicable():
    rows = {n: (lo, tot) for n, lo, tot in low_checks(DS)}
    assert rows["Code-Review"] == (1, 2)
    assert rows["Pinned-Dependencies"] == (1, 2)
    assert "Fuzzing" not in rows             # score -1 = could not run


def test_report_mentions_every_section():
    text = report(DS, 5)
    for heading in ("Advisories by Scorecard group", "Per root", "Well-scored roots",
                    "shared by the most roots", "checks most often below 5"):
        assert heading in text
