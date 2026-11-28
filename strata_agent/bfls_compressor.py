"""BFLS compression integration for Strata Agent."""
from pathlib import Path
from typing import Optional
from .tools.terminal_tools import TerminalTools

class BFLSCompressor:
    def __init__(self, bfls_exe: Path):
        self.bfls_exe = Path(bfls_exe)
        self.terminal = TerminalTools()
    
    def compress(self, input_path: Path, output_path: Path) -> bool:
        """Compress file to .bfls"""
        if not self.bfls_exe.exists():
            return False
        cmd = f'"{self.bfls_exe}" compress "{input_path}" "{output_path}"'
        rc, out, err = self.terminal.run_command(cmd)
        return rc == 0
    
    def decompress(self, input_path: Path, output_path: Path) -> bool:
        """Decompress .bfls file"""
        if not self.bfls_exe.exists():
            return False
        cmd = f'"{self.bfls_exe}" decompress "{input_path}" "{output_path}"'
        rc, out, err = self.terminal.run_command(cmd)
        return rc == 0
    
    def compress_string(self, data: str) -> Optional[bytes]:
        """Compress string via temp files"""
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            inp = Path(tmp) / "in.txt"
            out = Path(tmp) / "out.bfls"
            inp.write_text(data, encoding="utf-8")
            if self.compress(inp, out):
                return out.read_bytes()
        return None
    
    def decompress_bytes(self, data: bytes) -> Optional[str]:
        """Decompress bytes via temp files"""
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            inp = Path(tmp) / "in.bfls"
            out = Path(tmp) / "out.txt"
            inp.write_bytes(data)
            if self.decompress(inp, out):
                return out.read_text(encoding="utf-8")
        return None
