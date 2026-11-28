"""Code search tools."""
from pathlib import Path

class SearchTools:
    @staticmethod
    def search_code(root: Path, term: str) -> list:
        results = []
        for file_path in Path(root).rglob("*"):
            if file_path.is_file():
                try:
                    content = file_path.read_text(encoding="utf-8", errors="ignore")
                    if term.lower() in content.lower():
                        results.append(str(file_path))
                except:
                    continue
        return results
