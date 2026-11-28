"""Layered agent architecture with fixed-size layers and sliding window relay."""
from pathlib import Path
from collections import deque
from typing import List, Dict, Any
from .config import AgentConfig
from .agent import StrataAgent
from .layered_token_cache import LayeredTokenCache

class LayeredAgent:
    def __init__(self, base_config: AgentConfig, num_layers: int = 3, window_size: int = 5):
        self.num_layers = num_layers
        self.window_size = window_size
        self.layers: List[StrataAgent] = []
        self.token_cache = LayeredTokenCache(layer_size=window_size)
        
        for i in range(num_layers):
            # Each layer gets its own memory file
            layer_config = AgentConfig(
                workspace=base_config.workspace,
                api_provider=base_config.api_provider,
                model=base_config.model,
                memory_file=Path(f"memory_layer_{i}.json")
            )
            agent = StrataAgent(layer_config)
            self.layers.append(agent)
        
        # Sliding window buffers between layers
        self.windows: List[deque] = [deque(maxlen=window_size) for _ in range(num_layers - 1)]
    
    def relay_up(self, layer_idx: int, message: str):
        """Relay message from layer_idx to layer_idx+1 via sliding window with token reuse."""
        if layer_idx < len(self.windows):
            h = self.token_cache.store(message)
            self.windows[layer_idx].append(h)
    
    def relay_down(self, layer_idx: int) -> str:
        """Get latest context from layer below via sliding window with token reuse."""
        if layer_idx > 0:
            window = self.windows[layer_idx - 1]
            texts = []
            for h in window:
                txt = self.token_cache.retrieve(h)
                if txt:
                    texts.append(txt)
            return "\n".join(texts)
        return ""
    
    def process_task(self, task: str) -> Dict[str, Any]:
        """Process task through layered agents bottom-up."""
        results = {}
        # Bottom layer processes first
        bottom_agent = self.layers[0]
        bottom_plan = bottom_agent.receive_task(task)
        results["layer_0_plan"] = bottom_plan
        
        # Relay summary up
        summary = f"Layer 0 processed task: {task[:100]}"
        self.relay_up(0, summary)
        
        # Middle and top layers process with context from below
        for i in range(1, self.num_layers):
            context = self.relay_down(i)
            agent = self.layers[i]
            # Create enriched task with context
            enriched_task = f"{task}\n\nContext from lower layer:\n{context}"
            plan = agent.receive_task(enriched_task)
            results[f"layer_{i}_plan"] = plan
            # Relay up
            layer_summary = f"Layer {i} processed with context"
            self.relay_up(i, layer_summary)
        
        return {
            "num_layers": self.num_layers,
            "window_size": self.window_size,
            "results": results,
            "windows": [list(w) for w in self.windows],
            "token_cache_stats": self.token_cache.stats()
        }
    
    def get_layer_status(self) -> List[Dict[str, Any]]:
        status = []
        for i, agent in enumerate(self.layers):
            status.append({
                "layer": i,
                "memory_tasks": len(agent.memory.data.get("tasks", [])),
                "memory_decisions": len(agent.memory.data.get("decisions", []))
            })
        return status
