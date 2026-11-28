"""Git integration tools."""
from pathlib import Path
from typing import List, Dict
from .terminal_tools import TerminalTools

class GitTools:
    def __init__(self):
        self.terminal = TerminalTools()
    
    def is_git_repo(self, path: Path) -> bool:
        return (Path(path) / ".git").exists()
    
    def git_status(self, path: Path) -> Dict:
        rc, out, err = self.terminal.run_command("git status --porcelain", cwd=path)
        files = []
        for line in out.splitlines():
            if line.strip():
                status = line[:2]
                filename = line[3:].strip()
                files.append({"status": status, "file": filename})
        return {"returncode": rc, "files": files, "output": out}
    
    def git_diff(self, path: Path) -> str:
        rc, out, err = self.terminal.run_command("git diff", cwd=path)
        return out if rc == 0 else err
    
    def git_log(self, path: Path, n: int = 5) -> List[str]:
        rc, out, err = self.terminal.run_command(f"git log --oneline -n {n}", cwd=path)
        return out.splitlines() if rc == 0 else []
