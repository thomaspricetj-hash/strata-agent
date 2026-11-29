"""
Production-grade tool blending for performance.
Blends multiple tool results using adaptive weights.
"""
from typing import List, Dict, Any

class ToolBlender:
    def __init__(self, skill_improver=None):
        self.improver = skill_improver

    def blend(self, tool_results: List[Dict[str, Any]], strategy: str = "weighted") -> str:
        if not tool_results:
            return ""
        if len(tool_results) == 1:
            return tool_results[0]["result"]
        
        # Compute weights
        weights = []
        for item in tool_results:
            sid = item.get("tool_id", item.get("skill_id", "unknown"))
            w = 1.0
            if self.improver:
                w = self.improver.get_weight(sid)
            latency_penalty = 1.0 / (1.0 + item.get("latency", 0.0))
            weights.append(w * latency_penalty)
        
        if strategy == "weighted":
            combined = []
            for item, w in sorted(zip(tool_results, weights), key=lambda x: x[1], reverse=True):
                res = item["result"]
                combined.append(f"[{item.get('tool_id','tool')} w={w:.2f}] {res[:500]}")
            return "\n---\n".join(combined)
        
        elif strategy == "best_first":
            best_idx = max(range(len(weights)), key=lambda i: weights[i])
            return tool_results[best_idx]["result"]
        
        elif strategy == "ensemble":
            texts = [item["result"] for item in tool_results]
            merged = []
            for t in texts:
                first_line = t.strip().split("\n")[0]
                if first_line:
                    merged.append(first_line)
            return " | ".join(merged[:5])
        
        return tool_results[0]["result"]

    def blend_for_performance(self, candidates: List[Dict[str, Any]]) -> Dict[str, Any]:
        successful = [c for c in candidates if c.get("success")]
        if not successful:
            return {"blended": "", "strategy": "none"}
        
        fastest = min(successful, key=lambda x: x.get("latency", float('inf')))
        latencies = [c.get("latency", 0) for c in successful]
        if len(successful) == 1 or max(latencies) - min(latencies) > 1.0:
            return {"blended": fastest["result"], "strategy": "fastest"}
        
        blended_text = self.blend(successful, strategy="weighted")
        return {"blended": blended_text, "strategy": "weighted"}
