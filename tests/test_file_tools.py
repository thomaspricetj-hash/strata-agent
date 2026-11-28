"""Tests for file tools."""
import tempfile
from pathlib import Path
from strata_agent.tools.file_tools import FileTools

def test_read_write():
    with tempfile.TemporaryDirectory() as tmp:
        p = Path(tmp) / "test.txt"
        FileTools.write_file(p, "hello")
        assert FileTools.read_file(p) == "hello"
        assert FileTools.exists(p)

def test_list_dir():
    with tempfile.TemporaryDirectory() as tmp:
        Path(tmp, "a.txt").write_text("a")
        Path(tmp, "sub").mkdir()
        dirs, files = FileTools.list_dir(Path(tmp))
        assert len(dirs) == 1
        assert len(files) == 1
