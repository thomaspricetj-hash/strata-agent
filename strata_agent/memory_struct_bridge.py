"""Python bridge to memory_system structural memory via CLI binary.

Allows Python agents to use the full MemorySystem structural memory + structural thinking
with speed optimizations.
"""
from pathlib import Path
import subprocess
import json

_DEFAULT_BIN = Path("D:/agent/memory_system-main/target/release/memory_struct.exe")

class MemoryStructBridge:
    def __init__(self, bin_path: Path | str | None = None):
        self.bin = Path(bin_path) if bin_path else _DEFAULT_BIN
        if not self.bin.exists():
            raise FileNotFoundError(f"memory_struct binary not found at {self.bin}")

    def _call(self, cmd: str, payload: dict) -> dict:
        req = json.dumps({"cmd": cmd, **payload}).encode()
        proc = subprocess.run(
            [str(self.bin)],
            input=req,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
        )
        if proc.returncode != 0:
            raise RuntimeError(f"memory_struct failed: {proc.stderr.decode(errors='ignore')}")
        return json.loads(proc.stdout.decode())

    def link_to_chapter(self, item_id: int, chapter_id: int) -> bool:
        return self._call("link", {"item_id": item_id, "chapter_id": chapter_id}).get("ok", False)

    def summarize(self, item_id: int, content: str) -> str:
        return self._call("summarize", {"item_id": item_id, "content": content}).get("summary", "")

    def prune(self, item_ids: list[int]) -> int:
        return self._call("prune", {"ids": item_ids}).get("pruned", 0)

    def retrieve(self, chapter_id: int, k: int = 10) -> list[int]:
        return self._call("retrieve", {"chapter_id": chapter_id, "k": k}).get("items", [])

    def set_budget(self, budget: int) -> int:
        return self._call("budget", {"budget": budget}).get("budget", 512)

    # Journal
    def journal_record(self, text: str) -> int:
        return self._call("journal_record", {"text": text}).get("id", 0)

    def journal_last(self) -> dict:
        return self._call("journal_last", {}).get("text", "")

    # Diary
    def diary_add(self, text: str) -> int:
        return self._call("diary_add", {"text": text}).get("id", 0)

    def diary_list(self) -> list:
        return self._call("diary_list", {}).get("notes", [])

    # Day Planner
    def day_add(self, date: str, text: str) -> int:
        return self._call("day_add", {"date": date, "text": text}).get("id", 0)

    def day_get(self, date: str) -> list:
        return self._call("day_get", {"date": date}).get("items", [])

    def day_dates(self) -> list:
        return self._call("day_dates", {}).get("dates", [])
