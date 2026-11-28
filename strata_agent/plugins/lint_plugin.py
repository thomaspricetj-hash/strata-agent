"""Example lint plugin."""
from strata_agent.plugins import BasePlugin

class LintPlugin(BasePlugin):
    name = "lint"
    
    def execute(self, context: dict) -> dict:
        workspace = context.get("workspace")
        # Placeholder lint logic
        return {"linted_files": [], "issues": []}
