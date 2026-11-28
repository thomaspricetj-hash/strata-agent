"""Tests for memory."""
import tempfile
from pathlib import Path
from strata_agent.memory import Memory

def test_memory_add():
    with tempfile.TemporaryDirectory() as tmp:
        mem_file = Path(tmp) / "mem.json"
        mem = Memory(mem_file)
        mem.add_task("test task")
        mem.add_decision("dec", "reason")
        results = mem.search_memory("test")
        assert len(results["tasks"]) == 1
