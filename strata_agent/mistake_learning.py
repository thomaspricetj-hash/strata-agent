"""
Production-grade mistake learning for Strata Agent.
Records mistakes, analyzes root causes, and prevents repeat errors.
"""
from pathlib import Path
import json, time, hashlib, re
from collections import defaultdict
from typing import Dict, Any

MISTAKE_DB = Path("D:/agent/data/mistake_db.json")
MISTAKE_INDEX = defaultdict(list)

class MistakeLearning:
    def __init__(self):
        self.lock = __import__('threading').Lock()
        self.db = self._load()
        self.pattern_cache = {}

    def _load(self):
        if MISTAKE_DB.exists():
            try:
                data = json.loads(MISTAKE_DB.read_text(encoding='utf-8'))
                return data
            except Exception:
                return {"mistakes": [], "avoidance_rules": {}}
        return {"mistakes": [], "avoidance_rules": {}}

    def _save(self):
        with self.lock:
            MISTAKE_DB.write_text(json.dumps(self.db), encoding='utf-8')

    def _fingerprint(self, task: str, skill_id: str, error: str) -> str:
        # Create stable fingerprint for mistake pattern
        text = f"{skill_id}::{task}::{error[:200]}"
        return hashlib.sha256(text.encode()).hexdigest()[:16]

    def record_mistake(self, task: str, skill_id: str, error: str, context: str = "") -> str:
        fp = self._fingerprint(task, skill_id, error)
        entry = {
            "id": fp,
            "ts": time.time(),
            "task": task,
            "skill_id": skill_id,
            "error": error,
            "context": context[:1000],
            "count": 1
        }
        # Merge duplicates
        for m in self.db["mistakes"]:
            if m["id"] == fp:
                m["count"] += 1
                m["last_seen"] = time.time()
                self._save()
                return fp
        self.db["mistakes"].append(entry)
        # Generate avoidance rule
        rule = self._generate_avoidance_rule(entry)
        self.db["avoidance_rules"][fp] = rule
        self._save()
        return fp

    def _generate_avoidance_rule(self, entry: Dict[str, Any]) -> Dict[str, Any]:
        error = entry["error"].lower()
        skill_id = entry["skill_id"]
        rule = {"skill_id": skill_id, "avoid_keywords": []}
        # Heuristic classification
        if "syntax" in error or "parse" in error:
            rule["avoid_keywords"].append("syntax_error")
            rule["suggestion"] = "Validate syntax with ast.parse before edit"
        elif "file not found" in error:
            rule["avoid_keywords"].append("missing_file")
            rule["suggestion"] = "Check Path.exists() before file operations"
        elif "permission" in error:
            rule["avoid_keywords"].append("permission_denied")
            rule["suggestion"] = "Check write permissions before edit"
        elif "timeout" in error:
            rule["avoid_keywords"].append("timeout")
            rule["suggestion"] = "Increase timeout or retry with backoff"
        else:
            rule["suggestion"] = "General: log context and retry with fallback"
        return rule

    def check_avoidance(self, task: str, skill_id: str) -> Dict[str, Any] | None:
        # Check if similar mistake exists
        for m in self.db["mistakes"]:
            if m["skill_id"] != skill_id:
                continue
            # Simple similarity: task contains key words from past mistake
            past_task = m["task"].lower()
            if any(kw in task.lower() for kw in past_task.split()[:5]):
                rule = self.db["avoidance_rules"].get(m["id"])
                if rule:
                    return {
                        "mistake_id": m["id"],
                        "suggestion": rule.get("suggestion", "Avoid repeat"),
                        "count": m["count"]
                    }
        return None

    def get_stats(self) -> Dict[str, Any]:
        mistakes = self.db["mistakes"]
        by_skill = defaultdict(int)
        for m in mistakes:
            by_skill[m["skill_id"]] += m["count"]
        return {
            "total_mistakes": len(mistakes),
            "total_occurrences": sum(m["count"] for m in mistakes),
            "by_skill": dict(by_skill)
        }

    def should_skip_skill(self, task: str, skill_id: str) -> bool:
        # If mistake occurred >3 times recently, skip or use fallback
        for m in self.db["mistakes"]:
            if m["skill_id"] == skill_id and m["count"] >= 3:
                # Check recency
                if time.time() - m.get("ts", 0) < 86400 * 7:  # within week
                    return True
        return False
