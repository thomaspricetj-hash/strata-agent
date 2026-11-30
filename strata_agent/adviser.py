"""Session adviser that reads whole session history on each tool call/result."""

from pathlib import Path
from typing import Dict, Any
import logging

logger = logging.getLogger("strata_agent.adviser")

class SessionAdviser:
    def __init__(self, session_log_dir: Path | None = None, max_history_chars: int = 200_000, llm_model: str | None = None, llm_provider: str = "claude", adviser_layers: int = 2, window_size: int = 5):
        self.session_log_dir = Path(session_log_dir) if session_log_dir else Path("logs")
        self.max_history_chars = max_history_chars
        self._cache = {}
        self.llm_model = llm_model
        self.llm_provider = llm_provider
        self._llm_client = None
        if llm_model:
            from .llm_client import LLMClient
            self._llm_client = LLMClient(provider=llm_provider, model=llm_model)
        # Speed treatment: token cache + index like main agents
        from .layered_token_cache import LayeredTokenCache
        from .index import MultiLayeredIndex
        from collections import deque
        self.token_cache = LayeredTokenCache(layer_size=10)
        self.index = MultiLayeredIndex(layer_size=10)
        # Multilayered sliding window for adviser
        self.adviser_layers = max(1, adviser_layers)
        self.window_size = window_size
        self.windows = [deque(maxlen=window_size) for _ in range(max(0, self.adviser_layers - 1))]
        # Helper for token hashing
        self._hash = self.token_cache._hash
        # Lazy history cache
        self._history_cache = {"mtimes": {}, "content": ""}

    def relay_up(self, layer_idx: int, message: str):
        if layer_idx < len(self.windows):
            h = self.token_cache._hash(message)
            self.windows[layer_idx].append(h)

    def relay_down(self, layer_idx: int) -> str:
        if layer_idx > 0:
            window = self.windows[layer_idx - 1]
            texts = []
            for h in window:
                txt = self.token_cache.retrieve(h)
                if txt:
                    texts.append(txt)
            return "\n".join(texts)
        return ""

    def _load_session_history(self) -> str:
        """Load whole session history from logs directory with lazy mtime cache."""
        if not self.session_log_dir.exists():
            return ""
        try:
            files = sorted(self.session_log_dir.glob("*.log"))
            if not files:
                return ""
            # Check mtimes for lazy reload
            mtimes_changed = False
            for f in files:
                try:
                    mtime = f.stat().st_mtime
                    if self._history_cache["mtimes"].get(str(f)) != mtime:
                        mtimes_changed = True
                        break
                except Exception:
                    mtimes_changed = True
                    break
            if not mtimes_changed and self._history_cache["content"]:
                return self._history_cache["content"]
            # Rebuild content
            parts = []
            total = 0
            new_mtimes = {}
            for f in files:
                try:
                    mtime = f.stat().st_mtime
                    new_mtimes[str(f)] = mtime
                    txt = f.read_text(encoding="utf-8", errors="ignore")
                    parts.append(f"\n--- {f.name} ---\n{txt}")
                    total += len(txt)
                    if total > self.max_history_chars:
                        break
                except Exception:
                    continue
            content = "".join(parts)
            self._history_cache["mtimes"] = new_mtimes
            self._history_cache["content"] = content
            return content
        except Exception as e:
            logger.debug(f"Adviser load history failed: {e}")
            return ""

    def advise(self, current_task: str, tool_call: str | None = None, tool_result: str | None = None) -> str:
        """Read whole session and return advisory note."""
        history = self._load_session_history()
        # Speed: token-cache dedupe for identical inputs
        import hashlib
        cache_key_raw = f"{current_task}|{tool_call}|{tool_result or ''}|{hashlib.sha256(history.encode()).hexdigest()[:8]}"
        cache_h = self.token_cache._hash(cache_key_raw)
        cached = self.token_cache.retrieve(cache_h)
        if cached:
            return cached
        # If LLM model is configured, use it for faster, context-aware advice
        if self._llm_client:
            prompt = (
                f"Current task: {current_task}\n"
                f"Tool call: {tool_call or 'none'}\n"
                f"Tool result size: {len(tool_result or '')} chars\n"
                f"Recent session history excerpt:\n{history[-4000:]}\n"
                "Provide a concise advisory note: risks, suggested next step, and whether sub-agent fan-out is appropriate."
            )
            try:
                advice = self._llm_client.complete(prompt, system="You are a senior engineering adviser. Be brief.")
                # Cache and index for speed
                self.token_cache.store(advice)
                try:
                    doc_id = hashlib.sha256(advice.encode()).hexdigest()[:8]
                    self.index.index_document(doc_id, advice, {"type": "adviser", "task": current_task})
                except Exception:
                    logger.debug("Adviser index update failed", exc_info=True)
                return advice
            except Exception as e:
                logger.debug(f"LLM adviser failed: {e}")
        # Fallback heuristic
        notes = []
        if "error" in history.lower() or "exception" in history.lower():
            notes.append("Session history shows errors; consider reviewing recent failures before proceeding.")
        if tool_call and "edit_file" in tool_call.lower():
            notes.append("File edit requested; ensure changes are minimal and validated.")
        if tool_result and len(tool_result) > 10000:
            notes.append("Tool result is large; consider summarising before next step.")
        t = current_task.lower()
        if any(k in t for k in ["lint", "format", "test", "validate"]):
            notes.append("Simple work detected; sub-agent fan-out may be appropriate.")
        if not notes:
            notes.append("No immediate risks detected; continue with current plan.")
        advice = f"Adviser note for task: {current_task}\n" + "\n".join(f"- {n}" for n in notes)
        # Store in token cache and index for speed reuse
        self.token_cache.store(advice)
        try:
            doc_id = hashlib.sha256(advice.encode()).hexdigest()[:8]
            self.index.index_document(doc_id, advice, {"type": "adviser", "task": current_task})
        except Exception:
            logger.debug("Adviser index update failed", exc_info=True)
        return advice

    def advise_with_context(self, context: Dict[str, Any]) -> str:
        """Convenience wrapper for full context dict."""
        task = context.get("task", "")
        tool_call = context.get("tool_call")
        tool_result = context.get("tool_result")
        return self.advise(task, tool_call, tool_result)
