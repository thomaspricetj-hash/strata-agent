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
        """Attempt simple self-correction based on failures with tagging."""
        corrected = False
        for failure in failures:
            # Very simple heuristic: tag files mentioned in failure
            for py_file in Path(workspace).rglob("*.py"):
                try:
                    # Tag import errors
                    if "ModuleNotFoundError" in failure or "ImportError" in failure:
                        tag_id = self.tag_manager.add_tag(
                            str(py_file), line=1, col=0,
                            message=failure,
                            severity="error",
                            suggested_fix="# TODO: fix import"
                        )
                        # Apply exact edit if suggested fix exists
                        if self.tag_manager.apply_exact_edit(str(py_file), tag_id, "# TODO: fix import"):
                            corrected = True
                    # Tag generic errors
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
