"""Layered agent architecture with fixed-size layers and sliding window relay."""
import logging
from pathlib import Path
from collections import deque
from typing import List, Dict, Any
from concurrent.futures import ThreadPoolExecutor
from .config import AgentConfig
from .agent import StrataAgent
from .layered_token_cache import LayeredTokenCache
from .index import MultiLayeredIndex

logger = logging.getLogger(__name__)

class LayeredAgent:
    _layer_estimate_cache = {}

    def __init__(self, base_config: AgentConfig, num_layers: int = 3, window_size: int = 5, sub_agent_layers: int = 1, sub_agent_model: str | None = None, sub_agent_parallel: bool = True, token_cache_file: Path | None = None, adviser_enabled: bool = False, adviser_model: str | None = None, adviser_layers: int | None = None, adviser_window: int | None = None, token_budget: int | None = None):
        # Auto-grow layers based on file size and memory restraints if num_layers <= 0
        if num_layers <= 0:
            num_layers = self._estimate_layers(base_config.workspace)
        # Hard safety cap to prevent system overload
        MAX_LAYERS = 8
        if num_layers > MAX_LAYERS:
            num_layers = MAX_LAYERS
        if num_layers < 1:
            num_layers = 1
        self.num_layers = num_layers
        self.window_size = window_size
        self.sub_agent_layers = max(0, sub_agent_layers)
        self.sub_agent_model = sub_agent_model
        self.sub_agent_parallel = sub_agent_parallel
        self.token_cache_file = token_cache_file
        self.layers: List[StrataAgent] = []
        self.token_cache = LayeredTokenCache(layer_size=window_size)
        self.index = MultiLayeredIndex(layer_size=window_size)
        # Auto-tune token budget based on available RAM
        try:
            import psutil
            avail_gb = psutil.virtual_memory().available / (1024**3)
        except Exception:
            avail_gb = 2
        if token_budget is None:
            token_budget = max(256, min(1024, int(avail_gb * 200)))
        # Summarizer for token-budgeted relay
        from .summarizer import Summarizer
        summarizer_model = self._choose_cheaper_model(base_config.model)
        self.summarizer = Summarizer(model=summarizer_model, provider=base_config.api_provider, token_budget=token_budget)
        # Session adviser for whole-session awareness
        self.adviser = None
        if adviser_enabled:
            from .adviser import SessionAdviser
            # Auto-select cheaper adviser model if not specified
            adviser_llm_model = adviser_model
            if not adviser_llm_model:
                adviser_llm_model = self._choose_cheaper_model(base_config.model)
            # Auto-tune adviser layers / window if not specified
            if adviser_layers is None:
                adviser_layers = max(1, self.num_layers // 2)
            if adviser_window is None:
                adviser_window = self.window_size
            # Adviser gets its own multilayered sliding window, cross-connected to main agent
            self.adviser = SessionAdviser(llm_model=adviser_llm_model, adviser_layers=adviser_layers, window_size=adviser_window)
        # Auto-load token cache if file exists
        if self.token_cache_file and Path(self.token_cache_file).exists():
            try:
                # Try BFLS compressor if available
                bfls_path = Path("D:/agent/-BFLS-Bitdrop-fold-layer-slide-main/bfls/target/release/bfls.exe")
                compressor = None
                if bfls_path.exists():
                    from .bfls_compressor import BFLSCompressor
                    compressor = BFLSCompressor(bfls_path)
                self.token_cache.load_from_file(self.token_cache_file, compressor)
            except Exception:
                logger.debug("LayeredAgent token cache load failed", exc_info=True)
        
        for i in range(num_layers):
            # Each layer gets its own memory file
            layer_dir = base_config.memory_file.parent / "layers"
            layer_dir.mkdir(parents=True, exist_ok=True)
            layer_config = AgentConfig(
                workspace=base_config.workspace,
                api_provider=base_config.api_provider,
                model=base_config.model,
                memory_file=layer_dir / f"memory_layer_{i}.json"
            )
            agent = StrataAgent(layer_config)
            self.layers.append(agent)
        
        # Sliding window buffers between layers
        self.windows: List[deque] = [deque(maxlen=window_size) for _ in range(num_layers - 1)]
    
    def relay_up(self, layer_idx: int, message: str):
        """Relay message from layer_idx to layer_idx+1 via sliding window with token reuse."""
        # Summarize before relay and enforce token budget
        summary = self.summarizer.summarize(message, task_type="relay")
        # Structural memory enhancement for performance: token-budgeted summarize
        agent = self.layers[layer_idx] if layer_idx < len(self.layers) else None
        if agent and getattr(agent, 'structural_bridge', None):
            try:
                item_id = abs(hash(message)) % 1000000
                summary = agent._structural_summarize(summary, item_id)
            except Exception:
                logger.debug("LayeredAgent relay summarize failed", exc_info=True)
        # Semantic dedupe: skip if similar to existing window entries
        from difflib import SequenceMatcher
        if layer_idx < len(self.windows):
            window = self.windows[layer_idx]
            for existing_h in window:
                existing_txt = self.token_cache.retrieve(existing_h)
                if existing_txt and SequenceMatcher(None, summary, existing_txt).ratio() > 0.85:
                    # Similar content already present, skip relay
                    if self.adviser:
                        try:
                            self.adviser.relay_up(layer_idx, summary)
                        except Exception:
                            logger.debug("LayeredAgent adviser relay_up failed", exc_info=True)
                    return
        # Store raw for fallback and summary for fast path
        raw_h = self.token_cache.store(message)
        summary_h = self.token_cache.store(summary)
        if layer_idx < len(self.windows):
            self.windows[layer_idx].append(summary_h)
        # Cross-connect to adviser sliding window for fast communication
        if self.adviser:
            try:
                self.adviser.relay_up(layer_idx, summary)
            except Exception:
                logger.debug("LayeredAgent adviser relay_up failed", exc_info=True)
    
    def relay_down(self, layer_idx: int) -> str:
        """Get latest context from layer below via sliding window with token reuse."""
        texts = []
        if layer_idx > 0:
            window = self.windows[layer_idx - 1]
            for h in window:
                txt = self.token_cache.retrieve(h)
                if txt:
                    texts.append(txt)
        # Cross-connect adviser sliding window context
        if self.adviser:
            try:
                adviser_ctx = self.adviser.relay_down(layer_idx)
                if adviser_ctx:
                    texts.append(f"Adviser context:\n{adviser_ctx}")
            except Exception:
                logger.debug("LayeredAgent adviser relay_down failed", exc_info=True)
        return "\n".join(texts)

    def get_relevant_context(self, query: str, max_items: int = 5) -> str:
        """Retrieve relevant past plans/decisions via index for faster relevance-based context."""
        try:
            # Fetch wider pool for re-ranking
            pool_size = max_items * 4
            results = self.index.search(query, max_results=pool_size)
            # Simple heuristic re-ranking: keyword overlap score
            q_terms = set(query.lower().split())
            scored = []
            for r in results:
                txt = r.get('text') or r.get('doc') or ""
                if not txt:
                    continue
                # Score by term overlap and length penalty
                terms = set(txt.lower().split())
                overlap = len(q_terms & terms)
                score = overlap / max(1, len(terms) ** 0.5)
                scored.append((score, txt))
            # Sort by score descending
            scored.sort(key=lambda x: x[0], reverse=True)
            # Deduplicate and hydrate top items only
            seen = set()
            uniq = []
            for _, t in scored:
                if t not in seen:
                    seen.add(t)
                    uniq.append(t)
                    if len(uniq) >= max_items:
                        break
            # Hydrate only top 3 fully, truncate rest
            final = []
            for i, t in enumerate(uniq):
                if i < 3:
                    final.append(t)
                else:
                    # Truncate to keep tokens low
                    final.append(t[:500])
            return "\n".join(final)
        except Exception:
            return ""

    @staticmethod
    def _is_simple_work(task: str) -> bool:
        """Heuristic gate for cheap/simple work suitable for sub-agents."""
        t = task.lower()
        keywords = ['lint', 'format', 'validate', 'summarize', 'check', 'review', 'test', 'verify']
        return any(k in t for k in keywords)

    @staticmethod
    def _choose_cheaper_model(parent_model: str) -> str:
        """Auto-select a cheaper model for sub-agents if possible."""
        m = parent_model.lower()
        # Simple heuristic mappings
        if 'claude-3-5' in m or 'claude-3.5' in m or 'sonnet' in m:
            return 'claude-3-haiku'  # cheaper Claude
        if 'gpt-4' in m:
            return 'gpt-3.5-turbo'
        if 'gpt-4o' in m:
            return 'gpt-4o-mini'
        # Fallback to parent model
        return parent_model

    @staticmethod
    def _estimate_layers(workspace) -> int:
        """Estimate optimal number of layers based on file size and memory restraints with safety guards."""
        # Cache results to avoid repeated workspace walks
        key = str(Path(workspace).resolve())
        cache = LayeredAgent._layer_estimate_cache
        if key in cache:
            return cache[key]
        workspace = Path(workspace)
        # Estimate available memory
        try:
            import psutil
            avail_bytes = psutil.virtual_memory().available
        except Exception:
            avail_bytes = 256 * 1024 * 1024

        # Safety guard: minimum RAM threshold
        MIN_RAM = 256 * 1024 * 1024  # 256 MB
        if avail_bytes < MIN_RAM:
            # Too little memory, stay minimal
            cache[key] = 2
            return 2

        # Quick file size / count estimate with cap to avoid long walks
        file_count = 0
        total_bytes = 0
        try:
            for p in workspace.rglob('*'):
                if p.is_file():
                    file_count += 1
                    if file_count <= 2000:
                        try:
                            total_bytes += p.stat().st_size
                        except Exception:
                            logger.debug("LayeredAgent layer-size estimate failed", exc_info=True)
                    if file_count > 10000:
                        break
        except Exception:
            logger.debug("LayeredAgent layer estimate failed", exc_info=True)

        # Heuristics
        mem_gb = max(0.1, avail_bytes / (1024**3))
        mem_factor = max(1, int(mem_gb * 0.5))
        size_mb = total_bytes / (1024 * 1024)
        size_factor = 1 + min(5, file_count // 500) + min(5, int(size_mb / 50))

        # Initial estimate bounded
        num = max(2, min(8, mem_factor + size_factor))

        # Memory budget protection: assume ~50 MB per layer for agent + memory
        MEM_PER_LAYER = 50 * 1024 * 1024
        max_by_memory = max(2, int((avail_bytes * 0.2) // MEM_PER_LAYER))  # use max 20% RAM
        num = min(num, max_by_memory)

        # Hard safety caps
        num = max(2, min(8, num))
        cache[key] = num
        return num
    
    def process_task(self, task: str) -> Dict[str, Any]:
        """Process task through layered agents bottom-up with optional hierarchical sub-agents."""
        results = {}
        # Run adviser in parallel with bottom layer for speed
        adviser_future = None
        if self.adviser:
            with ThreadPoolExecutor(max_workers=2) as ex:
                adviser_future = ex.submit(self.adviser.advise, task)
                bottom_agent = self.layers[0]
                bottom_plan = bottom_agent.receive_task(task)
        else:
            bottom_agent = self.layers[0]
            bottom_plan = bottom_agent.receive_task(task)
        # Collect adviser result
        if adviser_future:
            try:
                advice = adviser_future.result(timeout=10)
                results["adviser_note"] = advice
                # Cross-connect adviser note into layer 0 window for downstream layers
                self.relay_up(0, f"Adviser: {advice[:200]}")
            except Exception:
                results["adviser_note"] = "Adviser timed out"
        results["layer_0_plan"] = bottom_plan
        # Index plan for fast retrieval
        try:
            import hashlib
            doc_id = hashlib.sha256(bottom_plan.encode()).hexdigest()[:8]
            self.index.index_document(doc_id, bottom_plan, {"type": "plan", "layer": 0})
        except Exception:
            logger.debug("LayeredAgent plan index failed", exc_info=True)
        
        # Relay summary up
        summary = f"Layer 0 processed task: {task[:100]}"
        self.relay_up(0, summary)
        
        # Collect sub-agent jobs for parallel execution
        sub_jobs = []
        # Middle and top layers process with context from below
        for i in range(1, self.num_layers):
            window_context = self.relay_down(i)
            # Augment with index-based relevant context for speed and relevance
            # Enable index augmentation automatically when it will be beneficial
            relevant_context = ""
            try:
                total_docs = self.index.stats().get('total_docs', 0)
                # Automatic threshold: enable index when it has more docs than window can cover
                # and at least a small base to amortize search cost
                auto_threshold = max(10, self.window_size * self.num_layers)
                if total_docs > auto_threshold:
                    relevant_context = self.get_relevant_context(task, max_items=3)
            except Exception:
                relevant_context = ""
            combined_context = window_context
            if relevant_context:
                combined_context = combined_context + "\n\nRelevant past context:\n" + relevant_context
            agent = self.layers[i]
            enriched_task = f"{task}\n\nContext from lower layer:\n{combined_context}"
            plan = agent.receive_task(enriched_task)
            results[f"layer_{i}_plan"] = plan
            # Index plan for fast retrieval
            try:
                import hashlib
                doc_id = hashlib.sha256(plan.encode()).hexdigest()[:8]
                self.index.index_document(doc_id, plan, {"type": "plan", "layer": i})
            except Exception:
                logger.debug("LayeredAgent layer plan index failed", exc_info=True)
            layer_summary = f"Layer {i} processed with context"
            self.relay_up(i, layer_summary)

            # Heuristic gate + hierarchical sub-agent for simple work
            if self.sub_agent_layers > 0 and self._is_simple_work(enriched_task):
                sub_window = max(1, self.window_size // 2)
                # Auto-select cheaper model if not explicitly set
                if self.sub_agent_model:
                    sub_model = self.sub_agent_model
                else:
                    sub_model = self._choose_cheaper_model(self.layers[0].config.model)
                layer_dir = self.layers[0].config.memory_file.parent / "layers"
                layer_dir.mkdir(parents=True, exist_ok=True)
                sub_config = AgentConfig(
                    workspace=self.layers[0].config.workspace,
                    api_provider=self.layers[0].config.api_provider,
                    model=sub_model,
                    memory_file=layer_dir / f"memory_layer_{i}_sub.json"
                )
                sub_task = f"Sub-task for layer {i}: {enriched_task}"
                # Prepare job closure capturing task
                def make_sub_job(idx, cfg, layers, win, task_str):
                    def job():
                        try:
                            sub_agent = LayeredAgent(
                                cfg,
                                num_layers=layers,
                                window_size=win,
                                sub_agent_layers=0,
                                sub_agent_model=self.sub_agent_model,
                                sub_agent_parallel=self.sub_agent_parallel
                            )
                            return idx, sub_agent.process_task(task_str)
                        except Exception as e:
                            return idx, {"error": str(e)}
                    return job
                sub_jobs.append(make_sub_job(i, sub_config, self.sub_agent_layers, sub_window, sub_task))

        # Execute sub-agents in parallel if enabled
        if sub_jobs and self.sub_agent_parallel:
            with ThreadPoolExecutor(max_workers=min(len(sub_jobs), 4)) as ex:
                futures = [ex.submit(job) for job in sub_jobs]
                for fut in futures:
                    idx, sub_result = fut.result()
                    if "error" in sub_result:
                        results[f"layer_{idx}_sub_agent_error"] = sub_result["error"]
                    else:
                        results[f"layer_{idx}_sub_agent"] = {
                            "num_layers": sub_result["num_layers"],
                            "window_size": sub_result["window_size"],
                            "summary": f"Sub-agent processed layer {idx} simple work"
                        }
                        self.relay_up(idx, f"Sub-agent for layer {idx} completed")
        else:
            # Fallback sequential
            for job in sub_jobs:
                idx, sub_result = job()
                if "error" in sub_result:
                    results[f"layer_{idx}_sub_agent_error"] = sub_result["error"]
                else:
                    results[f"layer_{idx}_sub_agent"] = {
                        "num_layers": sub_result["num_layers"],
                        "window_size": sub_result["window_size"],
                        "summary": f"Sub-agent processed layer {idx} simple work"
                    }
                    self.relay_up(idx, f"Sub-agent for layer {idx} completed")
        
        return {
            "num_layers": self.num_layers,
            "window_size": self.window_size,
            "sub_agent_layers": self.sub_agent_layers,
            "results": results,
            "windows": [list(w) for w in self.windows],
            "token_cache_stats": self.token_cache.stats()
        }
    
    def __del__(self):
        # Auto-save token cache on shutdown with BFLS if file configured
        if getattr(self, 'token_cache_file', None):
            try:
                bfls_path = Path("D:/agent/-BFLS-Bitdrop-fold-layer-slide-main/bfls/target/release/bfls.exe")
                compressor = None
                if bfls_path.exists():
                    from .bfls_compressor import BFLSCompressor
                    compressor = BFLSCompressor(bfls_path)
                self.token_cache.save_to_file(self.token_cache_file, compressor)
            except Exception:
                logger.debug("LayeredAgent token cache shutdown save failed", exc_info=True)

    def get_layer_status(self) -> List[Dict[str, Any]]:
        status = []
        for i, agent in enumerate(self.layers):
            status.append({
                "layer": i,
                "memory_tasks": len(agent.memory.data.get("tasks", [])),
                "memory_decisions": len(agent.memory.data.get("decisions", []))
            })
        return status
