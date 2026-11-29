"""Python bridge to memory_system Rust compression via CLI binary.

Provides plug-and-play compress/decompress using the memory_system CompressionMemory
which auto-detects BFLS. This makes the Strata agent use the same compression backend
as memory_system-main without PyO3.
"""
from pathlib import Path
import subprocess

_DEFAULT_BIN = Path("D:/agent/memory_system-main/target/release/memory_compress.exe")

class MemorySystemCompressor:
    def __init__(self, bin_path: Path | str | None = None):
        self.bin = Path(bin_path) if bin_path else _DEFAULT_BIN
        if not self.bin.exists():
            raise FileNotFoundError(f"memory_compress binary not found at {self.bin}")

    # File-based API compatible with BFLSCompressor
    def compress(self, input_path: Path, output_path: Path) -> bool:
        try:
            data = Path(input_path).read_bytes()
            out = self.compress_bytes(data)
            Path(output_path).write_bytes(out)
            return True
        except Exception:
            return False

    def decompress(self, input_path: Path, output_path: Path) -> bool:
        try:
            data = Path(input_path).read_bytes()
            out = self.decompress_bytes(data)
            Path(output_path).write_bytes(out)
            return True
        except Exception:
            return False

    # Bytes API
    def compress_bytes(self, data: bytes) -> bytes:
        proc = subprocess.run(
            [str(self.bin), "compress"],
            input=data,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
        )
        if proc.returncode != 0:
            raise RuntimeError(f"compress failed: {proc.stderr.decode(errors='ignore')}")
        return proc.stdout

    def decompress_bytes(self, data: bytes) -> bytes:
        proc = subprocess.run(
            [str(self.bin), "decompress"],
            input=data,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
        )
        if proc.returncode != 0:
            raise RuntimeError(f"decompress failed: {proc.stderr.decode(errors='ignore')}")
        return proc.stdout

    @staticmethod
    def compress_file(in_path: Path, out_path: Path, bin_path: Path | None = None):
        comp = MemorySystemCompressor(bin_path)
        data = Path(in_path).read_bytes()
        out = comp.compress_bytes(data)
        Path(out_path).write_bytes(out)

    @staticmethod
    def decompress_file(in_path: Path, out_path: Path, bin_path: Path | None = None):
        comp = MemorySystemCompressor(bin_path)
        data = Path(in_path).read_bytes()
        out = comp.decompress_bytes(data)
        Path(out_path).write_bytes(out)
