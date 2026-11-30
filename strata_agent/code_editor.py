"""Autonomous code editing."""
import logging
from pathlib import Path
from typing import List
import os

logger = logging.getLogger(__name__)
from concurrent.futures import ThreadPoolExecutor
from .tools.file_tools import FileTools
try:
    from .compressed_code_cache import CompressedCodeCache
except ImportError:
    from strata_agent.compressed_code_cache import CompressedCodeCache

class CodeEditor:
    def __init__(self):
        self.file_tools = FileTools()
        self.changes: List[dict] = []
        bfls_path = Path("D:/agent/-BFLS-Bitdrop-fold-layer-slide-main/bfls/target/release/bfls.exe")
        self.code_cache = CompressedCodeCache(bfls_path)
    
    def apply_edit(self, file_path: Path, old_text: str, new_text: str) -> bool:
        success = self.file_tools.edit_file(file_path, old_text, new_text)
        if success:
            # Update compressed cache
            try:
                content = self.code_cache.read(file_path)
                if content is not None:
                    # Simple replace in memory then write via cache
                    if old_text in content:
                        new_content = content.replace(old_text, new_text)
                        self.code_cache.write(file_path, new_content)
            except Exception:
                logger.debug("CodeEditor cache update failed", exc_info=True)
            self.changes.append({
                "file": str(file_path),
                "old": old_text,
                "new": new_text
            })
        return success
    
    def create_file(self, file_path: Path, content: str):
        Path(file_path).parent.mkdir(parents=True, exist_ok=True)
        # Use compressed code cache for consistency and faster subsequent reads
        success = self.code_cache.write(file_path, content)
        if not success:
            # Fallback to file tools
            self.file_tools.write_file(file_path, content)
        self.changes.append({
            "file": str(file_path),
            "action": "create",
            "content": content,
            "used_cache": True
        })
    
    def _estimate_available_memory(self):
        try:
            import psutil
            return psutil.virtual_memory().available
        except Exception:
            # Fallback conservative estimate
            return 256 * 1024 * 1024

    def _adaptive_chunk_size(self, content_len: int, requested_chunk_size: int) -> int:
        # If caller explicitly set a positive size, respect it as minimum
        # Otherwise adapt to file size and memory constraints
        if requested_chunk_size and requested_chunk_size > 0:
            # Adapt upward for very large files but cap by memory
            mem = self._estimate_available_memory()
            max_mem_chunk = max(64*1024, int(mem * 0.05))
            # Heuristic based on file size
            if content_len < 1 * 1024 * 1024:
                ideal = 64 * 1024
            elif content_len < 10 * 1024 * 1024:
                ideal = 256 * 1024
            elif content_len < 100 * 1024 * 1024:
                ideal = 1 * 1024 * 1024
            else:
                ideal = 4 * 1024 * 1024
            # Choose the larger of requested and ideal, capped by memory
            chosen = max(requested_chunk_size, ideal)
            return min(chosen, max_mem_chunk)
        # No explicit size: compute purely adaptive
        mem = self._estimate_available_memory()
        max_mem_chunk = max(64*1024, int(mem * 0.05))
        if content_len < 1 * 1024 * 1024:
            ideal = 64 * 1024
        elif content_len < 10 * 1024 * 1024:
            ideal = 256 * 1024
        elif content_len < 100 * 1024 * 1024:
            ideal = 1 * 1024 * 1024
        else:
            ideal = 4 * 1024 * 1024
        return min(ideal, max_mem_chunk)

    def create_file_chunked(self, file_path: Path, content: str, chunk_size: int = 0):
        """Split large file creation into chunks and write in parallel, using compressed cache.
        Chunk size adapts to file size and available memory; agent grows workers accordingly.
        """
        Path(file_path).parent.mkdir(parents=True, exist_ok=True)
        content_len = len(content)
        # Adapt chunk size to file size and memory restraints
        adaptive_size = self._adaptive_chunk_size(content_len, chunk_size)
        # For small files, use regular creation path
        if content_len < adaptive_size:
            self.create_file(file_path, content)
            return
        # Split content into chunks
        chunks = [content[i:i+adaptive_size] for i in range(0, content_len, adaptive_size)]
        temp_paths = []
        def write_chunk(idx, chunk):
            tmp = Path(file_path).with_name(f".{file_path.name}.part{idx}")
            tmp.write_text(chunk, encoding='utf-8')
            return tmp
        # Adapt worker count to file size and CPU, respecting memory
        cpu = os.cpu_count() or 4
        num_chunks = len(chunks)
        # Grow workers with file size but cap by CPU and memory
        max_workers = min(cpu * 2, max(1, num_chunks))
        # Memory guard: each worker holds ~adaptive_size, keep total < 10% RAM
        mem = self._estimate_available_memory()
        mem_limited_workers = max(1, int(mem * 0.1 // adaptive_size))
        max_workers = min(max_workers, mem_limited_workers)
        # Write chunks to temp files in parallel
        try:
            with ThreadPoolExecutor(max_workers=max_workers) as ex:
                futures = [ex.submit(write_chunk, i, c) for i, c in enumerate(chunks)]
                temp_paths = [f.result() for f in futures]
        except Exception:
            # Fallback to sequential write if parallel fails
            for i, c in enumerate(chunks):
                tmp = Path(file_path).with_name(f".{file_path.name}.part{i}")
                tmp.write_text(c, encoding='utf-8')
                temp_paths.append(tmp)
        # Reassemble content from temp files
        try:
            combined_parts = []
            for p in temp_paths:
                combined_parts.append(p.read_text(encoding='utf-8'))
                p.unlink(missing_ok=True)
            combined_content = ''.join(combined_parts)
            # Write final file via compressed code cache for faster subsequent reads
            success = self.code_cache.write(file_path, combined_content)
            if not success:
                # Fallback to plain write
                Path(file_path).write_text(combined_content, encoding='utf-8')
        except Exception:
            # Cleanup temp files on error
            for p in temp_paths:
                p.unlink(missing_ok=True)
            raise
        self.changes.append({
            "file": str(file_path),
            "action": "create_chunked",
            "chunks": len(chunks),
            "chunk_size": adaptive_size,
            "workers": max_workers,
            "used_cache": True,
            "adaptive": True
        })
    
    def get_diff(self) -> str:
        diff_lines = []
        for change in self.changes:
            if "action" in change and change["action"] == "create":
                diff_lines.append(f"CREATE {change['file']}")
            else:
                diff_lines.append(f"EDIT {change['file']}")
        return "\n".join(diff_lines)
