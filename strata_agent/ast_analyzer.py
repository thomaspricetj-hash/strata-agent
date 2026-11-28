"""AST-based code analysis for Python."""
import ast
from pathlib import Path
from typing import List, Dict

class ASTAnalyzer:
    def __init__(self):
        self._cache = {}  # path -> (mtime, result)
    def analyze_file(self, path: Path) -> Dict:
        path = Path(path)
        try:
            mtime = path.stat().st_mtime
        except Exception:
            mtime = None
        cached = self._cache.get(str(path))
        if cached and cached[0] == mtime:
            return cached[1]
        try:
            source = path.read_text(encoding="utf-8")
            tree = ast.parse(source, filename=str(path))
        except Exception as e:
            return {"error": str(e)}
        
        visitor = CodeVisitor()
        visitor.visit(tree)
        result = {
            "file": str(path),
            "functions": visitor.functions,
            "classes": visitor.classes,
            "imports": visitor.imports,
            "issues": visitor.issues
        }
        self._cache[str(path)] = (mtime, result)
        return result

class CodeVisitor(ast.NodeVisitor):
    def __init__(self):
        self.functions = []
        self.classes = []
        self.imports = []
        self.issues = []
    
    def visit_FunctionDef(self, node):
        self.functions.append({
            "name": node.name,
            "lineno": node.lineno,
            "args": [arg.arg for arg in node.args.args]
        })
        self.generic_visit(node)
    
    def visit_ClassDef(self, node):
        self.classes.append({
            "name": node.name,
            "lineno": node.lineno
        })
        self.generic_visit(node)
    
    def visit_Import(self, node):
        for alias in node.names:
            self.imports.append(alias.name)
        self.generic_visit(node)
    
    def visit_ImportFrom(self, node):
        module = node.module or ""
        for alias in node.names:
            self.imports.append(f"{module}.{alias.name}")
        self.generic_visit(node)
    
    def visit_Name(self, node):
        # Simple undefined name detection heuristic
        # Could be expanded
        pass
