# Strata Agent Architecture

## Mission
Build a coding agent similar to Strata.

## Core Behavior
1. Analyze before editing
2. Plan before acting
3. Make minimal changes
4. Run verification
5. Explain reasoning
6. Maintain memory

## Tools
- Read File
- Write File
- Search Code
- Run Terminal
- Git Status
- Git Diff

## Success Criteria
The agent can:
- Open a repository
- Understand its structure
- Implement requested features
- Run tests
- Fix failures
- Produce a clean summary

## System Components

### Phase 1 - Foundation
- Project structure
- STRATA.md
- AGENTS.md
- Architecture document
- Basic agent loop:
  * receive task
  * create plan
  * execute tool calls
  * summarize results

### Phase 2 - Capabilities ✓ COMPLETE
- File system tools: list_dir, find_files, edit_file
- Terminal tools: run_command with timeout, run_commands batch, is_command_available
- Memory system: decisions, file_changes, repo_snapshots, backward compatible load
- Repo analysis: RepoAnalyzer with structure, key files, file types, summarize

### Phase 3 - Autonomy ✓ COMPLETE
- Autonomous code editing: CodeEditor with apply_edit, create_file, diff tracking
- Test execution: TestRunner with command detection, run_tests, parse_failures
- Self-correction: SelfCorrector with validation loop, failure parsing, heuristic correction

### Phase 4 - Production Integration ✓
- LLM integration: LLMClient stub for Strata/OpenAI compatible APIs, plan_task, generate_code
- Git integration: GitTools for status, diff, log
- Memory search: search_memory for tasks/decisions/changes
- Enhanced agent loop with git status/diff and LLM planning

### Phase 5 - Production Hardening ✓
- Unit tests: tests/test_file_tools.py, tests/test_memory.py, run_tests.py
- Packaging: setup.py, pyproject.toml, console script entry point
- CLI enhancements: --json, --memory-file, better plan parsing

### Phase 6 - Advanced Autonomy ✓
- AST analysis: ASTAnalyzer with CodeVisitor for Python functions/classes/imports
- Plugin system: BasePlugin, plugins/lint_plugin.py scaffold
- Agent integration: AST sample analysis in execute_plan

### Phase 7 - Plugin Runtime & Advanced Self-Correction ✓
- PluginManager: dynamic loading of plugins from plugins dir
- AST-enhanced self-correction: SelfCorrector uses ASTAnalyzer for import failures
- Agent integration: plugins executed during plan execution

### Phase 8 - Observability & Configuration ✓
- Structured logging: logger.py with console/file handlers
- Config loading: config_loader.py from JSON, CLI --config support
- Example config.json and CLI integration

### Phase 9 - Documentation & Developer Experience ✓
- Auto documentation generator: doc_generator.py with inspect-based markdown output
- Makefile with test/run/docs/clean targets
- Docs folder auto-generated from strata_agent package

### Phase 10 - Layered Agent Architecture ✓
- LayeredAgent with fixed-size layers and sliding window relay
- Each layer has independent memory and StrataAgent instance
- Bottom-up processing with context relay via deque windows
- Scalable depth for complex work
- CLI integration: --layers and --window flags

### Phase 11 - Master-Delta Memory ✓
- Memory system refactored to master-delta model
- Master snapshot fixed, changes stored as append deltas
- Backward compatible migration from legacy format
- Deltas applied on load, minimal write amplification

### Phase 12 - Token Reuse & Efficiency ✓
- TokenCache with content-addressed hashing for deduplication
- LayeredAgent integrates token cache for sliding window relay
- Messages stored once, referenced by hash across layers
- Token cache stats exposed for monitoring

### Phase 13 - Multi-Layered Token Cache ✓
- LayeredTokenCache with fixed-size layers and depth growth
- Each layer has fixed size, new layers added as needed
- Sliding window per layer, tokens propagate through depth
- Integrates with LayeredAgent for token reuse at scale

### Phase 14 - Benchmarking & Validation ✓
- benchmark.py with speed and correctness tests
- Memory delta, layered agent, token cache, AST, repo analyzer benchmarks
- All benchmarks passing with timing metrics

### Phase 15 - Optional GPU Acceleration ✓
- gpu_accelerator.py with torch/cuda detection and fallback
- LayeredTokenCache integrates GPUAccelerator for batch ops
- Optional GPU path for token hashing/embedding similarity
- Graceful CPU fallback when GPU unavailable

### Phase 16 - BFLS Compression Integration ✓
- bfls_compressor.py wrapper for BitDrop Fold-Layer-Slide compression
- Memory persistence now always-on BFLS compressed .json.bfls
- Master-delta memory files compressed on save, decompressed on load
- Best use: large memory deltas, logs, token cache dumps
- Agent always initializes BFLS compressor if bfls.exe exists

### Phase 17 - BFLS Everywhere ✓
- CompressedIO utility for generic compressed I/O
- FileTools.write_file auto-compresses files >1KB via BFLS
- FileTools.read_file auto-decompresses .bfls
- Benefits: logs, configs, code edits, token cache dumps all compress transparently

### Phase 18 - Multi-Layered Memory with Sliding Window & Cross-Connect ✓
- LayeredMemory implements fixed-size layers growing in depth with per-layer sliding windows
- Interface parity with Memory: add_plan, add_decision, record_change, snapshot_repo, search_memory, get_recent_tasks
- Master-delta model preserved per layer with always-on BFLS compression
- Cross-connect linking between adjacent layers with bidirectional sliding-window propagation
- Deduplication via content hashing prevents duplicate window entries; summary compression reduces relay size
- Existing layers auto-loaded on init for long-lived persistence
- Agent defaults to LayeredMemory with BFLS compressor
- Benchmarks confirm memory delta + layered memory + BFLS performance

### Phase 19 - Ethical Decision Weighting & Reward/Punishment ✓
- ethics.py provides EthicsPolicy, EthicsScorer, EthicalMemoryAdapter
- Weighted rules for security, privacy, legal, integrity with reward/punishment scoring
- Agent records decisions with ethical score metadata, blocks actions below threshold
- Cumulative ethics score influences agent focus and prevents unethical actions like hacking
- Production-grade, no stubs, integrates with LayeredMemory and agent loop

### Phase 20 - Multi-Cross-Layer Scratchpad for Extended Context ✓
- scratchpad.py implements ScratchpadManager with fixed-size layers growing in depth
- Cross-connect sliding windows with token reuse via LayeredTokenCache
- build_context aggregates across layers with dedupe and summary compression
- Integrated into Agent.receive_task and execute_plan for extended LLM context window
- BFLS-compressible persistence for long-running sessions

### Phase 21 - Project Mapping & Grouped Planning ✓
- project_map.py implements ProjectMap with file nodes, modules, dependencies
- Groups files by module, type, and size for impact-aware planning
- planning_map produces dependency subgraph and grouped views for thought gathering
- Integrated into receive_task to build map summary and feed into scratchpad context
- Enables agent to map out project structure and group planning by impact

### Phase 22 - Multi-Layered Index with Sliding Window ✓
- index.py implements MultiLayeredIndex with fixed-size layers and sliding window
- Inverted index per layer, cross-layer search with token reuse
- Integrated into LayeredMemory for fast search_memory lookups
- Pre-compiled tokenization and index-first search with fallback improves speed and accuracy
- AST-based import analysis in project_map for accurate dependency mapping

### Phase 23 - Thought Compression with BFLS ✓
- ScratchpadManager now compresses thoughts using BFLS before storage
- In-memory compression increases effective context window size
- Decompression on read preserves accuracy
- Integrated with multi-cross-layer scratchpad for extended context

## Technology Stack
- Python-based
- CLI interface
- GPT/Strata-compatible APIs
- Project memory persistence

### Phase 24 - Speed Optimizations & Summarization ✓
- Summarizer with cheap-model fallback and token budget per layer
- Summarize-before-relay with raw+summary storage, upper layers read summary by default
- Token budget auto-tuned to RAM, enforced via summarization
- Incremental indexing and lazy mtime-cached history loading for adviser
- Prune dead windows and token cache entries with low refs
- Relevance-first retrieval with re-ranking and partial hydration
- Batch token cache writes and semantic dedupe via SequenceMatcher
- Adaptive adviser layers/window and auto-tuning CLI flags
- Multilayered adviser with cross-connected sliding windows

### Phase 25 - Rust Layered Memory, Structural Memory, Journal/Diary/Day Planner ✓
- `memory_system-main/src/memory_system/layered/mod.rs` implements `LayeredMemorySystem` with fixed-size layers, sliding windows, token-cache dedupe, adaptive token budget, reference-counted pruning, `chunk_group` clustering.
- Benchmark: 1,000 items across 4 layers in ~1.8 ms.
- Structural memory integration via `MemoryStructBridge`; automatic summarization before relay.
- Journal, Diary, DayPlanner workspaces wired in Rust and exposed via `memory_struct` binary and Python bridge.
- Agent-owned tokens generated offline via structural summarization, stored in DayPlanner/Journal; LLM only sees top-k hydrated summaries.
- Model gating: simple tasks handled by agent tokens only; LLM called only when needed.
- Performance boost for code writing via reduced LLM calls, extended effective context ~26× via BFLS + agent tokens.

### Phase 26 - Documentation & Model Usage Guide ✓
- Updated README.md, STRATA.md, AGENTS.md, ARCHITECTURE.md with detailed usage instructions for user-supplied LLM models.
- Instructions for building Rust bridges, configuring models, layer parameters, adviser, BFLS paths, journal/diary/day planner access.
- Documentation covers token budget, context extension, performance tuning.
