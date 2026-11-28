"""File system tools."""
from pathlib import Path
from typing import List, Tuple

class FileTools:
    _compressor = None
    
    @staticmethod
    def _get_compressor():
        if FileTools._compressor is None:
            bfls_path = Path("D:/agent/-BFLS-Bitdrop-fold-layer-slide-main/bfls/target/release/bfls.exe")
            if bfls_path.exists():
                from ..compressed_io import CompressedIO
                FileTools._compressor = CompressedIO(bfls_path)
            else:
                from ..compressed_io import CompressedIO
                FileTools._compressor = CompressedIO(None)
        return FileTools._compressor
    
    @staticmethod
    def read_file(path: Path) -> str:
        # Auto-decompress .bfls
        if path.suffix == ".bfls":
            comp = FileTools._get_compressor()
            data = comp.load(path)
            return data.decode("utf-8")
        return Path(path).read_text(encoding="utf-8")
    
    @staticmethod
    def write_file(path: Path, content: str):
        # Compress files >1KB automatically
        data = content.encode("utf-8")
        if len(data) > 1024:
            comp = FileTools._get_compressor()
            comp.save(data, path)
        else:
            Path(path).write_text(content, encoding="utf-8")
    
    @staticmethod
    def exists(path: Path) -> bool:
        return Path(path).exists()
    
    @staticmethod
    def list_dir(path: Path) -> Tuple[List[Path], List[Path]]:
        p = Path(path)
        dirs = [x for x in p.iterdir() if x.is_dir()]
        files = [x for x in p.iterdir() if x.is_file()]
        return sorted(dirs), sorted(files)
    
    @staticmethod
    def find_files(root: Path, glob_pattern: str) -> List[Path]:
        return list(Path(root).rglob(glob_pattern))
    
    @staticmethod
    def edit_file(path: Path, old: str, new: str) -> bool:
        content = Path(path).read_text(encoding="utf-8")
        if old not in content:
            return False
        updated = content.replace(old, new)
        Path(path).write_text(updated, encoding="utf-8")
        return True
