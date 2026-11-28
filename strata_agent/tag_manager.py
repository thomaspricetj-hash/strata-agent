"""Tag-based error marking for exact edits."""
from pathlib import Path
from typing import Dict, List, Any
import hashlib

class TagManager:
    def __init__(self):
        self.tags: Dict[str, List[Dict[str, Any]]] = {}
    
    def add_tag(self, file_path: str, line: int, col: int, message: str, severity: str = "error", suggested_fix: str = ""):
        tag = {
            "line": line,
            "col": col,
            "message": message,
            "severity": severity,
            "suggested_fix": suggested_fix,
            "id": hashlib.sha256(f"{file_path}:{line}:{col}:{message}".encode()).hexdigest()[:12]
        }
        self.tags.setdefault(file_path, []).append(tag)
        return tag["id"]
    
    def get_tags(self, file_path: str) -> List[Dict[str, Any]]:
        return self.tags.get(file_path, [])
    
    def clear_tags(self, file_path: str):
        self.tags.pop(file_path, None)
    
    def apply_exact_edit(self, file_path: str, tag_id: str, new_text: str) -> bool:
        """Apply an exact edit based on tag. Returns True if file was modified."""
        tags = self.tags.get(file_path, [])
        tag = next((t for t in tags if t["id"] == tag_id), None)
        if not tag:
            return False
        path = Path(file_path)
        if not path.exists():
            return False
        lines = path.read_text(encoding="utf-8").splitlines(keepends=True)
        line_idx = tag["line"] - 1
        if line_idx < 0 or line_idx >= len(lines):
            return False
        # Simple exact replacement of the whole line
        old_line = lines[line_idx]
        # Preserve line ending
        ending = "\n" if old_line.endswith("\n") else ""
        # Apply suggested fix if provided
        replacement = new_text if new_text else tag.get("suggested_fix", "")
        lines[line_idx] = replacement.rstrip("\n") + ending
        path.write_text("".join(lines), encoding="utf-8")
        # Remove tag after successful edit
        self.tags[file_path] = [t for t in tags if t["id"] != tag_id]
        return True
    
    def summary(self) -> Dict[str, int]:
        return {fp: len(ts) for fp, ts in self.tags.items()}
