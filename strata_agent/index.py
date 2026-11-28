"""Multi-layered index with sliding window for fast search."""
from collections import deque, defaultdict
from typing import Dict, List, Set, Any
import re
_TOKEN_RE = re.compile(r"\b\w+\b")

class MultiLayeredIndex:
    """
    Fixed-size layered inverted index with sliding window propagation.
    Improves search speed by indexing per layer and relaying summaries upward.
    """
    def __init__(self, layer_size: int = 50):
        self.layer_size = layer_size
        self.layers: List[Dict[str, Set[str]]] = [defaultdict(set)]
        self.doc_store: List[Dict[str, Any]] = []
        self.windows: List[deque] = [deque(maxlen=layer_size)]
        self._doc_id_counter = 0

    def _tokenize(self, text: str) -> List[str]:
        return _TOKEN_RE.findall(text.lower())

    def _ensure_layer(self):
        last = self.layers[-1]
        # Simple heuristic: if total terms > layer_size * 10, create new layer
        total_terms = sum(len(s) for s in last.values())
        if total_terms > self.layer_size * 10:
            self.layers.append(defaultdict(set))
            self.windows.append(deque(maxlen=self.layer_size))

    def index_document(self, doc_id: str, text: str, metadata: Dict = None):
        self._ensure_layer()
        layer_idx = len(self.layers) - 1
        tokens = self._tokenize(text)
        for token in tokens:
            self.layers[layer_idx][token].add(doc_id)
        self.windows[layer_idx].append(doc_id)
        self.doc_store.append({"id": doc_id, "text": text, "meta": metadata or {}})

    def search(self, query: str, max_results: int = 100) -> List[Dict[str, Any]]:
        tokens = self._tokenize(query)
        if not tokens:
            return []
        # Gather candidate doc ids from all layers
        candidate_sets: List[Set[str]] = []
        for layer in self.layers:
            layer_candidates = None
            for token in tokens:
                ids = layer.get(token, set())
                if layer_candidates is None:
                    layer_candidates = set(ids)
                else:
                    layer_candidates &= ids
            if layer_candidates:
                candidate_sets.append(layer_candidates)
        # Union across layers
        if candidate_sets:
            result_ids = set.union(*candidate_sets)
        else:
            # Fallback to any token match
            result_ids = set()
            for layer in self.layers:
                for token in tokens:
                    result_ids.update(layer.get(token, set()))
        # Retrieve docs
        results = []
        id_to_doc = {d["id"]: d for d in self.doc_store}
        for doc_id in result_ids:
            doc = id_to_doc.get(doc_id)
            if doc:
                results.append(doc)
                if len(results) >= max_results:
                    break
        return results

    def stats(self) -> Dict[str, Any]:
        return {
            "num_layers": len(self.layers),
            "layer_size": self.layer_size,
            "total_docs": len(self.doc_store),
            "terms_per_layer": [len(l) for l in self.layers]
        }
