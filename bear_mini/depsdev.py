"""Small client for the deps.dev v3 API (https://docs.deps.dev/api/v3/).

deps.dev is Google's open dataset of package metadata. One service gives us
everything this study needs:
  * the resolved dependency graph of a package version (who depends on whom),
  * the known security advisories (OSV ids) for each package version,
  * the source repository of each package and its OpenSSF Scorecard result.

Every response is cached on disk as JSON, so a run can be resumed or replayed
offline, and other people can re-run the analysis on exactly the same data.
"""

from __future__ import annotations

import hashlib
import json
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

BASE_URL = "https://api.deps.dev/v3"

# HTTP status codes worth retrying: rate limiting and temporary server errors.
RETRYABLE = {429, 500, 502, 503, 504}


def _seg(text: str) -> str:
    """URL-encode one path segment (package names can contain '/', '@', ...)."""
    return urllib.parse.quote(text, safe="")


class DepsDevClient:
    def __init__(self, cache_dir: str | Path = ".cache", retries: int = 3,
                 backoff: float = 1.5, timeout: float = 30.0):
        self.cache_dir = Path(cache_dir)
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        self.retries = retries
        self.backoff = backoff
        self.timeout = timeout

    # ---- low level -------------------------------------------------------
    def _cache_path(self, path: str) -> Path:
        digest = hashlib.sha256(path.encode()).hexdigest()[:24]
        return self.cache_dir / f"{digest}.json"

    def get(self, path: str) -> dict | None:
        """GET BASE_URL + path. Returns parsed JSON, or None for a 404.

        Successful answers and 404s are cached. Temporary failures are retried
        and never cached, so a later run tries them again.
        """
        cached = self._cache_path(path)
        if cached.exists():
            payload = json.loads(cached.read_text())
            return payload.get("body")

        last_error: Exception | None = None
        for attempt in range(self.retries + 1):
            try:
                req = urllib.request.Request(BASE_URL + path,
                                             headers={"Accept": "application/json"})
                with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                    body = json.loads(resp.read().decode())
                cached.write_text(json.dumps({"path": path, "body": body}))
                return body
            except urllib.error.HTTPError as err:
                if err.code == 404:
                    cached.write_text(json.dumps({"path": path, "body": None}))
                    return None
                if err.code not in RETRYABLE:
                    raise
                last_error = err
            except (urllib.error.URLError, TimeoutError) as err:
                last_error = err
            time.sleep(self.backoff ** attempt)
        raise RuntimeError(f"deps.dev request failed after retries: {path}") from last_error

    # ---- endpoints -------------------------------------------------------
    def package(self, system: str, name: str) -> dict | None:
        return self.get(f"/systems/{_seg(system)}/packages/{_seg(name)}")

    def version(self, system: str, name: str, version: str) -> dict | None:
        return self.get(f"/systems/{_seg(system)}/packages/{_seg(name)}"
                        f"/versions/{_seg(version)}")

    def dependencies(self, system: str, name: str, version: str) -> dict | None:
        return self.get(f"/systems/{_seg(system)}/packages/{_seg(name)}"
                        f"/versions/{_seg(version)}:dependencies")

    def project(self, project_id: str) -> dict | None:
        return self.get(f"/projects/{_seg(project_id)}")

    def default_version(self, system: str, name: str) -> str | None:
        """The version deps.dev marks as default (usually the latest release)."""
        pkg = self.package(system, name)
        if not pkg:
            return None
        for v in pkg.get("versions", []):
            if v.get("isDefault"):
                return v["versionKey"]["version"]
        return None
