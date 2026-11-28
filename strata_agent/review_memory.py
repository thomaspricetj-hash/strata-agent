"""Working memory for pre-write code review with layered compression."""
from pathlib import Path
from typing import Dict, Any, List
from .layered_memory import LayeredMemory
from .bfls_compressor import BFLSCompressor

class ReviewMemory:
    """
    Multi-layered sliding window working memory for code review before writes.
    Stores review notes, diffs, and risk assessments with BFLS compression.
    """
    def __init__(self, base_path: Path, compressor=None, layer_size: int = 50):
        self.base_path = Path(base_path)
        self.compressor = compressor
        self.memory = LayeredMemory(self.base_path.with_suffix('.review.json'), layer_size=layer_size, compressor=compressor)
        self.window = []  # recent review items for fast access

    def add_review(self, file_path: str, review: Dict[str, Any]):
        """Add a review entry before writing."""
        entry = {"file": file_path, "review": review}
        self.memory.add_decision(f"review:{file_path}", str(review))
        # Keep sliding window
        self.window.append(entry)
        # Fixed size window
        if len(self.window) > 100:
            self.window = self.window[-100:]
        # Propagate to layered memory for persistence
        self.memory.record_change(file_path, "review", str(review))

    def get_recent_reviews(self, n: int = 10) -> List[Dict[str, Any]]:
        return self.window[-n:]

    def search_reviews(self, query: str) -> List[Dict[str, Any]]:
        # Use layered memory search
        results = self.memory.search_memory(query)
        # Return decisions as reviews
        return results.get("decisions", [])

    def stats(self) -> Dict[str, Any]:
        return self.memory.stats()
