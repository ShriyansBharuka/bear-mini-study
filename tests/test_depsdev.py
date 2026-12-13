import io
import json
import urllib.error

import pytest

from bear_mini import depsdev
from bear_mini.depsdev import DepsDevClient


class Resp(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


def fake_urlopen(script):
    """Each call pops the next item: a dict (JSON body) or an HTTP status code."""
    calls = []

    def _open(req, timeout=None):
        calls.append(req.full_url)
        item = script.pop(0)
        if isinstance(item, int):
            raise urllib.error.HTTPError(req.full_url, item, "err", {}, None)
        return Resp(json.dumps(item).encode())
    return _open, calls


@pytest.fixture
def client(tmp_path):
    return DepsDevClient(tmp_path, retries=2, backoff=0)


def test_names_are_url_encoded(client, monkeypatch):
    opener, calls = fake_urlopen([{"ok": 1}])
    monkeypatch.setattr(depsdev.urllib.request, "urlopen", opener)
    client.version("npm", "@types/node", "1.0.0")
    assert calls == ["https://api.deps.dev/v3/systems/npm/packages/%40types%2Fnode/versions/1.0.0"]


def test_success_is_cached(client, monkeypatch):
    opener, calls = fake_urlopen([{"a": 1}])
    monkeypatch.setattr(depsdev.urllib.request, "urlopen", opener)
    assert client.project("github.com/x/y") == {"a": 1}
    assert client.project("github.com/x/y") == {"a": 1}
    assert len(calls) == 1


def test_404_is_cached_as_none(client, monkeypatch):
    opener, calls = fake_urlopen([404])
    monkeypatch.setattr(depsdev.urllib.request, "urlopen", opener)
    assert client.project("github.com/gone/repo") is None
    assert client.project("github.com/gone/repo") is None
    assert len(calls) == 1


def test_temporary_errors_retried_and_not_cached(client, monkeypatch):
    opener, calls = fake_urlopen([503, 429, {"fine": True}])
    monkeypatch.setattr(depsdev.urllib.request, "urlopen", opener)
    assert client.project("github.com/x/z") == {"fine": True}
    assert len(calls) == 3


def test_gives_up_without_caching_failure(client, monkeypatch):
    opener, _ = fake_urlopen([503, 503, 503, {"later": True}])
    monkeypatch.setattr(depsdev.urllib.request, "urlopen", opener)
    with pytest.raises(RuntimeError):
        client.project("github.com/x/w")
    assert client.project("github.com/x/w") == {"later": True}   # next run tries again


def test_default_version(client, monkeypatch):
    body = {"versions": [{"versionKey": {"version": "1.0"}},
                         {"versionKey": {"version": "2.0"}, "isDefault": True}]}
    opener, _ = fake_urlopen([body])
    monkeypatch.setattr(depsdev.urllib.request, "urlopen", opener)
    assert client.default_version("pypi", "x") == "2.0"
