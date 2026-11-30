"""Tests for the generated API client."""
import urllib.error
import urllib.request as urlrequest

import scripts.api_client as ac
from scripts.api_client import Client


def test_client_headers_and_url():
    c = Client("http://localhost:8000/api", api_key="secret")
    assert c.base_url == "http://localhost:8000/api"
    assert c._headers()["Authorization"] == "Bearer secret"
    assert c._url("/users", {"page": 2}) == "http://localhost:8000/api/users?page=2"
    assert c._url("/users") == "http://localhost:8000/api/users"


def test_client_post_body():
    c = Client("http://localhost:8000")
    captured = {}

    class FakeResponse:
        def read(self):
            return b'{"ok": true}'

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

    def fake_urlopen(req, timeout=None):
        captured["url"] = req.full_url
        captured["data"] = req.data
        captured["method"] = req.get_method()
        return FakeResponse()

    orig = ac.urllib.request.urlopen
    ac.urllib.request.urlopen = fake_urlopen
    try:
        out = c.post("/users", json_body={"name": "x"})
    finally:
        ac.urllib.request.urlopen = orig
    assert out == {"ok": True}
    assert captured["method"] == "POST"
    assert b'"name"' in captured["data"]


def test_client_error_raises():
    c = Client("http://localhost:9")

    def fake_urlopen(req, timeout=None):
        raise urllib.error.URLError("boom")

    orig = ac.urllib.request.urlopen
    ac.urllib.request.urlopen = fake_urlopen
    try:
        try:
            c.get("/x")
            raise AssertionError("should have raised")
        except Exception as e:
            assert "API request failed" in str(e)
    finally:
        ac.urllib.request.urlopen = orig
