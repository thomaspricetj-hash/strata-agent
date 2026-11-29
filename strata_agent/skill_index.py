"""Multi-layered sliding-window index for fast skill/tool lookup."""
from collections import deque
from typing import Dict, List, Any
from .index import MultiLayeredIndex

class SkillIndex:
    """
    Multi-layered index with sliding window for skill lookup.
    Skills are indexed by name, description and keywords.
    Lookup is relevance-first with sliding window promotion.
    """
    def __init__(self, layer_size: int = 50):
        self.index = MultiLayeredIndex(layer_size=layer_size)
        self.skill_registry: Dict[str, Dict[str, Any]] = {}
        self.recent_window = deque(maxlen=layer_size)
        self._layer_size = layer_size

    def register_skill(self, skill_id: str, name: str, description: str, keywords: List[str], handler: Any):
        meta = {
            "name": name,
            "description": description,
            "keywords": keywords,
            "handler": handler,
            "skill_id": skill_id
        }
        self.skill_registry[skill_id] = meta
        text = f"{name} {description} " + " ".join(keywords)
        self.index.index_document(skill_id, text, meta)
        self.recent_window.append(skill_id)

    def lookup(self, query: str, top_k: int = 5) -> List[Dict[str, Any]]:
        # Use MultiLayeredIndex search
        results = self.index.search(query, max_results=top_k * 2)
        # Re-rank by keyword overlap and recency
        scored = []
        q_tokens = set(query.lower().split())
        for doc in results:
            sid = doc["id"]
            meta = self.skill_registry.get(sid, {})
            kw = set(" ".join(meta.get("keywords", [])).lower().split())
            overlap = len(q_tokens & kw)
            recency_bonus = 1.0 if sid in self.recent_window else 0.0
            score = overlap + recency_bonus
            scored.append((score, meta))
        scored.sort(key=lambda x: x[0], reverse=True)
        # Promote to recent window
        for score, meta in scored[:top_k]:
            if meta:
                self.recent_window.append(meta.get("skill_id"))
        return [meta for _, meta in scored[:top_k] if meta]

    def stats(self) -> Dict[str, Any]:
        return {
            "registered_skills": len(self.skill_registry),
            "index_stats": self.index.stats(),
            "recent_window_size": len(self.recent_window)
        }

    def build_from_plugin(self, plugin):
        """Auto-register all public skill methods."""
        import inspect
        for name, method in inspect.getmembers(plugin, predicate=inspect.ismethod):
            if name.startswith("_"):
                continue
            # Heuristic: methods with descriptive names
            desc = f"Skill {name}"
            keywords = name.replace("_", " ").split()
            self.register_skill(name, name, desc, keywords, method)
