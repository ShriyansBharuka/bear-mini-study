"""Turn a collected dataset into answers.

Main question of this mini-study:
  When a package depends on packages with weak Scorecard results, do those
  weak dependencies actually carry more known security advisories?

It also answers the three BEAR questions on a small scale:
  1. Which Scorecard checks are low most often among dependencies?
  2. How often do well-scored roots depend on weak packages?
  3. Do many roots share the same few weak packages?

Every dependency lands in exactly one group:
  weak    - has a Scorecard and its overall score is below the threshold
  ok      - has a Scorecard at or above the threshold
  unknown - no source repo found, or the repo has no Scorecard
'unknown' is always reported on its own, never dropped, because leaving it
out would quietly make the numbers look better or worse than they are.
"""

from __future__ import annotations

from collections import Counter, defaultdict

GROUPS = ("weak", "ok", "unknown")


def group_of(score: float | None, threshold: float) -> str:
    if score is None:
        return "unknown"
    return "weak" if score < threshold else "ok"


def unique_deps(dataset: dict) -> dict[tuple[str, str], dict]:
    """Each (name, version) once, however many roots pull it in."""
    seen: dict[tuple[str, str], dict] = {}
    for root in dataset["roots"]:
        for dep in root["deps"]:
            seen.setdefault((dep["name"], dep["version"]), dep)
    return seen


def advisory_rates(dataset: dict, threshold: float) -> dict[str, dict]:
    """Per group: how many unique package versions, how many have >=1 advisory."""
    out = {g: {"versions": 0, "with_advisory": 0} for g in GROUPS}
    for dep in unique_deps(dataset).values():
        g = group_of(dep["score"], threshold)
        out[g]["versions"] += 1
        out[g]["with_advisory"] += bool(dep["advisories"])
    for g in GROUPS:
        n = out[g]["versions"]
        out[g]["rate"] = round(out[g]["with_advisory"] / n, 3) if n else None
    return out


def per_root(dataset: dict, threshold: float) -> list[dict]:
    rows = []
    for root in dataset["roots"]:
        counts = Counter(group_of(d["score"], threshold) for d in root["deps"])
        rows.append({
            "root": f'{root["name"]}=={root["version"]}',
            "own_score": root.get("score"),
            "deps": len(root["deps"]),
            **{g: counts.get(g, 0) for g in GROUPS},
            "deps_with_advisory": sum(bool(d["advisories"]) for d in root["deps"]),
        })
    return rows


def well_scored_with_weak(dataset: dict, threshold: float, good: float = 7.0) -> list[str]:
    """Roots scoring >= `good` themselves that still pull in a weak dependency."""
    hits = []
    for root in dataset["roots"]:
        own = root.get("score")
        if own is not None and own >= good and any(
                group_of(d["score"], threshold) == "weak" for d in root["deps"]):
            hits.append(root["name"])
    return hits


def shared_weak(dataset: dict, threshold: float, top: int = 10) -> list[tuple[str, int]]:
    """Weak packages ranked by how many different roots depend on them."""
    roots_per_pkg: dict[str, set[str]] = defaultdict(set)
    for root in dataset["roots"]:
        for dep in root["deps"]:
            if group_of(dep["score"], threshold) == "weak":
                roots_per_pkg[dep["name"]].add(root["name"])
    ranked = sorted(roots_per_pkg.items(), key=lambda kv: (-len(kv[1]), kv[0]))
    return [(name, len(rs)) for name, rs in ranked[:top]]


def low_checks(dataset: dict, low: int = 5) -> list[tuple[str, int, int]]:
    """Per check: (name, how many repos score below `low`, how many were scored).

    Counted once per repository, not per package version. A score of -1 means
    the check could not run or does not apply, so it is left out.
    """
    by_repo: dict[str, dict[str, int]] = {}
    for dep in unique_deps(dataset).values():
        if dep["repo"] and dep["checks"]:
            by_repo[dep["repo"]] = dep["checks"]
    low_n, total = Counter(), Counter()
    for checks in by_repo.values():
        for name, score in checks.items():
            if score is None or score < 0:
                continue
            total[name] += 1
            low_n[name] += score < low
    rows = [(n, low_n[n], total[n]) for n in total]
    return sorted(rows, key=lambda r: (-(r[1] / r[2]), r[0]))


def report(dataset: dict, threshold: float = 5.0) -> str:
    """A Markdown report with the tables. The interpretation is yours to write."""
    lines = [f"# Results (weak = Scorecard below {threshold})", "",
             f"Data: {dataset['source']}, collected {dataset['generated_at']}.", ""]

    lines += ["## Advisories by Scorecard group (unique package versions)", "",
              "| group | versions | with >=1 advisory | rate |", "|---|---|---|---|"]
    for g, r in advisory_rates(dataset, threshold).items():
        lines.append(f"| {g} | {r['versions']} | {r['with_advisory']} | {r['rate']} |")

    lines += ["", "## Per root", "",
              "| root | own score | deps | weak | ok | unknown | deps with advisory |",
              "|---|---|---|---|---|---|---|"]
    for r in per_root(dataset, threshold):
        lines.append(f"| {r['root']} | {r['own_score']} | {r['deps']} | {r['weak']} | "
                     f"{r['ok']} | {r['unknown']} | {r['deps_with_advisory']} |")

    hits = well_scored_with_weak(dataset, threshold)
    lines += ["", "## Well-scored roots (>= 7) with at least one weak dependency", "",
              ", ".join(hits) if hits else "None."]

    lines += ["", "## Weak packages shared by the most roots", "",
              "| package | roots |", "|---|---|"]
    lines += [f"| {n} | {c} |" for n, c in shared_weak(dataset, threshold)]

    lines += ["", "## Scorecard checks most often below 5 (per repository)", "",
              "| check | repos below 5 | repos scored |", "|---|---|---|"]
    lines += [f"| {n} | {lo} | {tot} |" for n, lo, tot in low_checks(dataset)]
    return "\n".join(lines) + "\n"
