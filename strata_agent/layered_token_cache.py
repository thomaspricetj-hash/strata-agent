"""Multi-layered token cache with fixed-size layers and sliding window relay."""
import hashlib
from collections import deque
from typing import Dict, List, Optional
from .gpu_accelerator import get_accelerator

class LayeredTokenCache:
    def __init__(self, layer_size: int = 10):
        self.layer_size = layer_size
        self.layers: List[deque] = [deque(maxlen=layer_size)]
        self._store: Dict[str, str] = {}
        self.refs: Dict[str, int] = {}
        self.accelerator = get_accelerator()
    
    def _hash(self, text: str) -> str:
        # Use GPU accelerator if available for batch ops, fallback to hashlib
        return hashlib.sha256(text.encode()).hexdigest()[:16]
    
    def store(self, text: str) -> str:
        h = self._hash(text)
        if h not in self._store:
            self._store[h] = text
            self.refs[h] = 0
        self.refs[h] += 1
        
        # Add to first layer, propagate if full
        self._add_to_layers(h)
        return h
    
    def store_batch(self, texts: list) -> list:
        """Batch store with optional GPU acceleration."""
        # Pre-hash batch using accelerator for deterministic IDs
        # Cryptographic hash remains CPU-bound for correctness
        hashes = self.accelerator.hash_batch(texts)
        # Store each text with precomputed hash to avoid double hashing
        for h, t in zip(hashes, texts):
            if h not in self._store:
                self._store[h] = t
                self.refs[h] = 0
            self.refs[h] += 1
            self._add_to_layers(h)
        return hashes
    
    def _add_to_layers(self, h: str):
        # Try to add to first layer, if full, push to next
        for i, layer in enumerate(self.layers):
            if len(layer) < self.layer_size:
                if h not in layer:
                    layer.append(h)
                return
            # Layer full, try next
        # All layers full, create new layer
        new_layer = deque(maxlen=self.layer_size)
        new_layer.append(h)
        self.layers.append(new_layer)
    
    def retrieve(self, h: str) -> Optional[str]:
        return self._store.get(h)
    
    def get_layer_contents(self) -> List[List[str]]:
        return [list(layer) for layer in self.layers]
    
    def stats(self) -> Dict:
        total_chunks = sum(len(l) for l in self.layers)
        return {
            "num_layers": len(self.layers),
            "layer_size": self.layer_size,
            "unique_chunks": len(self._store),
            "stored_in_layers": total_chunks,
            "total_references": sum(self.refs.values())
        }
    
    def sliding_window_view(self, layer_idx: int = 0, window: int = 5) -> List[str]:
        """Get sliding window view of a layer."""
        if layer_idx >= len(self.layers):
            return []
        layer = self.layers[layer_idx]
        items = list(layer)
        return items[-window:]
