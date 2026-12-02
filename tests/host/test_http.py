import sys
import types

import pytest
from conftest import ROOT, load


@pytest.fixture
def http(monkeypatch):
    calls, logs = [], []
    behaviour = {"result": 201}

    class Resp:
        def __init__(self, code):
            self.status_code, self.reason = code, b"x"

        def close(self):
            pass

    def post(url, **kw):
        calls.append((url, kw))
        r = behaviour["result"]
        if isinstance(r, Exception):
            raise r
        return Resp(r)

    enviro = types.ModuleType("enviro")
    enviro.__path__ = [str(ROOT / "enviro")]
    enviro.logging = types.SimpleNamespace(
        info=lambda *a: logs.append(a), debug=lambda *a: logs.append(a)
    )
    monkeypatch.setitem(sys.modules, "enviro", enviro)
    monkeypatch.setitem(sys.modules, "urequests", types.SimpleNamespace(post=post))
    monkeypatch.setitem(
        sys.modules,
        "config",
        types.SimpleNamespace(custom_http_url="https://x/v1/readings", custom_http_username="station", custom_http_password="pw"),
    )
    load("enviro/constants.py", "enviro.constants")
    mod = load("enviro/destinations/http.py", "enviro_http")
    return mod, calls, logs, behaviour


def test_post_has_timeout_and_auth(http):
    mod, calls, _, _ = http
    assert mod.upload_reading({"a": 1}) == 0  # UPLOAD_SUCCESS
    _url, kw = calls[0]
    assert kw["timeout"] == 20
    assert kw["auth"] == ("station", "pw")
    assert kw["json"] == {"a": 1}


def test_timeout_is_a_failed_upload_with_reason_logged(http):
    mod, _, logs, behaviour = http
    behaviour["result"] = OSError(110)
    assert mod.upload_reading({"a": 1}) == 1  # UPLOAD_FAILED
    assert any("110" in str(a) for a in logs)


def test_non_2xx_is_failure(http):
    mod, _, _, behaviour = http
    for code in (401, 429, 500):
        behaviour["result"] = code
        assert mod.upload_reading({}) == 1
    for code in (200, 201, 202):
        behaviour["result"] = code
        assert mod.upload_reading({}) == 0
