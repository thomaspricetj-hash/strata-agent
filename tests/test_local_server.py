"""Tests for the built-in OpenAI-compatible local server."""
import json
import socket
import urllib.request

from strata_agent import local_server


def _free_port() -> int:
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
    sock.close()
    return port


def _chat_url(port: int) -> str:
    return f"http://127.0.0.1:{port}/v1/chat/completions"


def test_builtin_server_exposes_models_endpoint():
    port = _free_port()
    server = local_server.start_local_server(host="127.0.0.1", port=port, model="strata-test")
    try:
        assert server.start() is True
        assert server.is_ready() is True
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/v1/models", timeout=5) as resp:
            assert resp.status == 200
            data = json.load(resp)
        assert data.get("object") == "list"
        assert isinstance(data.get("data"), list) and len(data["data"]) >= 1
        assert data["data"][0].get("id") == "strata-test"
    finally:
        local_server.stop_local_server()


def test_builtin_server_chat_completions():
    port = _free_port()
    server = local_server.start_local_server(
        host="127.0.0.1",
        port=port,
        model="strata-test",
        completion_fn=lambda payload: {
            "id": "chatcmpl-test",
            "object": "chat.completion",
            "created": 0,
            "model": "strata-test",
            "choices": [{"index": 0, "message": {"role": "assistant", "content": "ok"}, "finish_reason": "stop"}],
            "usage": {"prompt_tokens": 1, "completion_tokens": 1, "total_tokens": 2},
        },
    )
    payload = {"model": "strata-test", "messages": [{"role": "user", "content": "Say hello"}]}
    try:
        assert server.start() is True
        req = urllib.request.Request(
            _chat_url(port),
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=10) as resp:
            assert resp.status == 200
            data = json.load(resp)
        assert data.get("object") == "chat.completion"
        assert data["choices"][0]["message"]["content"] == "ok"
    finally:
        local_server.stop_local_server()


def test_builtin_server_cors_preflight():
    port = _free_port()
    server = local_server.start_local_server(host="127.0.0.1", port=port, model="strata-test")
    try:
        assert server.start() is True
        req = urllib.request.Request(f"http://127.0.0.1:{port}/v1/models", method="OPTIONS")
        with urllib.request.urlopen(req, timeout=5) as resp:
            assert resp.status == 200
            assert resp.headers.get("Access-Control-Allow-Origin") == "*"
    finally:
        local_server.stop_local_server()


def test_builtin_server_agent_run_endpoint():
    port = _free_port()
    server = local_server.start_local_server(
        host="127.0.0.1",
        port=port,
        model="strata-test",
        agent_runner=lambda task: f"agent ran: {task}",
    )
    try:
        assert server.start() is True
        req = urllib.request.Request(
            f"http://127.0.0.1:{port}/v1/agent/run",
            data=json.dumps({"task": "build thing"}).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=10) as resp:
            assert resp.status == 200
            data = json.load(resp)
        assert data["task"] == "build thing"
        assert data["result"] == "agent ran: build thing"
    finally:
        local_server.stop_local_server()
