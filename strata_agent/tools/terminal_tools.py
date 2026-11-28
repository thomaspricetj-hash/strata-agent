"""Terminal tools."""
import subprocess
from pathlib import Path
from typing import Tuple, Optional

class TerminalTools:
    @staticmethod
    def run_command(cmd: str, cwd: Path = None, timeout: Optional[int] = None) -> Tuple[int, str, str]:
        result = subprocess.run(
            cmd, shell=True, cwd=str(cwd) if cwd else None,
            capture_output=True, text=True, timeout=timeout
        )
        return result.returncode, result.stdout, result.stderr
    
    @staticmethod
    def run_commands(commands: list, cwd: Path = None) -> list:
        results = []
        for cmd in commands:
            results.append({
                "cmd": cmd,
                "returncode": None,
                "stdout": "",
                "stderr": ""
            })
            try:
                rc, out, err = TerminalTools.run_command(cmd, cwd)
                results[-1].update({"returncode": rc, "stdout": out, "stderr": err})
            except subprocess.TimeoutExpired as e:
                results[-1]["stderr"] = str(e)
        return results
    
    @staticmethod
    def is_command_available(cmd: str) -> bool:
        rc, _, _ = TerminalTools.run_command(f"{cmd} --version", timeout=2)
        return rc == 0
