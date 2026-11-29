"""Configuration for the agent."""
from dataclasses import dataclass
from pathlib import Path

@dataclass
class AgentConfig:
    workspace: Path
    api_provider: str = "claude"
    model: str = "claude-3-5-sonnet"
    memory_file: Path = Path("data/memory/memory.json")
    professional_mode: bool = True
    performance_first: bool = True
    no_bloat: bool = True
    
    def __post_init__(self):
        if isinstance(self.workspace, str):
            self.workspace = Path(self.workspace)
