"""Compressed multi-layered archive of steps with sliding window index."""
from pathlib import Path
from typing import Dict, Any, List
import json
from collections import deque
from .bfls_compressor import BFLSCompressor
from .layered_memory import LayeredMemory
from .index import MultiLayeredIndex

class StepArchive:
    def __init__(self, archive_path: Path, bfls_exe_path: Path, layer_size: int = 50):
        self.base_path = Path(archive_path)
        self.base_path.parent.mkdir(parents=True, exist_ok=True)
        self.compressor = BFLSCompressor(bfls_exe_path) if bfls_exe_path.exists() else None
        # Multi-layered memory for steps, BFLS compressed
        self.memory = LayeredMemory(self.base_path.with_suffix('.steps.json'), layer_size=layer_size, compressor=self.compressor)
        # Multi-layered index for fast tag-based search
        self.index = MultiLayeredIndex(layer_size=layer_size)
        self._window = deque(maxlen=layer_size)
        # Rehydrate index from existing memory
        for task in self.memory.get_all_tasks():
            # tasks stored as dicts
            if isinstance(task, dict) and 'task' in task:
                sid = task.get('id')
                if sid:
                    self.index.index_document(sid, json.dumps(task), {"type": "step"})
                    self._window.append(sid)
    
    def save_step(self, step_id: str, step_data: Dict[str, Any], tags: List[str] = None) -> Path:
        tags = tags or []
        payload = {"id": step_id, "data": step_data, "tags": tags}
        # Store in layered memory
        self.memory.add_task(payload)
        # Index for fast review
        self.index.index_document(step_id, json.dumps(payload), {"type": "step", "tags": tags})
        self._window.append(step_id)
        return Path(f"step_{step_id}")
    
    def load_step(self, step_id: str) -> Dict[str, Any]:
        # Search layered memory
        for task in self.memory.get_all_tasks():
            if isinstance(task, dict) and task.get('id') == step_id:
                return task.get('data', {})
        return {}
    
    def list_steps(self) -> List[Dict[str, Any]]:
        return self.memory.get_all_tasks()
    
    def search_steps(self, query: str) -> List[Dict[str, Any]]:
        indexed = self.index.search(query, max_results=200)
        results = []
        for doc in indexed:
            sid = doc.get("id")
            for task in self.memory.get_all_tasks():
                if isinstance(task, dict) and task.get('id') == sid:
                    results.append(task)
                    break
        if not results:
            q = query.lower()
            for task in self.memory.get_all_tasks():
                if isinstance(task, dict):
                    if q in json.dumps(task).lower():
                        results.append(task)
        return results
    
    def get_recent(self, n: int = 10) -> List[Dict[str, Any]]:
        recent_ids = list(self._window)[-n:]
        recent = []
        for task in self.memory.get_all_tasks():
            if isinstance(task, dict) and task.get('id') in recent_ids:
                recent.append(task)
        return recent[-n:]
