"""Multi-layered memory with fixed-size layers, depth growth, sliding windows and cross-connect linking."""
from pathlib import Path
from collections import deque
from typing import List, Dict, Any
import hashlib
from .memory import Memory
from .index import MultiLayeredIndex

def _hash_item(item: Any) -> str:
    s = str(item)
    return hashlib.sha256(s.encode()).hexdigest()[:16]

class LayeredMemory:
    def __init__(self, base_path: Path, layer_size: int = 50, compressor=None):
        self.base_path = Path(base_path)
        # Adaptive layer size based on memory restraints if default used
        if layer_size == 50:
            try:
                import psutil
                avail = psutil.virtual_memory().available
                # Heuristic: ~2KB per entry, target ~0.5% of RAM for layer window
                est_size = max(10, min(500, int(avail * 0.005 / 2048)))
                layer_size = est_size if est_size > 0 else 50
            except Exception:
                layer_size = 50
        self.layer_size = layer_size
        self.compressor = compressor
        self.layers: List[Memory] = []
        self.windows: List[deque] = []
        self.links: List[set] = []
        self._window_seen: List[set] = []
        self.index = MultiLayeredIndex(layer_size=layer_size)
        self._load_existing_layers()
        if not self.layers:
            self._init_layer(0)
        self._rebuild_links()
        self._aggregate_data()
    
    def _load_existing_layers(self):
        """Load existing layer files for long-lived persistence."""
        import re
        base_dir = self.base_path.parent
        base_name = self.base_path.name
        # Regex to match base_name.layer<idx>.json or base_name.layer<idx>.json.bfls
        pattern = re.compile(rf"^{re.escape(base_name)}\.layer(\d+)\.json(?:\.bfls)?$")
        candidates = []
        for p in base_dir.iterdir():
            if not p.is_file():
                continue
            m = pattern.match(p.name)
            if not m:
                continue
            try:
                idx = int(m.group(1))
                # Normalize path to .json base for Memory loader
                json_path = p
                if p.suffix == '.bfls':
                    # Memory expects .json path, it will find .bfls sibling
                    json_path = p.with_suffix('')
                # Ensure json_path ends with .json
                if not json_path.name.endswith('.json'):
                    json_path = json_path.with_suffix('.json')
                candidates.append((idx, json_path))
            except Exception:
                continue
        candidates.sort(key=lambda x: x[0])
        for idx, p in candidates:
            try:
                mem = Memory(p, compressor=self.compressor)
                self.layers.append(mem)
                self.windows.append(deque(maxlen=self.layer_size))
                self.links.append(set())
                self._window_seen.append(set())
            except Exception:
                # Skip unloadable layers
                continue
        # If layers loaded, ensure they are in order
        if self.layers:
            # Already loaded
            return
        # No layers found, will init later
    
    def _init_layer(self, idx: int):
        path = self.base_path.with_name(f"{self.base_path.name}.layer{idx}.json")
        mem = Memory(path, compressor=self.compressor)
        self.layers.append(mem)
        self.windows.append(deque(maxlen=self.layer_size))
        self.links.append(set())
        self._window_seen.append(set())
    
    def _rebuild_links(self):
        """Create cross-connect links between adjacent layers."""
        n = len(self.layers)
        self.links = [set() for _ in range(n)]
        for i in range(n):
            if i > 0:
                self.links[i].add(i - 1)
                self.links[i - 1].add(i)
            # Optional: link to next next for richer connectivity
            if i + 2 < n:
                self.links[i].add(i + 2)
                self.links[i + 2].add(i)
    
    def _aggregate_data(self):
        agg = {"tasks": [], "plans": [], "decisions": [], "file_changes": [], "repo_snapshots": []}
        for mem in self.layers:
            for k in agg:
                agg[k].extend(mem.data.get(k, []))
        self.data = agg
    
    def _ensure_layer(self):
        last = self.layers[-1]
        total = sum(len(v) for v in last.data.values() if isinstance(v, list))
        if total >= self.layer_size:
            new_idx = len(self.layers)
            self._init_layer(new_idx)
            self._rebuild_links()
    
    def _append_window(self, layer_idx: int, item: Any):
        """Append to window with deduplication and eviction."""
        h = _hash_item(item)
        seen = self._window_seen[layer_idx]
        if h in seen:
            return False
        # Remove old hashes if evicted
        # deque doesn't expose eviction, so we manage seen lazily
        self.windows[layer_idx].append(item)
        seen.add(h)
        return True
    
    def _propagate(self, src_idx: int, summary: Dict):
        """Cross-connect propagation to linked layers with dedupe."""
        for dst_idx in self.links[src_idx]:
            # Only propagate to layers with lower or equal index to avoid cycles?
            # Allow bidirectional but dedupe prevents loops
            if self._append_window(dst_idx, summary):
                # Recursive propagation limited to one hop to avoid explosion
                pass
    
    def _relay_window(self, layer_idx: int):
        """Relay summary to linked layers via sliding window with dedupe and compression."""
        if not self.windows[layer_idx]:
            return
        # Build compressed summary of recent window items
        recent = list(self.windows[layer_idx])[-5:]
        # Simple summary compression: keep only hashes and types
        summary = {
            "layer": layer_idx,
            "count": len(self.windows[layer_idx]),
            "recent_types": [list(item.keys())[0] if isinstance(item, dict) else "item" for item in recent],
            "hashes": [_hash_item(it) for it in recent]
        }
        self._propagate(layer_idx, summary)
    
    def _record_to_layer(self, op_name: str, payload: Any):
        self._ensure_layer()
        layer_idx = len(self.layers) - 1
        # Dispatch based on op_name via dynamic call
        method = getattr(self.layers[layer_idx], op_name)
        method(*payload if isinstance(payload, tuple) else (payload,))
        # Window update with dedupe
        self._append_window(layer_idx, {"op": op_name, "data": payload})
        self._aggregate_data()
        self._relay_window(layer_idx)
    
    def add_task(self, task: str):
        self._ensure_layer()
        layer_idx = len(self.layers) - 1
        self.layers[layer_idx].add_task(task)
        self._append_window(layer_idx, {"task": task})
        self.index.index_document(_hash_item(task), task, {"type": "task"})
        self._aggregate_data()
        self._relay_window(layer_idx)
    
    def add_plan(self, plan: list):
        self._ensure_layer()
        layer_idx = len(self.layers) - 1
        self.layers[layer_idx].add_plan(plan)
        self._append_window(layer_idx, {"plan": plan})
        self.index.index_document(_hash_item(str(plan)), str(plan), {"type": "plan"})
        self._aggregate_data()
        self._relay_window(layer_idx)
    
    def add_decision(self, decision: str, reason: str):
        self._ensure_layer()
        layer_idx = len(self.layers) - 1
        self.layers[layer_idx].add_decision(decision, reason)
        self._append_window(layer_idx, {"decision": decision, "reason": reason})
        self.index.index_document(_hash_item(decision+reason), f"{decision} {reason}", {"type": "decision"})
        self._aggregate_data()
        self._relay_window(layer_idx)
    
    def record_change(self, file_path: str, change_type: str, diff: str = ""):
        self._ensure_layer()
        layer_idx = len(self.layers) - 1
        self.layers[layer_idx].record_change(file_path, change_type, diff)
        self._append_window(layer_idx, {"file": file_path, "type": change_type})
        self.index.index_document(_hash_item(file_path+change_type), f"{file_path} {change_type} {diff}", {"type": "change"})
        self._aggregate_data()
        self._relay_window(layer_idx)
    
    def snapshot_repo(self, snapshot: dict):
        self._ensure_layer()
        layer_idx = len(self.layers) - 1
        self.layers[layer_idx].snapshot_repo(snapshot)
        self._append_window(layer_idx, {"snapshot": True})
        self.index.index_document(_hash_item(str(snapshot)), str(snapshot), {"type": "snapshot"})
        self._aggregate_data()
        self._relay_window(layer_idx)
    
    def get_recent_tasks(self, n: int = 5):
        return self.data.get("tasks", [])[-n:]
    
    def search_memory(self, query: str) -> Dict[str, list]:
        # Fast path via multi-layered index
        indexed = self.index.search(query, max_results=500)
        results = {"tasks": [], "decisions": [], "file_changes": []}
        # Map indexed docs to result buckets by type
        for doc in indexed:
            typ = doc.get("meta", {}).get("type")
            text = doc.get("text", "")
            if typ == "task":
                results["tasks"].append({"task": text})
            elif typ == "decision":
                results["decisions"].append({"decision": text})
            elif typ == "change":
                results["file_changes"].append({"change": text})
        # Fallback to full scan if index yields nothing
        if not any(results.values()):
            for mem in self.layers:
                res = mem.search_memory(query)
                for k in results:
                    results[k].extend(res.get(k, []))
        return results
    
    def get_all_tasks(self) -> List[Dict]:
        return self.data.get("tasks", [])
    
    def stats(self) -> Dict:
        return {
            "num_layers": len(self.layers),
            "layer_size": self.layer_size,
            "links": [list(s) for s in self.links],
            "index": self.index.stats(),
            "layers": [
                {
                    "layer": i,
                    "tasks": len(m.data.get("tasks", [])),
                    "plans": len(m.data.get("plans", [])),
                    "decisions": len(m.data.get("decisions", [])),
                    "file_changes": len(m.data.get("file_changes", [])),
                    "window_len": len(self.windows[i]),
                }
                for i, m in enumerate(self.layers)
            ]
        }
    
    def search(self, query: str) -> List[Dict]:
        results = []
        for mem in self.layers:
            res = mem.search_memory(query)
            results.append(res)
        return results
