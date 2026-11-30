"""Compressed multi-layered archive of steps with tokenized tags and ideas."""
from pathlib import Path
from typing import Dict, Any, List
import json
from collections import deque
from .layered_memory import LayeredMemory
from .index import MultiLayeredIndex
from .layered_token_cache import LayeredTokenCache

import logging

logger = logging.getLogger(__name__)


class StepArchive:
    def __init__(self, archive_path: Path, bfls_exe_path: Path, layer_size: int = 50):
        self.base_path = Path(archive_path)
        self.base_path.parent.mkdir(parents=True, exist_ok=True)
        self.memory = LayeredMemory(self.base_path.with_suffix('.steps.json'), layer_size=layer_size, compressor=None)
        self.index = MultiLayeredIndex(layer_size=layer_size)
        self.token_cache = LayeredTokenCache(layer_size=layer_size)
        self._window = deque(maxlen=layer_size)
        self._clusters = {}  # tag -> [step_ids]
    
    def _tokenize(self, text: str) -> str:
        return self.token_cache.store(text)
    
    def save_step(self, step_id: str, step_data: Dict[str, Any], tags: List[str] = None) -> Path:
        tags = tags or []
        # Tokenize tags
        tokenized_tags = [self._tokenize(t) for t in tags]
        # Chunk data for better compression and parallel decode
        data_json = json.dumps(step_data)
        chunk_size = 1024
        data_chunks = [data_json[i:i+chunk_size] for i in range(0, len(data_json), chunk_size)]
        data_tokens = [self._tokenize(c) for c in data_chunks]
        payload = {
            "id": step_id,
            "data_tokens": data_tokens,
            "tags_tokens": tokenized_tags,
            "tags_raw": tags
        }
        # Store payload as string in layered memory
        self.memory.add_task(json.dumps(payload))
        # Index for fast review
        self.index.index_document(step_id, json.dumps(payload), {"type": "step", "tags": tags})
        self._window.append(step_id)
        # Cluster by tags
        for t in tags:
            self._clusters.setdefault(t, []).append(step_id)
        return Path(f"step_{step_id}")
    
    def load_step(self, step_id: str) -> Dict[str, Any]:
        for task_str in self.memory.get_all_tasks():
            try:
                payload = json.loads(task_str) if isinstance(task_str, str) else task_str
                if isinstance(payload, dict) and payload.get('id') == step_id:
                    data_tokens = payload.get('data_tokens', [])
                    chunks = []
                    for t in data_tokens:
                        chunk = self.token_cache.retrieve(t)
                        if chunk:
                            chunks.append(chunk)
                    data_json = ''.join(chunks)
                    return json.loads(data_json)
            except Exception:
                continue
        return {}
    
    def list_steps(self) -> List[Dict[str, Any]]:
        steps = []
        for task_str in self.memory.get_all_tasks():
            try:
                payload = json.loads(task_str) if isinstance(task_str, str) else task_str
                if isinstance(payload, dict):
                    steps.append(payload)
            except Exception:
                logger.debug("StepArchive list_steps failed", exc_info=True)
        return steps
    
    def search_steps(self, query: str) -> List[Dict[str, Any]]:
        # Tokenize query for index search
        q_token = self._tokenize(query)
        indexed = self.index.search(query, max_results=200)
        results = []
        for doc in indexed:
            sid = doc.get("id")
            for task_str in self.memory.get_all_tasks():
                try:
                    payload = json.loads(task_str) if isinstance(task_str, str) else task_str
                    if isinstance(payload, dict) and payload.get('id') == sid:
                        results.append(payload)
                        break
                except Exception:
                    logger.debug("StepArchive search_steps lookup failed", exc_info=True)
        if not results:
            q = query.lower()
            for task_str in self.memory.get_all_tasks():
                try:
                    payload = json.loads(task_str) if isinstance(task_str, str) else task_str
                    if isinstance(payload, dict):
                        # Check tags raw
                        if any(q in t.lower() for t in payload.get('tags_raw', [])):
                            results.append(payload)
                except Exception:
                    logger.debug("StepArchive search_steps fallback failed", exc_info=True)
        return results
    
    def get_recent(self, n: int = 10) -> List[Dict[str, Any]]:
        recent_ids = list(self._window)[-n:]
        recent = []
        for task_str in self.memory.get_all_tasks():
            try:
                payload = json.loads(task_str) if isinstance(task_str, str) else task_str
                if isinstance(payload, dict) and payload.get('id') in recent_ids:
                    recent.append(payload)
            except Exception:
                logger.debug("StepArchive get_recent failed", exc_info=True)
        return recent[-n:]
