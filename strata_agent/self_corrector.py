"""Self-correction logic."""
from pathlib import Path
from typing import List, Dict
try:
    from .code_editor import CodeEditor
    from .test_runner import TestRunner
    from .ast_analyzer import ASTAnalyzer
    from .tag_manager import TagManager
except ImportError:
    from strata_agent.code_editor import CodeEditor
    from strata_agent.test_runner import TestRunner
    from strata_agent.ast_analyzer import ASTAnalyzer
    from strata_agent.tag_manager import TagManager

class SelfCorrector:
    def __init__(self):
        self.editor = CodeEditor()
        self.test_runner = TestRunner()
        self.ast_analyzer = ASTAnalyzer()
        self.tag_manager = TagManager()
    
    def correct(self, workspace: Path, failures: List[str]) -> bool:
        """Attempt self-correction with AST heuristics and tagging."""
        corrected = False
        import ast
        
        class NameCollector(ast.NodeVisitor):
            def __init__(self):
                self.defined = set()
                self.used = []
            def visit_FunctionDef(self, node):
                self.defined.add(node.name)
                self.generic_visit(node)
            def visit_ClassDef(self, node):
                self.defined.add(node.name)
                self.generic_visit(node)
            def visit_Name(self, node):
                if isinstance(node.ctx, ast.Load):
                    self.used.append((node.id, node.lineno, node.col_offset))
                self.generic_visit(node)
        
        for failure in failures:
            for py_file in Path(workspace).rglob("*.py"):
                try:
                    analysis = self.ast_analyzer.analyze_file(py_file)
                    if "error" in analysis:
                        continue
                    # AST-based heuristics
                    source = Path(py_file).read_text(encoding='utf-8')
                    tree = ast.parse(source)
                    collector = NameCollector()
                    collector.visit(tree)
                    # Detect undefined names
                    for name, lineno, col in collector.used:
                        if name in ['self', 'True', 'False', 'None']:
                            continue
                        if name not in collector.defined:
                            # Heuristic: maybe missing import
                            tag_id = self.tag_manager.add_tag(
                                str(py_file), line=lineno, col=col,
                                message=f"Undefined name '{name}'",
                                severity="error",
                                suggested_fix=f"# TODO: define or import {name}"
                            )
                            if self.tag_manager.apply_exact_edit(str(py_file), tag_id, f"# TODO: define or import {name}"):
                                corrected = True
                    # Tag import errors from failures
                    if "ModuleNotFoundError" in failure or "ImportError" in failure:
                        tag_id = self.tag_manager.add_tag(
                            str(py_file), line=1, col=0,
                            message=failure,
                            severity="error",
                            suggested_fix="# TODO: fix import"
                        )
                        if self.tag_manager.apply_exact_edit(str(py_file), tag_id, "# TODO: fix import"):
                            corrected = True
                    if "ERROR" in failure.upper():
                        self.tag_manager.add_tag(
                            str(py_file), line=1, col=0,
                            message=failure,
                            severity="warning"
                        )
                except Exception:
                    continue
        return corrected
    
    def run_validation_loop(self, workspace: Path, max_attempts: int = 3) -> Dict:
        """Run tests, self-correct until passing or max attempts."""
        for attempt in range(1, max_attempts + 1):
            result = self.test_runner.run_tests(workspace)
            if result["passed"]:
                return {
                    "attempt": attempt,
                    "passed": True,
                    "result": result
                }
            failures = self.test_runner.parse_failures(result)
            # Try correction
            self.correct(workspace, failures)
        return {
            "attempt": max_attempts,
            "passed": False,
            "result": result,
            "failures": failures
        }
