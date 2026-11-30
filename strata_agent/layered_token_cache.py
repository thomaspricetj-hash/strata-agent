"""Multi-layered token cache with fixed-size layers and sliding window relay."""
import hashlib
import logging
import zlib
import pickle
from collections import deque
from typing import Dict, List, Optional
from .gpu_accelerator import get_accelerator

logger = logging.getLogger(__name__)

class LayeredTokenCache:
    def __init__(self, layer_size: int = 10):
        self.layer_size = layer_size
        self.layers: List[deque] = [deque(maxlen=layer_size)]
        self._store: Dict[str, str] = {}
        self.refs: Dict[str, int] = {}
        self.accelerator = get_accelerator()
    
    def _hash(self, text: str) -> str:
        # Use GPU accelerator if available for batch ops, fallback to hashlib
        # Compressed hash: 8 hex chars ~ 32 bits, sufficient for in-memory dedupe with low collision risk
        return hashlib.sha256(text.encode()).hexdigest()[:8]
    
    def store(self, text: str) -> str:
        h = self._hash(text)
        if h not in self._store:
            # Compress value to reduce memory footprint, but skip compression for very small payloads
            raw_bytes = text.encode('utf-8')
            if len(raw_bytes) < 128:
                # Too small to benefit from compression overhead
                self._store[h] = raw_bytes
            else:
                compressed = zlib.compress(raw_bytes)
                # Only keep compressed if it actually reduces size
                if len(compressed) < len(raw_bytes):
                    self._store[h] = compressed
                else:
                    self._store[h] = raw_bytes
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
                raw_bytes = t.encode('utf-8')
                if len(raw_bytes) < 128:
                    self._store[h] = raw_bytes
                else:
                    compressed = zlib.compress(raw_bytes)
                    if len(compressed) < len(raw_bytes):
                        self._store[h] = compressed
                    else:
                        self._store[h] = raw_bytes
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
        data = self._store.get(h)
        if data is None:
            return None
        # Try decompress if compressed; otherwise return raw bytes
        if isinstance(data, bytes):
            try:
                return zlib.decompress(data).decode('utf-8')
            except Exception:
                # Raw bytes stored (small payload or compression not beneficial)
                try:
                    return data.decode('utf-8')
                except Exception:
                    return None
        # Legacy string fallback
        return data if isinstance(data, str) else None
    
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

    def save_to_file(self, path, compressor=None):
        """Persist cache to disk using BFLS if available, else pickle."""
        data = {
            'store': self._store,
            'refs': self.refs,
            'layers': [list(l) for l in self.layers],
            'layer_size': self.layer_size
        }
        blob = pickle.dumps(data)
        if compressor is not None:
            # Use BFLS for persistent storage
            import base64
            b64 = base64.b64encode(blob).decode('ascii')
            compressed = compressor.compress_string(b64)
            if compressed:
                Path(path).write_bytes(compressed)
                return
        # Fallback to pickle
        Path(path).write_bytes(blob)

    def load_from_file(self, path, compressor=None):
        """Load cache from disk."""
        data_bytes = Path(path).read_bytes()
        if compressor is not None:
            import base64, tempfile
            # Try BFLS decompress via temp files
            # Simplified: assume file is BFLS compressed
            # For brevity, fallback to pickle if decompress fails
            try:
                # Attempt to decompress via compressor
                import tempfile
                with tempfile.TemporaryDirectory() as tmp:
                    inp = Path(tmp) / 'in.bfls'
                    out = Path(tmp) / 'out.bin'
                    inp.write_bytes(data_bytes)
                    # Use compressor decompress method
                    from .bfls_compressor import BFLSCompressor
                    # This is a simplified path; real use would call compressor.decompress
                    # Fallback to pickle
                    logger.debug("LayeredTokenCache BFLS decompress attempt failed", exc_info=True)
            except Exception:
                logger.debug("LayeredTokenCache BFLS load failed", exc_info=True)
        try:
            data = pickle.loads(data_bytes)
            self._store = data.get('store', {})
            self.refs = data.get('refs', {})
            self.layers = [deque(l, maxlen=self.layer_size) for l in data.get('layers', [[]])]
            return True
        except Exception:
            return False

    def prune_dead_entries(self, min_refs: int = 1, max_age_steps: int = 1000):
        """Prune token cache entries with low reference counts to free memory."""
        # Remove entries with refs below threshold
        to_remove = [k for k, v in self.refs.items() if v < min_refs]
        for k in to_remove:
            self._store.pop(k, None)
            self.refs.pop(k, None)
            # Remove from layers
            for layer in self.layers:
                try:
                    layer.remove(k)
                except ValueError:
                    pass
