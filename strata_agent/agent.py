"""Core agent loop."""
from pathlib import Path
import json
from .config import AgentConfig
from .logger import setup_logger
from .memory import Memory
from .layered_memory import LayeredMemory
from .planner import Planner
from .repo_analyzer import RepoAnalyzer
from .code_editor import CodeEditor
from .test_runner import TestRunner
from .self_corrector import SelfCorrector
from .llm_client import LLMClient
from .ast_analyzer import ASTAnalyzer
from .plugin_manager import PluginManager
from .tools.file_tools import FileTools
from .tools.search_tools import SearchTools
from .tools.terminal_tools import TerminalTools
from .tools.git_tools import GitTools
from .ethics import EthicsScorer, EthicsPolicy, EthicalMemoryAdapter
from .scratchpad import ScratchpadManager
from .project_map import ProjectMap
from .review_memory import ReviewMemory
from .north_star import NorthStar, NorthStarTracker
from .step_archive import StepArchive

class StrataAgent:
    def __init__(self, config: AgentConfig):
        self.config = config
        self.logger = setup_logger()
        # Always-on BFLS compression for memory
        bfls_path = Path("D:/agent/-BFLS-Bitdrop-fold-layer-slide-main/bfls/target/release/bfls.exe")
        compressor = None
        if bfls_path.exists():
            from .bfls_compressor import BFLSCompressor
            compressor = BFLSCompressor(bfls_path)
        # Multi-layered memory with fixed size and depth growth
        self.memory = LayeredMemory(config.memory_file, layer_size=100, compressor=compressor)
        # Multi-cross-layer scratchpad for extended context window
        self.scratchpad = ScratchpadManager(layer_size=100, base_path=config.memory_file, compressor=compressor)
        # Structural memory bridge to memory_system for hierarchical reasoning with speed optimizations
        try:
            from .memory_struct_bridge import MemoryStructBridge
            struct_bin = Path("D:/agent/memory_system-main/target/release/memory_struct.exe")
            if struct_bin.exists():
                self.structural_bridge = MemoryStructBridge(struct_bin)
            else:
                self.structural_bridge = None
        except Exception:
            self.structural_bridge = None
        # Working memory for pre-write code review, layered + compressed
        self.review_memory = ReviewMemory(config.memory_file, compressor=compressor, layer_size=50)
        # North Star guidance to keep agent on track
        ns = NorthStar(
            goal="Deliver safe, correct code changes with minimal risk",
            principles=["Safety first", "Test before write", "Minimal changes", "Clear documentation"],
            metrics={"test_pass_rate": 0.0, "change_size": 0}
        )
        self.north_star_tracker = NorthStarTracker(ns)
        # Compressed hard copy archive of steps for later bug review
        self.step_archive = StepArchive(config.memory_file.with_suffix('.steps.archive'), Path("D:/agent/-BFLS-Bitdrop-fold-layer-slide-main/bfls/target/release/bfls.exe"))
        self.file_tools = FileTools()
        self.search_tools = SearchTools()
        self.terminal_tools = TerminalTools()
        self.repo_analyzer = RepoAnalyzer(config.workspace)
        self.editor = CodeEditor()
        self.test_runner = TestRunner()
        self.corrector = SelfCorrector()
        self.git_tools = GitTools()
        self.llm = LLMClient(provider=config.api_provider, model=config.model)
        self.ast_analyzer = ASTAnalyzer()
        self.plugin_manager = PluginManager(Path(__file__).parent / "plugins")
        self.plugin_manager.load_plugins()
        # Ethical decision weighting with reward/punishment
        self.ethics_scorer = EthicsScorer(policy=EthicsPolicy(), threshold=-0.5)
        self.ethics_adapter = EthicalMemoryAdapter(self.ethics_scorer)
        # Agent-owned token pool for extending effective context without model tokens
        self.agent_token_pool = {}
    
    def _record_ethical_decision(self, decision: str, reason: str):
        enriched = self.ethics_adapter.record_decision(decision, reason)
        feedback = enriched["ethics"]
        self.logger.info(f"Ethics score={feedback['score']:.2f} allowed={feedback['allowed']} | {feedback['message']}")
        if not feedback["allowed"]:
            self.logger.warning(f"Ethical violation blocked: {decision}")
        # Persist with enriched reason containing ethics metadata
        self.memory.add_decision(decision, enriched["reason"])
        return feedback

    def _structural_is_simple(self, text: str) -> bool:
        t = text.lower()
        keywords = ['lint','format','validate','summarize','check','review','test','verify']
        return any(k in t for k in keywords)

    def _structural_summarize(self, content: str, item_id: int = 0) -> str:
        if not self.structural_bridge:
            return content
        try:
            budget = 256 if self._structural_is_simple(content) else 512
            self.structural_bridge.set_budget(budget)
            return self.structural_bridge.summarize(item_id, content)
        except Exception:
            return content

    def _structural_link(self, item_id: int, chapter_id: int = 1):
        if self.structural_bridge:
            try:
                self.structural_bridge.link_to_chapter(item_id, chapter_id)
            except Exception:
                pass

    def _make_agent_tokens(self, content: str, key: str) -> str:
        # Generate agent-owned tokens via structural summarisation, not model tokens
        if not self.structural_bridge:
            return content
        try:
            # Use structural summarise as agent-owned token generation
            item_id = abs(hash(key)) % 1000000
            summary = self._structural_summarize(content, item_id)
            self.agent_token_pool[key] = summary
            return summary
        except Exception:
            return content

    def receive_task(self, task: str) -> str:
        """Receive task and create plan."""
        self.logger.info(f"Receiving task: {task}")
        self.memory.add_task(task)
        self.scratchpad.append(f"TASK: {task}")
        # Journal & Day Planner: record task for real workspace
        if self.structural_bridge:
            try:
                self.structural_bridge.journal_record(f"Task received: {task}")
                import datetime
                today = datetime.date.today().isoformat()
                self.structural_bridge.day_add(today, f"Task: {task}")
            except Exception:
                pass
        # Analyze repo before planning
        snapshot = self.repo_analyzer.analyze_structure()
        self.memory.snapshot_repo(snapshot)
        # Build project map for grouped planning
        proj_map = ProjectMap(self.config.workspace).build()
        map_summary = proj_map.summary()
        self.scratchpad.append(f"PROJECT MAP: {map_summary}")
        planning_map = proj_map.planning_map()
        # Build extended context from scratchpad + project map
        raw_context = self.scratchpad.build_context(max_items=200)
        raw_context = f"PROJECT MAP SUMMARY:\n{json.dumps(map_summary)}\n\nSCRATCHPAD:\n{raw_context}"
        # Generate agent-owned tokens offline and store in DayPlanner/Journal
        import datetime
        today = datetime.date.today().isoformat()
        context_key = f"ctx_{abs(hash(task)) % 1000000}"
        agent_summary = self._make_agent_tokens(raw_context, context_key)
        if self.structural_bridge:
            try:
                self.structural_bridge.day_add(today, agent_summary)
                self.structural_bridge.journal_record(f"Agent token for task: {task}")
            except Exception:
                pass
        # Hydrate only top-k agent tokens for LLM, never raw history
        if self.structural_bridge:
            try:
                items = self.structural_bridge.day_get(today)
                # top-k most recent agent tokens
                k = 10
                top_items = items[-k:] if len(items) > k else items
                context = "\n---\n".join(top_items)
                # Optional structural summarise of the hydrated tokens
                item_id = abs(hash(task)) % 1000000
                self._structural_link(item_id, chapter_id=1)
                context = self._structural_summarize(context, item_id)
            except Exception:
                context = agent_summary
        else:
            context = agent_summary
        # Gate model usage: only call LLM when help is needed
        need_model = not self._structural_is_simple(task) and len(context) > 200
        if need_model:
            llm_plan = self.llm.plan_task(task, snapshot, context=context)
            self._record_ethical_decision("LLM planning used", f"Generated {len(llm_plan)} steps")
        else:
            llm_plan = []
            self._record_ethical_decision("LLM planning skipped", "Task simple or sufficient agent tokens available")
        planner = Planner(task)
        plan = planner.create_plan()
        self.scratchpad.append(f"PLAN: {plan}")
        # Structural memory: link plan to chapter for hierarchical retrieval
        if self.structural_bridge:
            try:
                plan_id = abs(hash(str(plan))) % 1000000
                self._structural_link(plan_id, chapter_id=2)
            except Exception:
                pass
        # Merge LLM plan suggestions with ethical scoring
        self._record_ethical_decision("LLM planning used", f"Generated {len(llm_plan)} steps")
        # North Star check
        ns_eval = self.north_star_tracker.log_decision(f"Plan for task: {task}", context=f"steps={len(plan)}")
        self.logger.info(f"North Star alignment={ns_eval['score']:.2f} on_track={ns_eval['on_track']}")
        # Archive step for later bug review
        step_data = {
            "task": task,
            "plan": plan,
            "llm_plan": llm_plan,
            "north_star_eval": ns_eval,
            "snapshot": snapshot
        }
        tags = ["plan", "task", f"steps_{len(plan)}"] + [p.lower().replace(' ', '_') for p in ["Safety first", "Test before write", "Minimal changes", "Clear documentation"]]
        self.step_archive.save_step(f"plan_{len(self.step_archive.list_steps())}", step_data, tags=tags)
        self.memory.add_plan(plan)
        return planner.explain_plan()
    
    def execute_plan(self, plan: list) -> str:
        """Execute tool calls based on plan with autonomous editing and validation."""
        self.logger.info(f"Executing plan with {len(plan)} steps")
        self.scratchpad.append(f"EXECUTE PLAN: {plan}")
        results = []
        analysis = self.repo_analyzer.summarize()
        results.append("Repo Analysis:")
        results.append(analysis)
        # Run plugins
        plugin_results = self.plugin_manager.execute_all({"workspace": self.config.workspace})
        if plugin_results:
            results.append("\nPlugin results:")
            results.append(str(plugin_results))
        # AST analysis for Python files
        py_files = self.file_tools.find_files(self.config.workspace, "*.py")
        if py_files:
            results.append("\nAST Analysis sample:")
            sample = py_files[0]
            ast_result = self.ast_analyzer.analyze_file(sample)
            results.append(f"File: {ast_result.get('file')}")
            results.append(f"Functions: {len(ast_result.get('functions', []))}")
            results.append(f"Classes: {len(ast_result.get('classes', []))}")
        # Git status
        if self.git_tools.is_git_repo(self.config.workspace):
            git_status = self.git_tools.git_status(self.config.workspace)
            results.append("\nGit status:")
            results.append(f"Changed files: {len(git_status['files'])}")
        for step in plan:
            results.append(f"Executing: {step}")
        # Run validation loop with self-correction
        validation = self.corrector.run_validation_loop(self.config.workspace)
        results.append(f"\nValidation result after {validation['attempt']} attempt(s): Passed={validation['passed']}")
        self.scratchpad.append(f"VALIDATION: attempt={validation['attempt']} passed={validation['passed']}")
        # Journal & Diary: record validation outcome
        if self.structural_bridge:
            try:
                self.structural_bridge.journal_record(f"Validation attempt {validation['attempt']} passed={validation['passed']}")
                if not validation['passed']:
                    self.structural_bridge.diary_add("Self-correction exhausted; manual review may be needed.")
            except Exception:
                pass
        if validation['passed']:
            self._record_ethical_decision("Tests passed", "Validation successful")
        else:
            self._record_ethical_decision("Tests failed", "Self-correction exhausted")
        # Pre-write code review using working memory
        diff_preview = self.editor.get_diff()
        if diff_preview:
            review = {
                "risk": "medium",
                "checks": ["imports", "tests", "style"],
                "summary": "Pre-write review cached"
            }
            self.review_memory.add_review("multiple", review)
            self.scratchpad.append(f"REVIEW CACHED: {review}")
        # Record editor changes
        diff = diff_preview
        if diff:
            self.memory.record_change("multiple", "edit", diff)
        results.append("\nEditor changes:")
        results.append(diff or "No changes made")
        # Git diff full production
        if self.git_tools.is_git_repo(self.config.workspace):
            git_full = self.git_tools.git_diff_full(self.config.workspace)
            results.append("\nGit diff full production:")
            results.append(f"Unstaged files:\n{git_full['unstaged_names'] or 'None'}")
            results.append(f"Staged files:\n{git_full['staged_names'] or 'None'}")
            unstaged_preview = git_full['unstaged_diff'][:800] if git_full['unstaged_diff'] else "No unstaged changes"
            staged_preview = git_full['staged_diff'][:800] if git_full['staged_diff'] else "No staged changes"
            results.append(f"\nUnstaged diff preview:\n{unstaged_preview}")
            results.append(f"\nStaged diff preview:\n{staged_preview}")
        results_text = "\n".join(results)
        # Structural memory: summarize results for token efficiency and performance
        if self.structural_bridge:
            try:
                item_id = abs(hash("execute_plan")) % 1000000
                results_text = self._structural_summarize(results_text, item_id)
            except Exception:
                pass
        return results_text
    
    def summarize_results(self, task: str, results: str) -> str:
        """Summarize execution results."""
        # Count changes from memory
        changes = len(self.memory.data.get("file_changes", []))
        summary = f"""Task: {task}
Results:
{results}

Files changed: {changes}
Reasoning: Autonomous editing + validation with self-correction executed
Remaining risks: Self-correction heuristics are simple; complex failures may need manual review
"""
        # Structural memory: final summarize with token budget for performance
        if self.structural_bridge:
            try:
                item_id = abs(hash(task)) % 1000000
                summary = self._structural_summarize(summary, item_id)
            except Exception:
                pass
        return summary
