"""Collect a dataset: for each root package, its whole resolved dependency tree,
with the Scorecard result and known advisories of every package in it.

Words used here:
  root       - a package we start from (for example fastapi on PyPI).
  dependency - any package the root pulls in, directly or through others
               ("transitive" or "inherited" dependencies).
  Scorecard  - OpenSSF Scorecard: automated checks of a repository's security
               habits (code review, CI tests, pinned dependencies...), each
               scored 0-10, plus an overall score.
  advisory   - a published security warning (an OSV / GHSA / PYSEC id) that
               affects that exact package version.
"""

from __future__ import annotations

import datetime as dt
import json
from dataclasses import dataclass
from pathlib import Path

from .depsdev import DepsDevClient


@dataclass(frozen=True)
class Root:
    system: str          # "pypi", "npm", "cargo", "go", "maven", "nuget"
    name: str
    version: str | None  # None = use deps.dev's default version


def read_roots(path: str | Path) -> list[Root]:
    """Read a roots file: one 'system name [version]' per line, '#' comments."""
    roots = []
    for raw in Path(path).read_text().splitlines():
        line = raw.split("#", 1)[0].strip()
        if not line:
            continue
        parts = line.split()
        if len(parts) not in (2, 3):
            raise ValueError(f"bad roots line: {raw!r}")
        roots.append(Root(parts[0].lower(), parts[1],
                          parts[2] if len(parts) == 3 else None))
    return roots


def source_repo(version_info: dict | None) -> str | None:
    """The package's source repository as a deps.dev project id, if known."""
    if not version_info:
        return None
    for rel in version_info.get("relatedProjects", []):
        if rel.get("relationType") == "SOURCE_REPO":
            return rel["projectKey"]["id"]
    return None


def scorecard_summary(project: dict | None) -> tuple[float | None, dict[str, int]]:
    """(overall score, {check name: score}) or (None, {}) when there is none."""
    if not project or not project.get("scorecard"):
        return None, {}
    sc = project["scorecard"]
    checks = {c["name"]: c.get("score", -1) for c in sc.get("checks", [])}
    return sc.get("overallScore"), checks


class Collector:
    def __init__(self, client: DepsDevClient):
        self.client = client
        self._projects: dict[str, tuple[float | None, dict[str, int]]] = {}

    def _scorecard_for(self, repo: str | None):
        if repo is None:
            return None, {}
        if repo not in self._projects:
            self._projects[repo] = scorecard_summary(self.client.project(repo))
        return self._projects[repo]

    def describe(self, system: str, name: str, version: str) -> dict:
        info = self.client.version(system, name, version)
        repo = source_repo(info)
        score, checks = self._scorecard_for(repo)
        advisories = sorted(a["id"] for a in (info or {}).get("advisoryKeys", []))
        return {"name": name, "version": version, "repo": repo,
                "score": score, "checks": checks, "advisories": advisories}

    def collect_root(self, root: Root) -> dict:
        version = root.version or self.client.default_version(root.system, root.name)
        if version is None:
            return {"system": root.system, "name": root.name, "version": None,
                    "error": "package or default version not found", "deps": []}
        graph = self.client.dependencies(root.system, root.name, version) or {}
        record = {"system": root.system, **self.describe(root.system, root.name, version),
                  "graph_error": graph.get("error") or None, "deps": []}
        for node in graph.get("nodes", []):
            if node.get("relation") == "SELF":
                continue
            key = node["versionKey"]
            dep = self.describe(key["system"].lower(), key["name"], key["version"])
            dep["relation"] = node.get("relation")  # DIRECT or INDIRECT
            record["deps"].append(dep)
        return record

    def collect(self, roots: list[Root]) -> dict:
        return {
            "generated_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
            "source": "deps.dev v3 API",
            "roots": [self.collect_root(r) for r in roots],
        }


def save(dataset: dict, path: str | Path) -> None:
    Path(path).write_text(json.dumps(dataset, indent=2, sort_keys=True))
