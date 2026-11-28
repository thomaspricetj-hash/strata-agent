"""North Star guidance to keep agent on track."""
from dataclasses import dataclass
from typing import List, Dict, Any

@dataclass
class NorthStar:
    goal: str
    principles: List[str]
    metrics: Dict[str, Any]

    def evaluate_decision(self, decision: str, context: str) -> Dict[str, Any]:
        # Simple heuristic: check decision against principles
        score = 0.0
        reasons = []
        for principle in self.principles:
            if any(kw in decision.lower() for kw in principle.lower().split()):
                score += 1.0
                reasons.append(f"Aligns with {principle}")
            else:
                reasons.append(f"Check against {principle}")
        # Normalize
        score = score / len(self.principles) if self.principles else 0.0
        on_track = score >= 0.5
        return {
            "goal": self.goal,
            "score": score,
            "on_track": on_track,
            "reasons": reasons
        }

class NorthStarTracker:
    def __init__(self, north_star: NorthStar):
        self.north_star = north_star
        self.history = []
    
    def log_decision(self, decision: str, context: str = ""):
        evaluation = self.north_star.evaluate_decision(decision, context)
        self.history.append({
            "decision": decision,
            "context": context,
            "evaluation": evaluation
        })
        return evaluation
    
    def summary(self) -> Dict[str, Any]:
        if not self.history:
            return {"goal": self.north_star.goal, "decisions": 0}
        scores = [h["evaluation"]["score"] for h in self.history]
        avg = sum(scores) / len(scores)
        on_track_count = sum(1 for h in self.history if h["evaluation"]["on_track"])
        return {
            "goal": self.north_star.goal,
            "decisions": len(self.history),
            "avg_alignment": avg,
            "on_track_rate": on_track_count / len(self.history)
        }
