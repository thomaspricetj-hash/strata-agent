"""Autonomous code editing."""
from pathlib import Path
from typing import List, Tuple
from .tools.file_tools import FileTools
try:
    from .compressed_code_cache import CompressedCodeCache
except ImportError:
    from strata_agent.compressed_code_cache import CompressedCodeCache

class CodeEditor:
    def __init__(self):
        self.file_tools = FileTools()
        self.changes: List[dict] = []
        bfls_path = Path("D:/agent/-BFLS-Bitdrop-fold-layer-slide-main/bfls/target/release/bfls.exe")
        self.code_cache = CompressedCodeCache(bfls_path)
    
    def apply_edit(self, file_path: Path, old_text: str, new_text: str) -> bool:
        success = self.file_tools.edit_file(file_path, old_text, new_text)
        if success:
            # Update compressed cache
            try:
                content = self.code_cache.read(file_path)
                if content is not None:
                    # Simple replace in memory then write via cache
                    if old_text in content:
                        new_content = content.replace(old_text, new_text)
                        self.code_cache.write(file_path, new_content)
            except Exception:
                pass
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
