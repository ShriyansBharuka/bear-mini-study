"""A fake deps.dev client: returns hand-written responses shaped like the real API."""


def _vk(name, version):
    return {"system": "PYPI", "name": name, "version": version}


def _version(name, version, repo=None, advisories=()):
    info = {"versionKey": _vk(name, version),
            "advisoryKeys": [{"id": a} for a in advisories],
            "relatedProjects": []}
    if repo:
        info["relatedProjects"].append({"projectKey": {"id": repo},
                                        "relationType": "SOURCE_REPO"})
    return info


def _project(repo, overall, checks):
    return {"projectKey": {"id": repo},
            "scorecard": {"overallScore": overall,
                          "checks": [{"name": n, "score": s} for n, s in checks.items()]}}


class FakeClient:
    """Two roots. 'web' (score 8) -> parser (weak, 1 advisory) -> tiny (no repo).
    'cli' (no Scorecard) -> parser (shared weak) and colors (ok)."""

    def __init__(self):
        self.versions = {
            ("web", "1.0"): _version("web", "1.0", "github.com/acme/web"),
            ("cli", "2.0"): _version("cli", "2.0", "github.com/acme/cli"),
            ("parser", "0.3"): _version("parser", "0.3", "github.com/solo/parser", ["GHSA-aaaa"]),
            ("tiny", "1.1"): _version("tiny", "1.1"),
            ("colors", "5.0"): _version("colors", "5.0", "github.com/big/colors"),
        }
        self.projects = {
            "github.com/acme/web": _project("github.com/acme/web", 8.1,
                                            {"Code-Review": 9, "Pinned-Dependencies": 4}),
            "github.com/acme/cli": {"projectKey": {"id": "github.com/acme/cli"}},
            "github.com/solo/parser": _project("github.com/solo/parser", 3.2,
                                               {"Code-Review": 0, "Pinned-Dependencies": 2,
                                                "Fuzzing": -1}),
            "github.com/big/colors": _project("github.com/big/colors", 7.5,
                                              {"Code-Review": 8, "Pinned-Dependencies": 6}),
        }
        self.graphs = {
            ("web", "1.0"): ["parser@0.3:DIRECT", "tiny@1.1:INDIRECT"],
            ("cli", "2.0"): ["parser@0.3:DIRECT", "colors@5.0:DIRECT"],
        }
        self.project_calls = 0

    def default_version(self, system, name):
        return {"web": "1.0", "cli": "2.0"}.get(name)

    def version(self, system, name, version):
        return self.versions.get((name, version))

    def project(self, repo):
        self.project_calls += 1
        return self.projects.get(repo)

    def dependencies(self, system, name, version):
        nodes = [{"versionKey": _vk(name, version), "relation": "SELF"}]
        for spec in self.graphs.get((name, version), []):
            nv, rel = spec.split(":")
            n, v = nv.split("@")
            nodes.append({"versionKey": _vk(n, v), "relation": rel})
        return {"nodes": nodes, "edges": []}
