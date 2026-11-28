"""Autonomous code editing."""
from pathlib import Path
from typing import List, Tuple
from .tools.file_tools import FileTools

class CodeEditor:
    def __init__(self):
        self.file_tools = FileTools()
        self.changes: List[dict] = []
    
    def apply_edit(self, file_path: Path, old_text: str, new_text: str) -> bool:
        success = self.file_tools.edit_file(file_path, old_text, new_text)
        if success:
            self.changes.append({
                "file": str(file_path),
                "old": old_text,
                "new": new_text
            })
        return success
    
    def create_file(self, file_path: Path, content: str):
        Path(file_path).parent.mkdir(parents=True, exist_ok=True)
        self.file_tools.write_file(file_path, content)
        self.changes.append({
            "file": str(file_path),
            "action": "create",
            "content": content
        })
    
    def get_diff(self) -> str:
        diff_lines = []
        for change in self.changes:
            if "action" in change and change["action"] == "create":
                diff_lines.append(f"CREATE {change['file']}")
            else:
                diff_lines.append(f"EDIT {change['file']}")
        return "\n".join(diff_lines)
