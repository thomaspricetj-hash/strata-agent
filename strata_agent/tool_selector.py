"""Professional tool selection with multi-layered skill index."""
from typing import List, Dict, Any
from .skill_index import SkillIndex
from .plugins.skills_plugin import SkillsPlugin

class ToolSelector:
    def __init__(self):
        self.plugin = SkillsPlugin()
        self.index = self.plugin.skill_index
        if not self.index:
            self.index = SkillIndex()

    def select_tools(self, task: str, max_tools: int = 3) -> List[Dict[str, Any]]:
        """Select best tools for task based on relevance and professionalism."""
        # Primary lookup via multi-layered index
        matches = self.index.lookup(task, top_k=max_tools * 2)
        # Score for professionalism: prefer skills with handlers, recent usage, keyword overlap
        scored = []
        task_tokens = set(task.lower().split())
        for meta in matches:
            skill_id = meta.get("skill_id", "")
            keywords = set(" ".join(meta.get("keywords", [])).lower().split())
            overlap = len(task_tokens & keywords)
            # Recency bonus
            recency = 1.0 if skill_id in self.index.recent_window else 0.0
            # Professionalism heuristic: prefer skills with descriptive name and handler
            professionalism = 1.0 if meta.get("handler") else 0.0
            score = overlap * 2 + recency + professionalism
            scored.append((score, meta))
        scored.sort(key=lambda x: x[0], reverse=True)
        # Deduplicate and return top
        seen = set()
        result = []
        for score, meta in scored:
            sid = meta.get("skill_id")
            if sid and sid not in seen:
                seen.add(sid)
                result.append(meta)
                if len(result) >= max_tools:
                    break
        return result

    def plan_with_tools(self, task: str) -> str:
        tools = self.select_tools(task)
        if not tools:
            return "No suitable tools found."
        lines = [f"Professional tool plan for: {task}", ""]
        for i, meta in enumerate(tools, 1):
            name = meta.get("name", meta.get("skill_id"))
            desc = meta.get("description", "")
            lines.append(f"{i}. {name} – {desc}")
        return "\n".join(lines)
