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
    
    def git_diff(self, path: Path, staged: bool = False, context: int = 3) -> str:
        cmd = "git diff" + (" --cached" if staged else "") + f" -U{context}"
        rc, out, err = self.terminal.run_command(cmd, cwd=path)
        return out if rc == 0 else err
    
    def git_diff_full(self, path: Path) -> Dict[str, str]:
        """Production-grade full diff: staged, unstaged, and name status."""
        rc_u, out_u, _ = self.terminal.run_command("git diff -U3", cwd=path)
        rc_s, out_s, _ = self.terminal.run_command("git diff --cached -U3", cwd=path)
        rc_n, out_n, _ = self.terminal.run_command("git diff --name-status", cwd=path)
        rc_ns, out_ns, _ = self.terminal.run_command("git diff --cached --name-status", cwd=path)
        return {
            "unstaged_diff": out_u if rc_u == 0 else "",
            "staged_diff": out_s if rc_s == 0 else "",
            "unstaged_names": out_n if rc_n == 0 else "",
            "staged_names": out_ns if rc_ns == 0 else ""
        }
    
    def git_log(self, path: Path, n: int = 5) -> List[str]:
        rc, out, err = self.terminal.run_command(f"git log --oneline -n {n}", cwd=path)
        return out.splitlines() if rc == 0 else []
