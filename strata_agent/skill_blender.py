"""
Production-grade skill blending for performance.
Blends multiple skill outputs using adaptive weights for higher accuracy/speed.
"""
from typing import List, Dict, Any
import time

class SkillBlender:
    def __init__(self, skill_improver=None):
        self.improver = skill_improver

    def blend(self, skill_id_results: List[Dict[str, Any]], strategy: str = "weighted") -> str:
        """
        skill_id_results: list of {skill_id, result, latency, success}
        Returns blended output.
        """
        if not skill_id_results:
            return ""
        if len(skill_id_results) == 1:
            return skill_id_results[0]["result"]
        
        # Get weights from improver
        weights = []
        for item in skill_id_results:
            sid = item["skill_id"]
            w = 1.0
            if self.improver:
                w = self.improver.get_weight(sid)
            # Penalize latency
            latency_penalty = 1.0 / (1.0 + item.get("latency", 0.0))
            weights.append(w * latency_penalty)
        
        if strategy == "weighted":
            # Weighted concatenation with best first
            combined = []
            for item, w in sorted(zip(skill_id_results, weights), key=lambda x: x[1], reverse=True):
                res = item["result"]
                # Simple heuristic: prepend skill id and weight
                combined.append(f"[{item['skill_id']} w={w:.2f}] {res[:500]}")
            return "\n---\n".join(combined)
        
        elif strategy == "best_first":
            # Return result from highest weight skill
            best_idx = max(range(len(weights)), key=lambda i: weights[i])
            return skill_id_results[best_idx]["result"]
        
        elif strategy == "ensemble":
            # Merge by taking common parts
            texts = [item["result"] for item in skill_id_results]
            # Simple ensemble: take first non-empty line from each
            merged = []
            for t in texts:
                first_line = t.strip().split("\n")[0]
                if first_line:
                    merged.append(first_line)
            return " | ".join(merged[:5])
        
        else:
            return skill_id_results[0]["result"]

    def blend_for_performance(self, candidates: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Performance-oriented blending:
        - Fast path: pick fastest successful skill
        - Fallback: weighted blend
        """
        # Filter successful
        successful = [c for c in candidates if c.get("success")]
        if not successful:
            return {"blended": "", "strategy": "none"}
        
        # Fastest
        fastest = min(successful, key=lambda x: x.get("latency", float('inf')))
        # If fastest is significantly better than others, return it
        if len(successful) == 1:
            return {"blended": fastest["result"], "strategy": "fastest"}
        
        # Check variance
        latencies = [c.get("latency", 0) for c in successful]
        if max(latencies) - min(latencies) > 1.0:
            return {"blended": fastest["result"], "strategy": "fastest"}
        
        # Otherwise blend
        blended_text = self.blend(successful, strategy="weighted")
        return {"blended": blended_text, "strategy": "weighted"}
