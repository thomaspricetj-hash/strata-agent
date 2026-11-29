"""Project memory system with master-delta."""
from pathlib import Path
from typing import Any, Dict, Optional
import copy
try:
    import orjson as _json
    _json_dumps = lambda o: _json.dumps(o)
    _json_loads = lambda s: _json.loads(s)
except ImportError:
    import json as _json
    _json_dumps = lambda o: _json.dumps(o)
    _json_loads = lambda s: _json.loads(s)

class Memory:
    def __init__(self, memory_file: Path, compressor: Optional[Any] = None):
        self.memory_file = Path(memory_file)
        self.compressor = compressor
        self._master: Dict[str, Any] = {"tasks": [], "plans": [], "decisions": [], "file_changes": [], "repo_snapshots": []}
        self._deltas: list = []
        self._loaded = False
        self._load_file()
        self.data = self._apply_deltas()
    
    def _load_file(self):
        # Try decompress if .bfls exists
        bfls_path = self.memory_file.with_suffix(".json.bfls")
        if bfls_path.exists() and self.compressor:
            tmp = self.memory_file.with_suffix(".json.tmp")
            if self.compressor.decompress(bfls_path, tmp):
                try:
                    raw = _json_loads(tmp.read_text())
                except Exception:
                    raw = {}
                tmp.unlink(missing_ok=True)
            else:
                raw = {}
        elif self.memory_file.exists():
            try:
                raw = _json_loads(self.memory_file.read_text())
            except Exception:
                # Corrupted file, reset
                raw = {}
        else:
            return
        if "master" in raw and "deltas" in raw:
            self._master = raw.get("master", self._master)
            self._deltas = raw.get("deltas", [])
        else:
            # Legacy format: migrate to master-delta
            self._master = raw
            self._deltas = []
        self._loaded = True
    
    def _apply_deltas(self) -> Dict[str, Any]:
        data = copy.deepcopy(self._master)
        for delta in self._deltas:
            op = delta.get("op")
            key = delta.get("key")
            value = delta.get("value")
            if op == "append" and key in data:
                data[key].append(value)
            elif op == "set" and key in data:
                data[key] = value
        return data
    
    def _record_delta(self, op: str, key: str, value: Any):
        self._deltas.append({"op": op, "key": key, "value": value})
        # Update in-memory view incrementally
        if op == "append" and key in self.data:
            self.data[key].append(value)
        elif op == "set" and key in self.data:
            self.data[key] = value
        self.save()
    
    def save(self):
        payload = {"master": self._master, "deltas": self._deltas}
        json_bytes = _json_dumps(payload)
        json_str = json_bytes.decode() if isinstance(json_bytes, bytes) else json_bytes
        if self.compressor:
            # Save compressed .bfls, keep .json as backup
            bfls_path = self.memory_file.with_suffix(".json.bfls")
            tmp_json = self.memory_file.with_suffix(".json.tmp")
            tmp_json.write_text(json_str)
            if self.compressor.compress(tmp_json, bfls_path):
                tmp_json.unlink(missing_ok=True)
                return
        # Fallback to plain json
        self.memory_file.write_text(json_str)
    
    def add_task(self, task: str):
        value = {"task": task}
        self._record_delta("append", "tasks", value)
    
    def add_plan(self, plan: list):
        value = {"plan": plan}
        self._record_delta("append", "plans", value)
    
    def add_decision(self, decision: str, reason: str):
        value = {"decision": decision, "reason": reason}
        self._record_delta("append", "decisions", value)
    
    def record_change(self, file_path: str, change_type: str, diff: str = ""):
        value = {"file": file_path, "type": change_type, "diff": diff}
        self._record_delta("append", "file_changes", value)
    
    def snapshot_repo(self, snapshot: dict):
        self._record_delta("append", "repo_snapshots", snapshot)
    
    def get_recent_tasks(self, n: int = 5):
        return self.data["tasks"][-n:]
    
    def search_memory(self, query: str) -> Dict[str, list]:
        query_lower = query.lower()
        results = {"tasks": [], "decisions": [], "file_changes": []}
        for task in self.data.get("tasks", []):
            if query_lower in str(task).lower():
                results["tasks"].append(task)
        for dec in self.data.get("decisions", []):
            if query_lower in str(dec).lower():
                results["decisions"].append(dec)
        for change in self.data.get("file_changes", []):
            if query_lower in str(change).lower():
                results["file_changes"].append(change)
        return results
