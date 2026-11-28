"""Compressed code cache for faster reading/writing."""
from pathlib import Path
from typing import Optional
from .bfls_compressor import BFLSCompressor

class CompressedCodeCache:
    def __init__(self, bfls_exe_path: Path):
        self.compressor = BFLSCompressor(bfls_exe_path) if bfls_exe_path.exists() else None
        self._cache = {}  # path -> (mtime, content)
    
    def read(self, path: Path) -> Optional[str]:
        path = Path(path)
        # Check in-memory cache
        try:
            mtime = path.stat().st_mtime
            cached = self._cache.get(str(path))
            if cached and cached[0] == mtime:
                return cached[1]
        except Exception:
            pass
        # Try compressed version
        bfls_path = path.with_suffix(path.suffix + '.bfls')
        if self.compressor and bfls_path.exists():
            try:
                # decompress to temp
                import tempfile
                with tempfile.NamedTemporaryFile(delete=False, suffix='.tmp') as tmp:
                    tmp_path = Path(tmp.name)
                if self.compressor.decompress(bfls_path, tmp_path):
                    content = tmp_path.read_text(encoding='utf-8')
                    tmp_path.unlink(missing_ok=True)
                    self._cache[str(path)] = (mtime, content)
                    return content
            except Exception:
                pass
        # Fallback plain read
        try:
            content = path.read_text(encoding='utf-8')
            self._cache[str(path)] = (mtime, content)
            return content
        except Exception:
            return None
    
    def write(self, path: Path, content: str) -> bool:
        path = Path(path)
        # Write plain first
        try:
            path.write_text(content, encoding='utf-8')
        except Exception:
            return False
        # Compress to .bfls for faster subsequent reads
        if self.compressor:
            bfls_path = path.with_suffix(path.suffix + '.bfls')
            tmp = path.with_suffix('.tmp')
            # Copy to temp for compression
            try:
                import shutil
                shutil.copy(path, tmp)
                if self.compressor.compress(tmp, bfls_path):
                    tmp.unlink(missing_ok=True)
                    # Optionally remove plain file to save disk, keep decompressed on read
                    # path.unlink(missing_ok=True)
            except Exception:
                pass
        # Update cache
        try:
            mtime = path.stat().st_mtime
            self._cache[str(path)] = (mtime, content)
        except Exception:
            pass
        return True
    
    def clear(self):
        self._cache.clear()
