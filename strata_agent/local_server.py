"""Built-in OpenAI-compatible local server for the Strata Agent.

This provides a small dependency-free backend so the agent can serve its own
local model endpoint (`/v1/models` + `/v1/chat/completions`) without requiring
LM Studio or any external process.
"""
import json
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Callable, Optional


DEFAULT_HOST = "127.0.0.1"
_CURRENT_SERVER: Optional["LocalOpenAIServer"] = None
DEFAULT_PORT = 8000
DEFAULT_MODEL = "strata-local"


class LocalOpenAIServer:
    """Dependency-free OpenAI-compatible chat server."""

    def __init__(
        self,
        host: str = DEFAULT_HOST,
        port: int = DEFAULT_PORT,
        model: str = DEFAULT_MODEL,
        completion_fn: Optional[Callable[[dict], dict]] = None,
        n_gpu_layers: Optional[int] = None,
        n_ctx: Optional[int] = None,
        agent_runner: Optional[Callable[[str], str]] = None,
    ):
        self.host = host
        self.port = port
        self.model = model
        self.completion_fn = completion_fn
        self.n_gpu_layers = n_gpu_layers
        self.n_ctx = n_ctx
        self.agent_runner = agent_runner
        self._server: Optional[ThreadingHTTPServer] = None
        self._thread: Optional[threading.Thread] = None
        self._ready = threading.Event()
        self._stopped = threading.Event()

    def start(self) -> bool:
        if self._server is not None:
            return True
        if self._thread is not None and self._thread.is_alive():
            return True

        handler = _LocalOpenAIHandler
        self._server = ThreadingHTTPServer((self.host, self.port), handler)
        self._thread = threading.Thread(target=self._server.serve_forever, daemon=True)
        self._thread.start()
        global _CURRENT_SERVER
        _CURRENT_SERVER = self
        self._ready.set()
        return True

    def stop(self) -> None:
        self._stopped.set()
        if self._server is not None:
            self._server.shutdown()
            self._server.server_close()
        self._server = None
        self._thread = None

    def is_ready(self) -> bool:
        return self._ready.is_set() and self._thread is not None and self._thread.is_alive()


def _default_completion(payload: dict) -> dict:
    """Build a chat completion response using the configured local LLM."""
    server = _CURRENT_SERVER
    messages = payload.get("messages") or [{"role": "user", "content": "Hello"}]
    from .llm_client import LLMClient

    client = LLMClient(provider="local", model=server.model, n_gpu_layers=server.n_gpu_layers, n_ctx=server.n_ctx)
    system = ""
    prompt = "Hello"
    for m in messages:
        role = str(m.get("role") or "")
        raw_content = m.get("content") or ""
        text = raw_content if isinstance(raw_content, str) else json.dumps(raw_content)
        if role == "system":
            system = text
        elif role in ("user", "assistant"):
            prompt = text
    content = client.complete_llama(prompt, system) or "Local backend response generated."
    usage = {"prompt_tokens": 0, "completion_tokens": max(1, len(content.split())), "total_tokens": max(1, len(content.split()))}
    return {
        "id": f"chatcmpl-{int(time.time())}",
        "object": "chat.completion",
        "created": int(time.time()),
        "model": server.model,
        "choices": [
            {
                "index": 0,
                "message": {"role": "assistant", "content": content},
                "finish_reason": "stop",
            }
        ],
        "usage": {
            "prompt_tokens": int(usage.get("prompt_tokens") or 0),
            "completion_tokens": int(usage.get("completion_tokens") or max(1, len(content.split()))),
            "total_tokens": int(usage.get("total_tokens") or max(1, len(content.split()))),
        },
    }


class _LocalOpenAIHandler(BaseHTTPRequestHandler):
    def __init__(self, request, client_address, server):
        super().__init__(request, client_address, server)

    def _json(self, status: int, obj: dict) -> None:
        body = json.dumps(obj).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type, Authorization")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_OPTIONS(self) -> None:
        self.send_response(200)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type, Authorization")
        self.send_header("Content-Length", "0")
        self.end_headers()

    def do_GET(self) -> None:
        if self.path == "/v1/models" or self.path == "/models":
            self._json(
                200,
                {
                    "object": "list",
                    "data": [
                        {
                            "id": _CURRENT_SERVER.model,
                            "object": "model",
                            "owned_by": "strata",
                            "format": "local",
                        }
                    ],
                },
            )
            return
        self._json(404, {"object": "error", "message": "not found"})

    def do_POST(self) -> None:
        if self.path == "/agent/run" or self.path == "/v1/agent/run":
            try:
                length = int(self.headers.get("Content-Length") or 0)
                raw = self.rfile.read(length) if length > 0 else b"{}"
                payload = json.loads(raw or b"{}")
                task = str(payload.get("task") or (payload.get("messages") or [{"role": "user", "content": "Hello"}])[-1].get("content") or "Hello").strip()
                if not task:
                    self._json(400, {"object": "error", "message": "task required"})
                    return
                _fallback_completion = _default_completion({"messages": [{"role": "user", "content": task}]})
                result = _CURRENT_SERVER.agent_runner(task) if _CURRENT_SERVER.agent_runner else ((_fallback_completion.get("choices") or [{}])[0].get("message") or {}).get("content") or "Local backend response generated."
                self._json(200, {"task": task, "result": str(result)})
                return
            except Exception as e:
                self._json(500, {"object": "error", "message": str(e)})
                return
        if self.path != "/v1/chat/completions" and self.path != "/chat/completions":
            self._json(404, {"object": "error", "message": "not found"})
            return
        try:
            length = int(self.headers.get("Content-Length") or 0)
            raw = self.rfile.read(length) if length > 0 else b"{}"
            payload = json.loads(raw or b"{}")
            messages = payload.get("messages") or [{"role": "user", "content": "Hello"}]
            completion = (_CURRENT_SERVER.completion_fn or _default_completion)(payload)
            completion_content = ""
            if isinstance(completion, dict) and completion.get("choices"):
                completion_content = ((completion.get("choices") or [{}])[0].get("message") or {}).get("content") or ""
            elif isinstance(completion, dict):
                completion_content = completion.get("content") or ""
            elif completion:
                completion_content = str(completion)
            self._json(
                200,
                {
                    "id": "chatcmpl-local",
                    "object": "chat.completion",
                    "created": int(time.time()),
                    "model": _CURRENT_SERVER.model,
                    "choices": [
                        {
                            "index": 0,
                            "message": {"role": "assistant", "content": completion_content or "ok"},
                            "finish_reason": "stop",
                        }
                    ],
                    "usage": completion.get("usage") or {"prompt_tokens": 0, "completion_tokens": 1, "total_tokens": 1},
                },
            )
        except Exception as e:
            self._json(500, {"object": "error", "message": str(e)})

    def log_message(self, format: str, *args: Any) -> None:  # noqa: N102
        return


_server: Optional[LocalOpenAIServer] = None


def start_local_server(host: str = DEFAULT_HOST, port: int = DEFAULT_PORT, model: str = DEFAULT_MODEL, completion_fn: Optional[Callable[[dict], dict]] = None, n_gpu_layers: Optional[int] = None, n_ctx: Optional[int] = None, agent_runner: Optional[Callable[[str], str]] = None) -> LocalOpenAIServer:
    global _server
    server = LocalOpenAIServer(host, port, model, completion_fn, n_gpu_layers=n_gpu_layers, n_ctx=n_ctx, agent_runner=agent_runner)
    _server = server
    return server


def stop_local_server() -> None:
    global _server
    if _server is not None:
        _server.stop()
        _server = None


def get_local_server() -> Optional[LocalOpenAIServer]:
    global _server
    return _server
