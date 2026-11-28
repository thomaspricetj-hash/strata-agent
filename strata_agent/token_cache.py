"""Token reuse cache to avoid duplication across agents."""
import hashlib
from typing import Dict, List, Optional

class TokenCache:
    def __init__(self):
        self._store: Dict[str, str] = {}
        self._refs: Dict[str, int] = {}
    
    def _hash(self, text: str) -> str:
        return hashlib.sha256(text.encode()).hexdigest()[:16]
    
    def store(self, text: str) -> str:
        h = self._hash(text)
        if h not in self._store:
            self._store[h] = text
            self._refs[h] = 0
        self._refs[h] += 1
        return h
    
    def retrieve(self, h: str) -> Optional[str]:
        return self._store.get(h)
    
    def get_reference(self, text: str) -> str:
        return self._hash(text)
    
    def exists(self, text: str) -> bool:
        return self._hash(text) in self._store
    
    def stats(self) -> Dict:
        total_chars = sum(len(v) for v in self._store.values())
        return {
            "unique_chunks": len(self._store),
            "total_chars": total_chars,
            "references": sum(self._refs.values())
        }
