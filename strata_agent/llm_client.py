"""LLM API client for Strata Agent compatible APIs."""
import json
import os
import re
from typing import Any, Dict, List, Optional

try:
    import requests
    _HAS_REQUESTS = True
except Exception:
    _HAS_REQUESTS = False

_DEFAULT_OPENAI_BASE = "https://api.openai.com/v1"
_DEFAULT_LOCAL_ENDPOINT = "http://localhost:8000"
_DEFAULT_MAX_TOKENS = 1024


class LLMClient:
    """Client for OpenAI-compatible chat completion APIs."""

    def __init__(
        self,
        provider: str = "claude",
        model: str = "claude-3-5-sonnet",
        api_key: Optional[str] = None,
        base_url: Optional[str] = None,
        temperature: float = 0.2,
        max_tokens: int = _DEFAULT_MAX_TOKENS,
        n_gpu_layers: Optional[int] = None,
        n_ctx: Optional[int] = None,
    ):
        self.provider = provider
        self.model = model
        self.api_key = api_key or os.environ.get("LOCAL_MODEL_API_KEY") or os.environ.get("OPENAI_API_KEY") or os.environ.get("ANTHROPIC_API_KEY")
        self.local_endpoint = os.environ.get("LOCAL_MODEL_ENDPOINT", _DEFAULT_LOCAL_ENDPOINT)
        self.base_url = base_url or os.environ.get("OPENAI_API_BASE") or os.environ.get("LLM_API_BASE") or _DEFAULT_OPENAI_BASE
        self.temperature = temperature
        self.max_tokens = max_tokens
        self.n_gpu_layers = n_gpu_layers if n_gpu_layers is not None else int(os.environ.get("LLAMA_N_GPU_LAYERS") or -1)
        self.n_ctx = n_ctx if n_ctx is not None else int(os.environ.get("LLAMA_N_CTX") or 8192)
        self._llama = None
    # HTTP plumbing
    def _endpoint(self) -> str:
        if self.provider == "local":
            return f"{self.local_endpoint.rstrip('/')}/v1/chat/completions"
        base = str(self.base_url or _DEFAULT_OPENAI_BASE).rstrip("/")
        return f"{base}/chat/completions"

    def _headers(self, stream: bool = False) -> Dict[str, str]:
        headers = {"Content-Type": "application/json"}
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"
        return headers

    def _chat_completions(self, messages: List[Dict[str, str]], temperature: Optional[float] = None, max_tokens: Optional[int] = None) -> Dict[str, Any]:
        temperature = self.temperature if temperature is None else temperature
        max_tokens = self.max_tokens if max_tokens is None else max_tokens
        payload = {
            "model": self.model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
        }
        data_bytes = json.dumps(payload).encode("utf-8")
        if _HAS_REQUESTS:
            import requests
            resp = requests.post(self._endpoint(), json=payload, headers=self._headers(), timeout=60)
            resp.raise_for_status()
            return resp.json()
        import urllib.request
        req = urllib.request.Request(self._endpoint(), data=data_bytes, headers=self._headers(), method="POST")
        with urllib.request.urlopen(req, timeout=60) as resp:
            return json.load(resp)

    # Public API
    def complete_messages(self, messages: List[Dict[str, str]], temperature: Optional[float] = None, max_tokens: Optional[int] = None) -> Dict[str, Any]:
        return self._chat_completions(messages, temperature=temperature, max_tokens=max_tokens)

    def complete_llama(self, prompt: str, system: str = "") -> str:
        model_path = os.environ.get("LOCAL_MODEL_PATH")
        if not model_path or not os.path.isfile(model_path):
            return f"[LLM:local error] No local model configured at {model_path}"
        try:
            from llama_cpp import Llama
            n_ctx = self.n_ctx
            n_gpu_layers = self.n_gpu_layers
            if not hasattr(self, "_llama"):
                self._llama = Llama(model=model_path, n_ctx=n_ctx, n_gpu_layers=n_gpu_layers)
            full_prompt = f"{system}\n\n{prompt}" if system else prompt
            out = self._llama(full_prompt, max_tokens=self.max_tokens, temperature=self.temperature, stop=["\n\n"])
            return out.get("choices", [{}])[0].get("text", "")
        except Exception as llama_e:
            import logging as _llm_logging
            _llm_logging.getLogger("strata_agent.llm_client").error(f"Local LLM load/completion failed for {model_path}: {llama_e}")
            return f"[LLM:local error] Server unreachable and llama_cpp failed: {llama_e}"

    def complete(self, prompt: str, system: str = "") -> str:
        if self.provider == "local":
            return self.complete_llama(prompt, system)
        messages = []
        if system:
            messages.append({"role": "system", "content": system})
        messages.append({"role": "user", "content": prompt})
        try:
            data = self._chat_completions(messages)
            return data.get("choices", [{}])[0].get("message", {}).get("content", "") or ""
        except Exception as e:
            raise RuntimeError(f"LLM request failed for provider={self.provider} model={self.model} endpoint={self._endpoint()}: {e}") from e
    def get_available_tools(self) -> str:
        """Return a catalog of available tools/skills for LLM context."""
        try:
            from .plugins.skills_plugin import SkillsPlugin
            skills = SkillsPlugin()
            registry = getattr(skills, "skill_index", None)
            entries = getattr(registry, "skill_registry", None) or {}
            lines = []
            for sid, meta in sorted(entries.items()):
                name = meta.get("name") or sid
                desc = meta.get("description") or ""
                kws = ", ".join(meta.get("keywords") or []) or "general"
                lines.append("- " + str(sid) + ": " + str(name) + " - " + str(desc) + " (keywords: " + str(kws) + ")")
            return (chr(10)).join(lines)
        except Exception:
            return ""

    def plan_task(self, task: str, repo_context: Dict, context: str = "") -> list:
        """Generate plan using LLM."""
        prompt = "Task: " + str(task) + chr(10) + "Repo context: " + str(json.dumps(repo_context)) + chr(10) + "Extended context:" + chr(10) + str(context)
        tools_catalog = self.get_available_tools()
        if tools_catalog:
            prompt = prompt + chr(10) + "Available tools/skills:" + chr(10) + tools_catalog
        response = self.complete(prompt, system="You are a senior engineer. Create a concise plan.")
        steps = self._parse_steps(response)
        if not steps:
            steps = [
                "Analyze repository structure",
                "Identify affected files",
                "Create implementation plan",
                "Apply minimal edits",
                "Run validation",
            ]
        return steps

    @staticmethod
    def _parse_steps(response: str) -> List[str]:
        """Best-effort extraction of an ordered step list from an LLM response."""
        text = (response or "").strip()
        if not text:
            return []
        steps: List[str] = []
        parsed: Any = None
        try:
            parsed = json.loads(text)
        except Exception:
            cleaned = text.strip().strip("`")
        else:
            if isinstance(parsed, list):
                steps = [str(s) for s in parsed if str(s).strip()]
                return steps
            if isinstance(parsed, dict):
                raw = parsed.get("steps") or parsed.get("plan") or parsed.get("tasks") or parsed.get("steps_list")
                if isinstance(raw, list):
                    steps = [str(s) for s in raw if str(s).strip()]
                    return steps
        if not steps:
            lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
            for ln in lines:
                raw = ln.strip()
                if not raw:
                    continue
                is_stepish = bool(re.match(r"^(\d+[\.\)]|[-*])\s+", raw)) or raw[0].isdigit()
                stripped = raw.lstrip("0123456789. \t-").strip()
                if not stripped:
                    continue
                if not is_stepish and (stripped.endswith(":") or stripped.endswith((".", "!", "?"))):
                    continue
                if not any(stripped.lower() in s.lower() for s in steps):
                    steps.append(stripped)
        return steps

    def generate_code(self, instruction: str, context: str = "") -> str:
        prompt = f"Instruction: {instruction}\nContext: {context}"
        return self.complete(prompt, system="You are a code assistant.")
