"""Multi-cross-layer scratchpad for extended agent context window."""
from collections import deque
from typing import List, Dict, Any
from pathlib import Path
from .layered_token_cache import LayeredTokenCache
from .bfls_compressor import BFLSCompressor
import hashlib

import logging

logger = logging.getLogger(__name__)

def _hash_item(item: str) -> str:
    return hashlib.sha256(item.encode()).hexdigest()[:16]

class ScratchpadManager:
    """
    Multi-layered fixed-size scratchpad with cross-connect sliding windows.
    Extends effective context window by growing in depth and reusing tokens.
    """
    def __init__(self, layer_size: int = 50, base_path: Path = None, compressor=None):
        self.layer_size = layer_size
        self.layers: List[deque] = [deque(maxlen=layer_size)]
        self.links: List[set] = [set()]
        self.token_cache = LayeredTokenCache(layer_size=layer_size)
        self.base_path = Path(base_path) if base_path else None
        self.compressor = compressor
        # Optional persistence path for scratchpad dumps
        self._window_seen = [set() for _ in self.layers]
        self._use_compression = compressor is not None
        # RAM-aware context limits with overflow to disk
        try:
            import psutil
            avail = psutil.virtual_memory().available
        except Exception:
            avail = 256 * 1024 * 1024
        # Heuristic: allow ~0.1% of RAM for in-memory context
        max_chars = int(avail * 0.001)
        # Minimum sensible limits
        max_chars = max(50000, min(max_chars, 10_000_000))
        self.max_context_chars = max_chars
        self.max_context_items = max(50, min(500, int(max_chars / 500)))
        # Overflow spill file
        self._overflow_path = None
        if self.base_path:
            self._overflow_path = self.base_path.with_suffix('.scratchpad_overflow.txt')
        self._overflow_enabled = True

    def _compress(self, text: str) -> bytes:
        if not self._use_compression:
            return text.encode('utf-8')
        # Use BFLS string compression
        data = self.compressor.compress_string(text)
        return data if data else text.encode('utf-8')

    def _decompress(self, data: Any) -> str:
        if not self._use_compression:
            if isinstance(data, bytes):
                return data.decode('utf-8')
            return str(data)
        # Detect if data is compressed bytes
        if isinstance(data, bytes):
            # Try decompress via BFLS
            try:
                dec = self.compressor.decompress_bytes(data)
                if dec:
                    return dec
            except Exception:
                logger.debug("Scratchpad decompression failed", exc_info=True)
            # Fallback
            return data.decode('utf-8', errors='ignore')
        return str(data)

    def _ensure_layer(self):
        last = self.layers[-1]
        if len(last) >= self.layer_size:
            new_layer = deque(maxlen=self.layer_size)
            self.layers.append(new_layer)
            self.links.append(set())
            self._window_seen.append(set())
            idx = len(self.layers) - 1
            # Cross-connect to neighbors
            for i in [idx-1, idx-2]:
                if i >= 0:
                    self.links[idx].add(i)
                    self.links[i].add(idx)
            # Link to next next for richer connectivity
            if idx + 2 < len(self.layers):
                # will be linked when next layers created
                pass

    def _append_window(self, layer_idx: int, item: str) -> bool:
        h = _hash_item(item)
        seen = self._window_seen[layer_idx]
        if h in seen:
            return False
        # Compress thought before storage to increase effective context capacity
        stored = self._compress(item)
        self.layers[layer_idx].append(stored)
        seen.add(h)
        return True

    def _propagate(self, src_idx: int):
        # Propagate compressed summary to linked layers
        if not self.layers[src_idx]:
            return
        recent_raw = list(self.layers[src_idx])[-5:]
        # Decompress for summary building
        recent_texts = [self._decompress(it) for it in recent_raw]
        summary = f"[layer {src_idx} summary] " + " | ".join(recent_texts[:3])
        for dst_idx in self.links[src_idx]:
            self._append_window(dst_idx, summary)

    def append(self, message: str) -> str:
        """Append message to scratchpad with token reuse and cross-connect propagation."""
        # Token deduplication
        h = self.token_cache.store(message)
        # Ensure current layer has capacity
        self._ensure_layer()
        layer_idx = len(self.layers) - 1
        # Store full message in window with dedupe
        self._append_window(layer_idx, message)
        # Propagate summary to linked layers
        self._propagate(layer_idx)
        return h

    def append_batch(self, messages: List[str]) -> List[str]:
        hashes = self.token_cache.store_batch(messages)
        for msg in messages:
            self.append(msg)
        return hashes

    def get_recent(self, n: int = 20) -> List[str]:
        """Get most recent messages across layers, deduped."""
        seen = set()
        out = []
        # Walk from newest layer downwards
        for layer in reversed(self.layers):
            for item in reversed(layer):
                # Decompress on read
                text = self._decompress(item)
                if text not in seen:
                    seen.add(text)
                    out.append(text)
                    if len(out) >= n:
                        return out
        return out

    def build_context(self, max_items: int = 100, max_layers: int = None) -> str:
        """
        Build extended context window by aggregating across layers.
        Uses token reuse and summary compression with RAM-aware limits and overflow-to-disk.
        """
        items = []
        layers_to_scan = self.layers
        if max_layers:
            layers_to_scan = self.layers[-max_layers:]
        for layer in layers_to_scan:
            for it in layer:
                # Decompress on read for context building
                text = self._decompress(it)
                items.append(text)
        # Deduplicate preserving order
        seen = set()
        deduped = []
        for it in items:
            if it not in seen:
                seen.add(it)
                deduped.append(it)
        # Apply RAM-aware limits
        effective_max_items = min(max_items, self.max_context_items)
        selected = deduped[-effective_max_items:]
        # Simple compression: join with separators
        context = "\n---\n".join(selected)
        # Overflow to disk if context too large
        if self._overflow_enabled and len(context) > self.max_context_chars:
            # Spill excess to disk, keep top portion in memory
            if self._overflow_path:
                try:
                    # Keep first N chars in memory, spill rest
                    keep = self.max_context_chars
                    head = context[:keep]
                    tail = context[keep:]
                    # Append tail to overflow file
                    with open(self._overflow_path, 'a', encoding='utf-8') as f:
                        f.write("\n---OVERFLOW---\n" + tail)
                    # Return head with overflow indicator
                    return head + f"\n\n[OVERFLOW: {len(tail)} chars spilled to disk at {self._overflow_path}]"
                except Exception:
                    # Fallback: truncate
                    return context[:self.max_context_chars] + "\n\n[TRUNCATED DUE TO RAM LIMIT]"
            else:
                return context[:self.max_context_chars] + "\n\n[TRUNCATED DUE TO RAM LIMIT]"
        return context

    def stats(self) -> Dict[str, Any]:
        total_items = sum(len(l) for l in self.layers)
        return {
            "num_layers": len(self.layers),
            "layer_size": self.layer_size,
            "total_items": total_items,
            "token_cache": self.token_cache.stats(),
            "links": [list(s) for s in self.links]
        }

    def dump(self, path: Path):
        """Persist scratchpad dump with optional BFLS compression."""
        data = {
            "layers": [list(l) for l in self.layers],
            "token_cache_stats": self.token_cache.stats()
        }
        import json
        json_str = json.dumps(data)
        if self.compressor:
            tmp = path.with_suffix('.tmp')
            tmp.write_text(json_str, encoding='utf-8')
            out = path.with_suffix('.bfls')
            if self.compressor.compress(tmp, out):
                tmp.unlink(missing_ok=True)
                return
        path.write_text(json_str, encoding='utf-8')
