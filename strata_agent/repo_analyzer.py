"""Repository analysis tools."""
from pathlib import Path
from typing import Dict, List
from concurrent.futures import ThreadPoolExecutor
from .tools.file_tools import FileTools

class RepoAnalyzer:
    def __init__(self, root: Path):
        self.root = Path(root)
        self.file_tools = FileTools()
    
    def analyze_structure(self) -> Dict:
        dirs, files = self.file_tools.list_dir(self.root)
        structure = {
            "root": str(self.root),
            "directories": [str(d) for d in dirs],
            "files": [str(f) for f in files],
            "has_package_json": (self.root / "package.json").exists(),
            "has_pyproject": (self.root / "pyproject.toml").exists(),
            "has_requirements": (self.root / "requirements.txt").exists(),
            "has_git": (self.root / ".git").exists(),
        }
        return structure
    
    def find_key_files(self) -> Dict[str, List[str]]:
        patterns = {
            "config": ["*.json", "*.toml", "*.yaml", "*.yml", "*.cfg", "*.ini"],
            "tests": ["test_*", "*_test.py", "*test*.js", "*spec*.ts"],
            "docs": ["*.md", "*.rst"],
            "src": ["*.py", "*.ts", "*.js", "*.jsx", "*.tsx"]
        }
        results = {}
        # Parallelize per-category searches
        def search_category(cat_globs):
            files = []
            for glob in cat_globs:
                files.extend([str(p) for p in self.file_tools.find_files(self.root, glob)])
            return files
        with ThreadPoolExecutor() as ex:
            futures = {ex.submit(search_category, globs): cat for cat, globs in patterns.items()}
            for fut in futures:
                cat = futures[fut]
                results[cat] = fut.result()
        return results
    
    def get_file_types(self) -> Dict[str, int]:
        counts = {}
        for file_path in self.root.rglob("*"):
            if file_path.is_file():
                ext = file_path.suffix.lower()
                counts[ext] = counts.get(ext, 0) + 1
        return counts
    
    def summarize(self) -> str:
        struct = self.analyze_structure()
        types = self.get_file_types()
        summary = f"""Repository Analysis for {self.root}
Directories: {len(struct['directories'])}
Files: {len(struct['files'])}
Key indicators:
- package.json: {struct['has_package_json']}
- pyproject.toml: {struct['has_pyproject']}
- requirements.txt: {struct['has_requirements']}
- .git: {struct['has_git']}

Top file types: {dict(list(sorted(types.items(), key=lambda x: x[1], reverse=True))[:5])}
"""
        return summary
