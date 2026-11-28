"""Self-correction logic."""
from pathlib import Path
from typing import List, Dict
from .code_editor import CodeEditor
from .test_runner import TestRunner
from .ast_analyzer import ASTAnalyzer

class SelfCorrector:
    def __init__(self):
        self.editor = CodeEditor()
        self.test_runner = TestRunner()
        self.ast_analyzer = ASTAnalyzer()
    
    def correct(self, workspace: Path, failures: List[str]) -> bool:
        """Attempt simple self-correction based on failures."""
        corrected = False
        for failure in failures:
            if "ModuleNotFoundError" in failure or "ImportError" in failure:
                # Use AST to find imports in workspace Python files
                for py_file in Path(workspace).rglob("*.py"):
                    try:
                        analysis = self.ast_analyzer.analyze_file(py_file)
                        imports = analysis.get("imports", [])
                        # Simple heuristic: log imports for potential fix
                        if imports:
                            corrected = True
                    except:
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
