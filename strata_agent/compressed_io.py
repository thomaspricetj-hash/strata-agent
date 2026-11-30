"""Compressed I/O utilities using BFLS."""
import logging
from pathlib import Path
from typing import Optional
from .bfls_compressor import BFLSCompressor

logger = logging.getLogger(__name__)

class CompressedIO:
    def __init__(self, bfls_exe: Optional[Path] = None):
        self.compressor = None
        # Auto-prefer memory_system bridge if available
        try:
            from .memory_system_bridge import MemorySystemCompressor
            mem_bin = Path("D:/agent/memory_system-main/target/release/memory_compress.exe")
            if mem_bin.exists():
                self.compressor = MemorySystemCompressor(mem_bin)
                return
        except Exception:
            logger.debug("CompressedIO memory-system compressor init failed", exc_info=True)
        if bfls_exe and Path(bfls_exe).exists():
            self.compressor = BFLSCompressor(Path(bfls_exe))
    
    def save(self, data: bytes, path: Path):
        """Save data, compressing with BFLS if available."""
        if self.compressor:
            out_path = path.with_suffix(path.suffix + ".bfls")
            tmp = path.with_suffix(".tmp")
            tmp.write_bytes(data)
            if self.compressor.compress(tmp, out_path):
                tmp.unlink(missing_ok=True)
                return out_path
            tmp.rename(path)
            return path
        else:
            path.write_bytes(data)
            return path
    
    def load(self, path: Path) -> bytes:
        """Load data, decompressing .bfls if needed."""
        if path.suffix == ".bfls" and self.compressor:
            tmp = path.with_suffix(".tmp")
            if self.compressor.decompress(path, tmp):
                data = tmp.read_bytes()
                tmp.unlink(missing_ok=True)
                return data
        return path.read_bytes()
    
    def save_text(self, text: str, path: Path) -> Path:
        return self.save(text.encode("utf-8"), path)
    
    def load_text(self, path: Path) -> str:
        return self.load(path).decode("utf-8")
