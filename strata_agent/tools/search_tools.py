"""Code search tools."""
import logging
from pathlib import Path

logger = logging.getLogger(__name__)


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
                except Exception:
                    logger.debug(f"SearchTools search failed for {file_path}", exc_info=True)
                    continue
        return results
