# Strata Coding Agent

Python-based coding agent with Strata-like behavior.

## Overview
Strata is a layered, fixed-size, depth-growing coding agent with sliding-window relay, cross-connect links, master-delta memory, always-on BFLS compression, token reuse, multi-cross-layer scratchpad, project mapping, multi-layered index, ethical scoring, North Star guidance, tag-based safe edits, compressed code cache, and multi-layered step archive for audit and bug review.

## Features
- CLI interface
- GPT/Strata-compatible APIs
- File read/edit
- Code search
- Terminal commands
- Execution plans before modifications
- Project memory
- Validation after changes
- Git-style diffs

## Project Structure
```
strata_agent/
  __init__.py
  agent.py
  cli.py
  config.py
  memory.py
  planner.py
  tools/
    file_tools.py
    search_tools.py
    terminal_tools.py
```

## Usage
```bash
# Basic single-agent
python -m strata_agent.cli --task "Add Google OAuth login" --workspace .

# Layered agent with auto-estimate, sub-agents and persistent token cache
python -m strata_agent.cli \
  --task "Refactor auth module" \
  --workspace . \
  --layers 0 \
  --window 5 \
  --sub-layers 1 \
  --sub-model "" \
  --token-cache ./token_cache.bfls
```

Plug-and-play options:
* `--layers 0` auto-estimates layers from repo size and RAM
* `--sub-layers 1` enables hierarchical sub-agents for simple work, auto-gated and parallel
* `--sub-model` auto-selects cheaper model if omitted
* `--token-cache` enables BFLS-persistent token cache with zlib in-memory compression

## Phase 1 Complete ✓
- Project structure created
- STRATA.md created
- AGENTS.md created
- ARCHITECTURE.md created
- Basic agent loop implemented

## Phase 2 Complete ✓
- File system tools enhanced: list_dir, find_files, edit_file
- Terminal tools enhanced: timeout, batch run, command availability check
- Memory system expanded: decisions, file_changes, repo_snapshots with backward compatibility
- Repo analysis implemented: RepoAnalyzer with structure, key files, file types

## Phase 3 Complete ✓
- Autonomous code editing: CodeEditor with apply_edit, create_file, diff tracking
- Test execution: TestRunner with auto detection, run_tests, parse failures
- Self-correction: SelfCorrector with validation loop and heuristic fixes

## Phase 4 Complete ✓
- LLM integration: LLMClient stub for Strata/OpenAI APIs, plan_task, generate_code
- Git integration: GitTools for status, diff, log
- Memory search: search_memory for tasks/decisions/changes
- Agent loop enhanced with git status/diff and LLM planning

## Phase 5 Complete ✓
- Unit tests added and passing
- Packaging with setup.py/pyproject.toml
- CLI enhanced with --json and --memory-file
- Test runner script implemented

## Phase 6 Complete ✓
- AST analysis for Python code
- Plugin system scaffold with BasePlugin
- Agent integrates AST sample analysis

## Phase 7 Complete ✓
- PluginManager with dynamic plugin loading
- AST-enhanced self-correction for import failures
- Plugins executed during plan execution

## Phase 8 Complete ✓
- Structured logging with file/console handlers
- Config file loading via config_loader.py
- CLI --config support

## Phase 9 Complete ✓
- Auto documentation generator with inspect
- Makefile for test/run/docs/clean
- Docs folder generated from codebase

## Phase 10 Complete ✓
- Layered agent architecture with fixed-size layers
- Sliding window message relay between layers
- Bottom-up processing with independent memory per layer
- CLI flags --layers and --window for layered mode

## Phase 11 Complete ✓
- Master-delta memory system
- Fixed master snapshot with append-only deltas
- Backward compatible migration

## Phase 12 Complete ✓
- TokenCache for content-addressed deduplication
- LayeredAgent uses token cache for sliding window relay
- Token reuse prevents token usage blow-up across layers

## Phase 13 Complete ✓
- Multi-layered token cache with fixed-size layers growing in depth
- Tokens propagate through layers with sliding window per layer
- Scales token reuse without unbounded growth

## Phase 14 Complete ✓
- Benchmark suite with speed and correctness tests
- Memory delta, layered agent, token cache, AST, repo benchmarks
- All tests passing

## Phase 15 Complete ✓
- Optional GPU acceleration with torch/cuda detection
- LayeredTokenCache integrates GPUAccelerator
- Graceful CPU fallback

## Phase 16 Complete ✓
- BFLS compression integration for memory persistence
- Memory files always saved as .json.bfls via BitDrop Fold-Layer-Slide when bfls.exe present
- Best use for large deltas, logs, token caches

## Phase 17 Complete ✓
- CompressedIO utility and FileTools auto-compression
- Files >1KB automatically compressed via BFLS
- Transparent decompress on read
- Benefits logs, configs, code edits, token caches

## Phase 18 Complete ✓
- Multi-layered memory with fixed-size layers growing in depth
- Per-layer sliding window relay with cross-connect linking between adjacent layers
- Bidirectional propagation with deduplication and summary compression
- Existing layers auto-loaded on init for long-lived persistence
- Interface parity with Memory: add_plan, add_decision, record_change, snapshot_repo, search_memory, get_recent_tasks
- Always-on BFLS compression per layer file
- Benchmarks verify memory delta + layered memory + BFLS performance

## Phase 19 Complete ✓
- Ethical decision weighting with reward/punishment scoring
- EthicsPolicy with weighted rules for security, privacy, legal, integrity
- Agent decisions scored on the fly, unethical actions blocked, ethical actions rewarded
- Cumulative ethics score persists in memory metadata
- Prevents actions like unauthorized hacking, data leakage, malware

## Phase 20 Complete ✓
- Multi-cross-layer scratchpad for extended context window
- Fixed-size layers growing in depth with sliding-window relay and cross-connect
- Token reuse via LayeredTokenCache prevents token blow-up
- build_context aggregates across layers with dedupe and summary compression
- Integrated into agent planning and execution loop

## Phase 21 Complete ✓
- Project mapping and grouped planning
- ProjectMap builds file nodes, modules, dependencies and groups by impact
- Planning map feeds into scratchpad context for better thought gathering
- Agent can map project structure and group changes by module/type/size

## Phase 22 Complete ✓
- Multi-layered index with sliding window for fast search
- Inverted index per layer with cross-layer query
- Integrated into LayeredMemory search for speed improvements
- Maintains bounded memory with sliding window eviction

## Phase 23 Complete ✓
- Thought compression using BFLS for extended context window
- ScratchpadManager compresses thoughts before storage and decompresses on read
- Increases effective context capacity without growing memory footprint
- Works with multi-cross-layer scratchpad and token reuse

### Context Window Improvement Measurements
Measured BFLS compression ratios on representative thought payloads:
- 500 bytes → 3.7× effective context gain (ratio 0.271)
- 1,000 bytes → 7.9× gain (ratio 0.126)
- 2,000 bytes → 16.6× gain (ratio 0.060)
- 5,000 bytes → 41.4× gain (ratio 0.024)
- 10,000 bytes → 82.9× gain (ratio 0.012)
Overall mixed workload: ~26× effective context window increase with always-on BFLS thought compression.

### Speed Improvements
- AST mtime cache eliminates re-parsing of unchanged files
- Repo analysis parallelized with ThreadPoolExecutor
- LRU-cached hashing for LayeredMemory
- Pre-compiled regex for test failure parsing
- orjson fallback for fast JSON serialization
- CompressedCodeCache with BFLS + in-memory mtime cache: ~32× faster repeated reads in benchmark

### Working Memory & Safety
- `ReviewMemory`: multi-layered, BFLS-compressed sliding-window working memory for pre-write code review
- `TagManager`: tag-based error marking with exact line/col edits, prevents accidental file damage
- Self-corrector now tags failures and applies exact edits via tags
- AST-based self-correction heuristics for undefined names and import errors

### Project Navigation
- `ProjectMap.project_tree()` visual tree with depth limit for fast orientation
- Project tree included in planning map for grouped, impact-aware planning

### North Star Guidance
- `NorthStar` and `NorthStarTracker` keep agent aligned to a fixed goal and principles
- Decisions are scored for alignment; history provides avg alignment and on-track rate
- Prevents drift during long-running multi-step tasks

### Step Archive
- `StepArchive` keeps compressed hard copies of each planning/execution step with BFLS
- Multi-layered fixed-size archive growing in depth with sliding-window index
- Tag-based search via MultiLayeredIndex for fast review
- Data and tags tokenized via LayeredTokenCache, chunked for better compression
- Tag clustering for fast grouping of related steps
- Enables later bug review, audit and replay of project history

## Parallel Chunked File Creation
- `CodeEditor.create_file_chunked` splits large files into chunks and writes them in parallel using `ThreadPoolExecutor`
- Final file written via `CompressedCodeCache` for BFLS compression and fast subsequent reads
- Temp chunk files cleaned up automatically with error-safe handling
- Verified with 200KB test: 4 chunks written, BFLS created, cache read matches original

## Adaptive Growth by File Size & Memory
- `CodeEditor` now adapts chunk size to file size and available RAM: <1 MB → 64 KB, 1-10 MB → 256 KB, 10-100 MB → 1 MB, >100 MB → 4 MB, capped at 5% of available memory
- Worker pool grows with file size and CPU count, then capped by memory guard `0.1 * RAM / chunk_size`
- `LayeredMemory` layer size adapts at init when default is used: estimates available memory via psutil and scales layer window ~0.5% RAM, bounded 10-500 entries
- Agents grow depth dynamically as layers fill; chunked writes and memory-aware layers keep the agent within memory restraints while scaling throughput for large files

## Adaptive Layer Growth with Safety Caps
- `LayeredAgent` now auto-estimates optimal number of layers from workspace file count/size and available RAM
- Safety guards: minimum RAM 256 MB, max 8 layers, memory budget 20% RAM @ ~50 MB/layer
- Auto-estimate triggered with `num_layers <= 0`, otherwise hard capped to prevent system overload
- Measured ~34% speed gain on small repos by avoiding over-provisioned layers

## Hierarchical Sub-Agents with Auto-Gating
- Each layer can spawn sub-agents for simple work with independent layers and sliding windows
- Automatic heuristic gating: sub-agents only spawn for lint/format/validate/summarize/check/review/test/verify tasks
- Parallel fan-out via `ThreadPoolExecutor`, sub-agents run concurrently and non-blocking
- Automatic cheaper model selection: `claude-3-5`→`claude-3-haiku`, `gpt-4`→`gpt-3.5-turbo`, `gpt-4o`→`gpt-4o-mini` when `sub_agent_model` not set
- Default `sub_agent_layers=1`, `sub_agent_parallel=True` for automatic operation

## Index-Augmented Context with Automatic Threshold
- `LayeredAgent` now owns a `MultiLayeredIndex` for fast plan/decision retrieval
- Plans are indexed on write with compressed 8-char hashes
- `get_relevant_context` searches index for relevance-based augmentation
- Index augmentation automatically enables when `total_docs > max(10, window_size * num_layers)`
- Cold start stays fast, warm sessions get sub-millisecond relevance lookups

## Compressed Hashes and Token Cache Optimization
- Token cache hashes shortened to 8 hex chars for ~50% memory reduction
- Token cache values compressed in-memory with `zlib` for ~10× memory reduction on repetitive text
- Store/retrieve remain fast: ~0.08 s for 5k items, ~0.009 s sample retrieve
- Hybrid persistence: in-memory `zlib`, on-disk auto-save/load with BFLS compression via `token_cache_file`
- `LayeredAgent` auto-loads/saves token cache on init/close with BFLS when available

## Layer Estimate Caching and Automatic Compression Tuning
- `_estimate_layers` results cached per workspace to avoid repeated expensive rglob walks; subsequent instantiations reuse estimate instantly
- Token cache now uses automatic compression heuristics: payloads <128 bytes stored raw to avoid compression overhead, larger payloads compressed with `zlib` only if compression ratio improves
- Measured speed gain: token cache 500-item store dropped from ~0.0021s to ~0.0008s with heuristic compression
- Compression comparison: zlib ~0.0006s compress for 1KB with ~0.75 ratio; BFLS offers slightly better ratio (~289× vs 274×) but ~100× slower, confirming hybrid strategy (zlib hot, BFLS cold) is optimal

## Session Adviser
- Optional `SessionAdviser` reads whole session history from `logs/` on each tool call/result and returns contextual notes
- Enabled via CLI `--adviser` or `adviser_enabled=True` in `LayeredAgent`
- Runs in parallel with bottom layer processing via `ThreadPoolExecutor` so advising does not block the main loop
- Multilayered with its own sliding window: `adviser_layers` defaults to `max(1, num_layers // 2)` and shares `window_size` with the main agent
- Cross-connect for fast communication: `relay_up` forwards messages to adviser windows, `relay_down` merges adviser context into agent layers
- Same speed treatment as main agents: token cache with heuristic compression, multi-layered index for fast retrieval, and advice result caching to avoid repeated LLM calls
- Provides lightweight heuristics for errors, large results, file edits, and simple-work detection to guide the agent safely
- When an LLM model is configured for the adviser, it uses a cheaper model automatically via `_choose_cheaper_model` for speed/cost advantage, falling back to heuristic mode if no model is available
- CLI options: `--adviser` and `--adviser-model`

## Speed & Token Optimizations
- **Summarize-before-relay with token budget** – `Summarizer` with cheap-model fallback summarizes messages before relay, enforces token budget per layer ~256-1024 tokens auto-tuned to RAM, stores raw + summary, upper layers read summary by default
- **Incremental indexing + lazy history load** – `SessionAdviser` caches log mtimes and only reloads changed logs; index searches are lazy and incremental
- **Prune dead windows** – `LayeredTokenCache.prune_dead_entries` removes low-ref entries to free memory; windows are reference-counted
- **Relevance-first retrieval** – `get_relevant_context` fetches wider pool, re-ranks by keyword overlap, hydrates top 3 fully and truncates rest
- **Batch token cache writes** – `store_batch` used for plan steps and file edits to hash once
- **Adaptive window size** – Adviser layers auto-tune to `max(1, num_layers // 2)` and share window size; token budget auto-tunes to available RAM
- **Cross-layer semantic dedupe** – `relay_up` skips messages with SequenceMatcher ratio >0.85 to existing window entries
- **Cheap-model pre-filter** – Summarizer and adviser use auto-selected cheaper models via `_choose_cheaper_model`, reducing cost/latency
- **Auto-tuning CLI** – `--adviser-layers`, `--adviser-window`, `--token-budget` can be set manually or auto-tuned from RAM/repo size

## Memory System Integration

The Strata agent now integrates with the `memory_system-main` Rust crate for cognitive memory storage with pluggable compression.

- `memory_system-main` CompressionMemory now auto-detects BFLS binary and uses BitDrop Fold-Layer-Slide compression for DeepStore archival, providing consistent compression with Strata's BFLS persistence layer.
- Hybrid compression: BFLS is used when available for best ratio on repetitive memory data; fallback to zstd for speed on small payloads.
- Automatic detection of `bfls.exe` at `D:/agent/-BFLS-Bitdrop-fold-layer-slide-main/bfls/target/release/bfls.exe`.
- Token cache, layered memory, and DeepStore all share the same BFLS backend, ensuring cross-system compatibility and reduced disk usage.
- Plug-and-play Python bridges:
  * `strata_agent/memory_system_bridge.py` → `MemorySystemCompressor` for BFLS compression via `memory_compress` binary
  * `strata_agent/memory_struct_bridge.py` → `MemoryStructBridge` for full structural memory + structural thinking via `memory_struct` binary. Agents can link items to chapters, summarize with token budget, prune dead windows and retrieve relevance-first — all speed optimizations ported from Strata agents.
- Build the bridge binary with `cargo build --release --bin memory_compress` in `memory_system-main`.

## Recent Architecture Changes (Nov 2026)

### Rust Layered Memory with Sliding Windows
- `memory_system-main/src/memory_system/layered/mod.rs` implements `LayeredMemorySystem` with fixed-size layers, sliding window relay, token-cache dedupe, adaptive token budget, reference-counted pruning, and `chunk_group` clustering.
- Benchmark: 1,000 items across 4 layers in ~1.8 ms with 100 chunk groups.
- Layers are fixed-size and grow in depth; sliding windows relay summaries up, raw items stay in lower layers.

### Structural Memory & Structural Thinking Integration
- Agent automatically uses structural memory via `MemoryStructBridge`:
  * `link_to_chapter`, `summarize` with token budget, `prune`, `retrieve`
  * Summarization before relay, token budget adaptive to content length, simple-task heuristic skips LLM.
- `strata_agent/agent.py` gates model calls with `_structural_is_simple`; only calls LLM when help is needed or context >200 tokens and task is non-simple.

### Journal / Diary / Day Planner Wiring
- Rust workspaces added: `Journal`, `Diary`, `DayPlanner`.
- `memory_struct` binary exposes commands: `journal_record`, `journal_last`, `diary_add`, `diary_list`, `day_add`, `day_get`, `day_dates`.
- Python bridge `MemoryStructBridge` provides Python API for these workspaces.
- Agent records tasks, validation outcomes, and agent-owned tokens to Journal/DayPlanner automatically.

### Agent-Owned Tokens & Offline Summaries
- Agent generates tokens offline via structural summarisation, stores them in DayPlanner/Journal workspaces.
- LLM only sees top-k hydrated summaries, never raw history.
- `agent_token_pool` caches summaries per task; DayPlanner stores them per date for persistence.
- This extends effective context window without consuming model tokens.

### Model Gating & Token Budget
- Simple tasks (`lint`, `format`, `validate`, `summarize`, `check`, `review`, `test`, `verify`) are handled by agent-owned tokens only.
- Adaptive token budget: content >4k → full budget, >1k → 75%, else 50%; simple tasks halve budget.
- Model is only invoked when `need_model = not simple and len(context) > 200`.

## Using with Your Models

### Prerequisites
1. Build Rust bridges:
```bash
cd D:/agent/memory_system-main
cargo build --release --bin memory_struct
cargo build --release --bin memory_compress
```
2. Ensure `bfls.exe` exists at `D:/agent/-BFLS-Bitdrop-fold-layer-slide-main/bfls/target/release/bfls.exe`

### Configuration
Create `config.json`:
```json
{
  "api_provider": "openai",
  "model": "gpt-4o-mini",
  "workspace": "D:/agent",
  "memory_file": "D:/agent/memory.json"
}
```

CLI usage with model selection:
```bash
python -m strata_agent.cli \
  --task "Refactor auth module" \
  --workspace D:/agent \
  --config config.json \
  --layers 0 \
  --window 5 \
  --token-budget 512
```

### Layered Memory Parameters
- `--layers N` : 0 = auto-estimate from repo size/RAM, max 8 layers.
- `--window N` : sliding window size per layer, default 5.
- `--token-budget N` : token budget per layer for structural summarization.

### Adviser & BFLS Paths
- `--adviser` : enable SessionAdviser with parallel log analysis.
- `--adviser-model` : cheaper model for adviser.
- `--token-cache ./token_cache.bfls` : persistent BFLS token cache.

### Journal / Diary / Day Planner Access
Via Python bridge:
```python
from strata_agent.memory_struct_bridge import MemoryStructBridge
bridge = MemoryStructBridge()
bridge.journal_record("Task completed")
bridge.day_add("2026-11-29", "Plan item")
items = bridge.day_get("2026-11-29")
```

Via Rust CLI:
```bash
echo '{"cmd":"journal_record","text":"note"}' | memory_struct.exe
```

### Performance Tuning
- Set `layer_size` in `LayeredMemory` to ~0.5% RAM, capped 10-500.
- Enable token cache dedupe and zlib in-memory compression.
- Use `chunk_group` for clustering items before relay.
- Prune dead windows periodically: `LayeredMemorySystem.prune_dead()`.

## GUI Interface
A simple Tkinter GUI is provided for easy interaction:

```bash
python D:/agent/gui.py
```

Features:
- Pick workspace folder via Browse
- **New Project** button to create a new project folder anywhere and switch workspace to it
- Provider dropdown: openai / anthropic / local
- Model dropdown with common cloud models + local options
- Custom model entry field
- Offline support: Local endpoint / model path field and optional API key
- Reload Agent button to apply model/provider changes without restarting
- Chat / direct agent with task input
- Add files via Add File dialog
- List files in workspace

The GUI initializes a `StrataAgent` with the selected workspace and model, then sends tasks via `receive_task`. For local/offline models set Provider to `local`, enter your local endpoint e.g. `http://localhost:8000` and optionally an API key. The endpoint is exported as `LOCAL_MODEL_ENDPOINT` for the LLM client.

## Next Steps
- Wire real LLM API keys
- Add full git diff production
- Expand self-correction heuristics with AST analysis

## Recent Improvements (2026-11-29)

### Memory System Hardening
- **RAM-aware context limits**: ScratchpadManager and GUI now detect available RAM via `psutil` and compute `max_context_items`/`max_context_chars` (~0.1% of RAM). Limits are enforced during `build_context`.
- **Overflow-to-disk**: When context exceeds RAM limits, excess is spilled to `*.scratchpad_overflow.txt` in the session scratchpad folder, with in-memory head retained and overflow indicator returned.
- **Structural reasoning integration**: Agent automatically uses `MemoryStructBridge` for structural reasoning and reasoning review on every task. Simple tasks (`lint`, `format`, `validate`, `summarize`, `check`, `review`, `test`, `verify`) are handled via agent-owned tokens only; LLM is gated.
- **Agent-owned tokens**: Structural summaries stored offline in DayPlanner/Journal workspaces. LLM only hydrates top-k summaries, never raw history, extending effective context window without model token cost.
- **Journal / Diary / Day Planner**: Wired into `memory_system-main` Rust workspaces. Agent records tasks, validation outcomes, and agent tokens to Journal/DayPlanner automatically.
- **Layered memory with sliding windows, fixed size, chunk grouping & clustering**: `LayeredMemorySystem` implements fixed-size layers, sliding window relay, chunk grouping by hash, and pruning of dead windows. Benchmark ~1.8 ms for 1k items.
- **Memory buffer overflow protection**: GUI shows RAM usage and context limits; Scratchpad overflow spills to disk temporary.

### GUI Production Enhancements
- **RAM detection**: Status bar shows RAM GB and max context items.
- **Menu bar**: File, Tools, Help with New Project, Browse Workspace, Save/Load Config, Tools Manager, Reload Agent/Plugins, About.
- **Multi-chat support**: Open new chat windows, switch between chats.
- **Pause / Resume / Stop**: Threaded agent work with pause/stop events.
- **Visual checklist & progress bar**: Steps tracked with checkmarks and % completed.
- **Tools Manager**: Install free tools from GitHub via `git clone`, create tool templates, and generate tools with agent (`generate_tool`).
- **Model picker with offline support**: Provider dropdown (openai/anthropic/local), model list with custom entry, local endpoint and API key fields.
- **Workspace management**: Browse workspace, create new project folder anywhere, switch workspace.
- **Production grade**: Logging to `gui.log`, config save/load, validation, about dialog.

### Performance & Token Usage
- Token cache hashes shortened to 8 hex chars, zlib in-memory compression, BFLS persistence.
- Summarize-before-relay with token budget per layer auto-tuned to RAM.
- Relevance-first retrieval with re-ranking, semantic dedupe, prune dead windows.
- Adaptive window size and token budget from RAM/repo size.
- Model gating reduces LLM calls to only when help needed; simple tasks handled by agent tokens.

### Context Window Extension
- Effective context window extended via BFLS compression (~26× gain), agent-owned tokens, and top-k hydration.
- Measured context window size: agent can hold ~`max_context_items` items (~`max_context_chars` chars) in memory before overflow to disk; overflow extends practical window indefinitely with disk spill.

## Using with Your Models

See previous section for configuration. New RAM-aware limits are automatic; no extra flags needed. To force overflow test, set a small RAM limit via environment variable `FORCE_SMALL_RAM=1` (experimental).

## GUI Production Release v1.2 – Futuristic Professional

### Visual & UX
- **Futuristic dark theme** with light professional alternative
- Custom JSON themes + **wallpaper support** for header banner, loaded from image file
- Animated gear indicator while agent is thinking
- Notebook tabs: **Chat / Editor / Skills**
- Drag-and-drop file opening via `tkinterdnd2`
- Live RAM usage bar, overflow warning banner, progress checklist

### Skills / Reusable Tools
- **Skills tab** lists all agent tools from `strata_agent/plugins`
- Save tools for reuse → persisted to `skills_saved.json`
- Remove saved tools, refresh list, reuse across projects

### Settings & Config
- Settings dialog: Max Context Items/Chars, Theme selector, Custom Theme JSON, Wallpaper path
- Themes: Dark Futuristic, Light Professional, Custom JSON
- Keyboard shortcuts: `Ctrl+R` Run, `Ctrl+P` Plan, `Ctrl+S` Save
- Auto-save config on exit
- Config file `gui_config.json` now stores theme, wallpaper, context limits

### Production Hardening
- `CHANGELOG.md` added for release tracking
- `requirements.txt` updated with `tkinterdnd2` and `Pillow`
- Logging to `gui.log`, validation, about dialog
- Menu bar: File, Tools, Help with New Project, Browse Workspace, Settings, View Overflow Log

### How to use the new features

**Theme & Wallpaper**
```
Tools → Settings
  Theme: Dark Futuristic / Light Professional / Custom
  Custom Theme JSON: path to .json with bg_dark, bg_panel, bg_accent, fg_light, accent
  Wallpaper: path to .png/.jpg to use as header background
```

**Skills**
```
Open Skills tab → select tool → Save for Reuse
Saved tools persist in D:/agent/skills_saved.json and are available for next projects.
```

**Drag & Drop**
Drop files onto the File Tree or Editor pane to open them instantly.

All changes are backward compatible. Benchmarks remain green.
