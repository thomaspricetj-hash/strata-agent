"""Project mapping and grouped planning for Strata Agent."""
from pathlib import Path
from typing import Dict, List, Set, Any
import json
import ast
from collections import defaultdict

import logging

logger = logging.getLogger(__name__)


class FileNode:
    def __init__(self, path: Path):
        self.path = path
        self.name = path.name
        self.ext = path.suffix.lower()
        self.imports: Set[Path] = set()
        self.imported_by: Set[Path] = set()
        self.size = 0
        self.type = "file"

    def to_dict(self):
        return {
            "path": str(self.path),
            "name": self.name,
            "ext": self.ext,
            "size": self.size,
            "imports": [str(p) for p in self.imports]
        }

class ProjectMap:
    """
    Maps project structure into modules, dependencies and planning groups.
    Used to gather thoughts and group planning by impact.
    """
    def __init__(self, workspace: Path):
        self.workspace = Path(workspace)
        self.nodes: Dict[Path, FileNode] = {}
        self.modules: Dict[str, List[Path]] = defaultdict(list)
        self.groups: Dict[str, List[Path]] = defaultdict(list)

    def build(self):
        # Discover source files
        for p in self.workspace.rglob("*"):
            if not p.is_file():
                continue
            if p.suffix.lower() in {".py", ".js", ".ts", ".tsx", ".jsx", ".go", ".rs", ".java", ".c", ".cpp", ".h"}:
                node = FileNode(p)
                try:
                    node.size = p.stat().st_size
                except Exception:
                    logger.debug(f"ProjectMap file size failed for {p}", exc_info=True)
                self.nodes[p] = node
                # Module grouping by top-level folder
                parts = p.relative_to(self.workspace).parts
                if len(parts) > 1:
                    module = parts[0]
                else:
                    module = "root"
                self.modules[module].append(p)

        # AST-based import analysis for Python files
        for path, node in self.nodes.items():
            if path.suffix.lower() != ".py":
                continue
            try:
                source = path.read_text(encoding="utf-8", errors="ignore")
                tree = ast.parse(source, filename=str(path))
                for n in ast.walk(tree):
                    if isinstance(n, ast.Import):
                        for alias in n.names:
                            mod = alias.name.split(".")[0]
                            node.imports.add(Path(mod))
                    elif isinstance(n, ast.ImportFrom):
                        mod = n.module.split(".")[0] if n.module else ""
                        if mod:
                            node.imports.add(Path(mod))
            except Exception:
                # Fallback to simple line parsing
                try:
                    text = path.read_text(encoding="utf-8", errors="ignore")
                    for line in text.splitlines():
                        line = line.strip()
                        if line.startswith("import ") or line.startswith("from "):
                            parts = line.split()
                            if len(parts) >= 2:
                                mod = parts[1].split(".")[0]
                                node.imports.add(Path(mod))
                except Exception:
                    continue

        # Build reverse links
        for node in self.nodes.values():
            for imp in node.imports:
                # Find matching node by name
                for candidate in self.nodes:
                    if candidate.name.startswith(imp.stem) or imp.stem in candidate.name:
                        node.imported_by.add(candidate)
                        # Already tracked

        self._group_by_impact()
        return self

    def _group_by_impact(self):
        # Group files by module and by extension
        for module, files in self.modules.items():
            self.groups[f"module:{module}"].extend(files)
        # Group by file type
        ext_groups = defaultdict(list)
        for path, node in self.nodes.items():
            ext_groups[node.ext].append(path)
        for ext, files in ext_groups.items():
            self.groups[f"type:{ext}"].extend(files)
        # Group by size buckets
        small, medium, large = [], [], []
        for path, node in self.nodes.items():
            if node.size < 10_000:
                small.append(path)
            elif node.size < 100_000:
                medium.append(path)
            else:
                large.append(path)
        self.groups["size:small"] = small
        self.groups["size:medium"] = medium
        self.groups["size:large"] = large

    def summary(self) -> Dict[str, Any]:
        return {
            "workspace": str(self.workspace),
            "file_count": len(self.nodes),
            "modules": {k: len(v) for k, v in self.modules.items()},
            "groups": {k: len(v) for k, v in self.groups.items()},
            "top_files": [str(p) for p in sorted(self.nodes.keys(), key=lambda x: self.nodes[x].size, reverse=True)[:10]]
        }

    def planning_map(self, focus_files: List[Path] = None) -> Dict[str, Any]:
        """
        Produce a grouped planning map for the agent to gather thoughts.
        Returns modules, dependencies, and impact groups.
        """
        if focus_files is None:
            focus_files = list(self.nodes.keys())[:50]
        # Build dependency subgraph
        dep_graph = {}
        for f in focus_files:
            node = self.nodes.get(f)
            if node:
                dep_graph[str(f)] = [str(p) for p in node.imports]
        return {
            "summary": self.summary(),
            "modules": dict(self.modules),
            "groups": {k: [str(p) for p in v[:20]] for k, v in self.groups.items()},
            "dependency_subgraph": dep_graph,
            "project_tree": self.project_tree()
        }

    def project_tree(self, max_depth: int = 4) -> str:
        """Return a visual project tree for quick orientation."""
        lines = []
        def walk(current: Path, prefix: str, depth: int):
            if depth > max_depth:
                return
            try:
                items = sorted(current.iterdir(), key=lambda p: (not p.is_dir(), p.name.lower()))
            except PermissionError:
                return
            for i, item in enumerate(items):
                is_last = i == len(items) - 1
                connector = "└── " if is_last else "├── "
                lines.append(f"{prefix}{connector}{item.name}{'/' if item.is_dir() else ''}")
                if item.is_dir():
                    new_prefix = prefix + ("    " if is_last else "│   ")
                    walk(item, new_prefix, depth + 1)
        lines.append(f"{self.workspace.name}/")
        walk(self.workspace, "", 0)
        return "\n".join(lines)

    def to_json(self) -> str:
        return json.dumps(self.summary(), indent=2)
