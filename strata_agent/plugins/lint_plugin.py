"""Example lint plugin."""
import ast
from pathlib import Path
from typing import Dict, List

from strata_agent.plugins import BasePlugin


class LintPlugin(BasePlugin):
    name = "lint"

    def execute(self, context: dict) -> dict:
        workspace = context.get("workspace")
        issues: List[Dict] = []
        linted_files = 0
        if not workspace:
            return {"linted_files": 0, "issues": []}

        root = Path(workspace)
        paths = sorted(root.rglob("*.py")) if root.is_dir() else []
        for path in paths:
            if not path.is_file():
                continue
            try:
                source = path.read_text(encoding="utf-8", errors="ignore")
            except Exception as exc:
                issues.append({"file": str(path), "line": 0, "severity": "error", "message": f"Unreadable file: {exc}"})
                continue
            try:
                tree = ast.parse(source, filename=str(path))
            except SyntaxError as exc:
                issues.append({"file": str(path), "line": exc.lineno or 1, "severity": "error", "message": f"SyntaxError: {exc.msg}"})
                continue
            linted_files += 1
            issues.extend(self._unused_imports(path, tree, source))

        return {"linted_files": linted_files, "issues": issues}

    @staticmethod
    def _unused_imports(path: Path, tree: ast.Module, source: str) -> List[Dict]:
        issues: List[Dict] = []
        imported: Dict[str, int] = {}
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    name = alias.asname or alias.name.split(".")[0]
                    imported.setdefault(name, node.lineno)
            elif isinstance(node, ast.ImportFrom):
                for alias in node.names:
                    name = alias.asname or alias.name
                    imported.setdefault(name, node.lineno)

        used = set()

        class Collector(ast.NodeVisitor):
            def visit_Name(self, node):
                if isinstance(node.ctx, ast.Load):
                    used.add(node.id)
                self.generic_visit(node)

            def visit_Attribute(self, node):
                self.generic_visit(node)
                if isinstance(node.value, ast.Name):
                    used.add(node.value.id)

        Collector().visit(tree)
        for name, lineno in imported.items():
            if name in ("annotations", "typing"):
                continue
            if name not in used:
                issues.append({
                    "file": str(path),
                    "line": lineno,
                    "severity": "warning",
                    "message": f"Unused import: {name}",
                })
        return issues
