"""Test execution."""
from pathlib import Path
from typing import Dict, List
import re
try:
    from .tools.terminal_tools import TerminalTools
except ImportError:
    from strata_agent.tools.terminal_tools import TerminalTools

_FAILURE_RE = re.compile(r'FAIL|ERROR', re.IGNORECASE)

class TestRunner:
    def __init__(self):
        self.terminal = TerminalTools()
    
    def detect_test_command(self, workspace: Path) -> str:
        workspace = Path(workspace)
        if (workspace / "package.json").exists():
            return "pnpm test"
        if (workspace / "pyproject.toml").exists() or (workspace / "requirements.txt").exists():
            return "pytest"
        if (workspace / "Cargo.toml").exists():
            return "cargo test"
        return "echo 'No test command detected'"
    
    def run_tests(self, workspace: Path) -> Dict:
        cmd = self.detect_test_command(workspace)
        rc, stdout, stderr = self.terminal.run_command(cmd, cwd=workspace)
        passed = rc == 0
        return {
            "command": cmd,
            "returncode": rc,
            "stdout": stdout,
            "stderr": stderr,
            "passed": passed
        }
    
    def parse_failures(self, test_result: Dict) -> List[str]:
        failures = []
        output = test_result.get("stdout", "") + test_result.get("stderr", "")
        # Simple heuristic: lines containing FAIL or ERROR
        for line in output.splitlines():
            if _FAILURE_RE.search(line):
                failures.append(line.strip())
        return failures
