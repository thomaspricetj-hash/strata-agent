"""Configuration loader from file."""
import json
from pathlib import Path
from .config import AgentConfig

def load_config(path: Path) -> AgentConfig:
    data = json.loads(Path(path).read_text())
    workspace = data.get("workspace", ".")
    api_provider = data.get("api_provider", "claude")
    model = data.get("model", "claude-3-5-sonnet")
    memory_file = data.get("memory_file", "data/memory/memory.json")
    return AgentConfig(
        workspace=Path(workspace),
        api_provider=api_provider,
        model=model,
        memory_file=Path(memory_file)
    )
