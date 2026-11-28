"""Plugin system."""
from typing import Any

class BasePlugin:
    name = "base"
    
    def initialize(self, agent: Any):
        pass
    
    def execute(self, context: dict) -> dict:
        return {}
