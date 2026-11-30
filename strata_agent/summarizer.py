"""Production-grade summarizer with cheap-model fallback and token budgeting."""

from typing import Optional

import logging

logger = logging.getLogger(__name__)


class Summarizer:
    def __init__(self, model: Optional[str] = None, provider: str = "claude", token_budget: int = 512):
        self.model = model
        self.provider = provider
        self.token_budget = token_budget
        self._llm = None
        if model:
            from .llm_client import LLMClient
            self._llm = LLMClient(provider=provider, model=model)

    @staticmethod
    def _estimate_tokens(text: str) -> int:
        # Rough estimate: ~4 chars per token
        return max(1, len(text) // 4)

    @staticmethod
    def _truncate_to_budget(text: str, budget: int) -> str:
        if Summarizer._estimate_tokens(text) <= budget:
            return text
        # Simple sentence truncation
        sentences = text.split('. ')
        out = []
        tokens = 0
        for s in sentences:
            tokens += Summarizer._estimate_tokens(s)
            if tokens > budget:
                break
            out.append(s)
        return '. '.join(out) + ('.' if out else '')

    def summarize(self, text: str, task_type: str = "general") -> str:
        if not text:
            return ""
        # Token budget enforcement
        if self._estimate_tokens(text) <= self.token_budget:
            # Try cheap LLM summarization
            if self._llm:
                prompt = (
                    f"Summarize the following for a layered agent. Keep it under {self.token_budget} tokens. "
                    f"Task type: {task_type}\n\n{text}"
                )
                try:
                    summary = self._llm.complete(prompt, system="You are a concise summarizer.")
                    if summary and self._estimate_tokens(summary) <= self.token_budget * 1.5:
                        return summary
                except Exception:
                    logger.debug("Summarizer LLM summarize failed", exc_info=True)
            # Fallback heuristic
            return self._truncate_to_budget(text, self.token_budget)
        # Too long, summarize aggressively
        if self._llm:
            prompt = (
                f"Condense the following to ~{self.token_budget} tokens, preserving key decisions and changes. "
                f"Task type: {task_type}\n\n{text}"
            )
            try:
                summary = self._llm.complete(prompt, system="You are a concise summarizer.")
                return summary if summary else self._truncate_to_budget(text, self.token_budget)
            except Exception:
                logger.debug("Summarizer LLM condense failed", exc_info=True)
        return self._truncate_to_budget(text, self.token_budget)
