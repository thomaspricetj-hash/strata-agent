"""
Production hardening improvements for Strata Agent.
Memory compaction, predictive prefetch, skill versioning, context optimization.
"""
from pathlib import Path
import json, time, hashlib
import logging

logger = logging.getLogger(__name__)

COMPACTION_DB = Path("D:/agent/memory_compaction.json")
PREFETCH_CACHE = Path("D:/agent/prefetch_cache.json")

class MemoryCompactor:
    def __init__(self):
        self.db = self._load()
    
    def _load(self):
        if COMPACTION_DB.exists():
            try:
                return json.loads(COMPACTION_DB.read_text())
            except Exception:
                logger.debug("MemoryCompactor load failed", exc_info=True)
                return {"compacted": []}
        return {"compacted": []}
    
    def compact(self, items: list, threshold: int = 1000):
        # Keep top-k most relevant, archive rest
        if len(items) <= threshold:
            return items
        # Simple relevance: keep recent and high-weight
        kept = items[-threshold:]
        archived = items[:-threshold]
        self.db["compacted"].append({
            "ts": time.time(),
            "archived_count": len(archived)
        })
        COMPACTION_DB.write_text(json.dumps(self.db), encoding='utf-8')
        return kept

class PredictivePrefetcher:
    def __init__(self):
        self.cache = self._load()
    
    def _load(self):
        if PREFETCH_CACHE.exists():
            try:
                return json.loads(PREFETCH_CACHE.read_text())
            except Exception:
                logger.debug("PredictivePrefetcher load failed", exc_info=True)
                return {}
        return {}
    
    def record_pattern(self, task: str, skills_used: list):
        # Learn task -> skills mapping
        key = hashlib.md5(task.lower().encode()).hexdigest()[:8]
        self.cache[key] = skills_used
        PREFETCH_CACHE.write_text(json.dumps(self.cache), encoding='utf-8')
    
    def predict(self, task: str) -> list:
        key = hashlib.md5(task.lower().encode()).hexdigest()[:8]
        return self.cache.get(key, [])

class SkillVersioning:
    def __init__(self, skills_dir: Path = Path("D:/agent/strata_agent/plugins")):
        self.skills_dir = skills_dir
        self.versions = {}
    
    def version_skill(self, skill_file: Path, skill_id: str):
        if not skill_file.exists():
            return None
        content = skill_file.read_text(encoding='utf-8')
        ver = hashlib.sha256(content.encode()).hexdigest()[:12]
        backup = skill_file.with_suffix(f".py.{ver}.bak")
        backup.write_text(content, encoding='utf-8')
        self.versions[skill_id] = ver
        return ver
    
    def rollback(self, skill_file: Path, skill_id: str) -> bool:
        ver = self.versions.get(skill_id)
        if not ver:
            return False
        backup = skill_file.with_suffix(f".py.{ver}.bak")
        if backup.exists():
            backup.read_text(encoding='utf-8')
            skill_file.write_text(backup.read_text(encoding='utf-8'), encoding='utf-8')
            return True
        return False

class ContextOptimizer:
    def __init__(self, max_tokens: int = 8192):
        self.max_tokens = max_tokens
    
    def optimize(self, context: str) -> str:
        # Hierarchical summarization: keep first/last 20% and summarize middle
        tokens = context.split()
        if len(tokens) <= self.max_tokens:
            return context
        keep = self.max_tokens // 2
        head = tokens[:keep//2]
        tail = tokens[-keep//2:]
        middle = tokens[keep//2:-keep//2]
        # Simple summarization: take every 3rd token
        summary = middle[::3]
        optimized = " ".join(head + ["..."] + summary + ["..."] + tail)
        return optimized

# Singleton instances
memory_compactor = MemoryCompactor()
predictive_prefetcher = PredictivePrefetcher()
skill_versioning = SkillVersioning()
context_optimizer = ContextOptimizer()
