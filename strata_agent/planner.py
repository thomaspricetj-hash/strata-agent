"""Planning module."""
from typing import List

class Planner:
    def __init__(self, task: str):
        self.task = task
        self.steps: List[str] = []
    
    def create_plan(self) -> List[str]:
        """Create execution plan before modifying code."""
        self.steps = [
            "Analyze repository structure",
            "Identify files likely to be affected",
            "Build implementation plan",
            "Make minimal edits",
            "Run validation",
            "Summarize results"
        ]
        return self.steps
    
    def explain_plan(self) -> str:
        plan_text = f"Plan for: {self.task}\n\n"
        for i, step in enumerate(self.steps, 1):
            plan_text += f"{i}. {step}\n"
        return plan_text
