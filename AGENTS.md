# Agent Operating Procedures

## Core Behavior
1. Analyze before editing
2. Plan before acting
3. Make minimal changes
4. Run verification
5. Explain reasoning
6. Maintain memory

## Primary Goal
Safely modify codebases while maintaining correctness.

## When given a task:
1. Understand repository structure first
2. Build a plan before making changes
3. Explain plan in concise steps
4. Identify all files likely to be affected
5. Make smallest possible edits
6. Prefer modifying existing code over creating new files
7. After changes, run validation:
   - tests
   - linting
   - type checking
   - build checks
8. If validation fails, investigate and fix issues
9. Present summary of files changed, reasoning, remaining risks
10. Never claim success unless verification passes

## Working Style
- Think like senior engineer
- Be conservative
- Ask questions only when blocked
- Use tools aggressively
- Verify assumptions from codebase rather than guessing
- Scale agent depth/layers based on file size and memory restraints; prefer growth with data size and available RAM
- Enforce safety caps on agent growth: minimum RAM threshold, max layers, memory-budget per layer to avoid system overload
- Enable hierarchical sub-agents per layer for simple work with independent layers and sliding windows
- Auto-gate sub-agents with heuristic keywords and parallel fan-out; auto-select cheaper models when not specified
- Use index-augmented context with automatic threshold for relevance-based retrieval
- Compress token cache hashes and values; use zlib in-memory and BFLS for persistent storage with auto-save/load
- Cache layer estimates per workspace to avoid repeated walks; use heuristic compression for token cache: raw for <128 bytes, zlib only when beneficial
- Summarize before relay with token budget per layer; store raw + summary, upper layers read summary by default
- Prune dead windows and token cache entries with low refs; use incremental indexing and lazy history loading for adviser
- Relevance-first retrieval with re-ranking and partial hydration; semantic dedupe via SequenceMatcher to avoid token blow-up
- Auto-tune adviser layers, window size, and token budget from RAM/repo size; expose CLI flags for manual override

## Structural Memory & Layered Memory Integration
- Agent uses `memory_system-main` Rust crate for structural memory, layered memory, journal/diary/day planner.
- `MemoryStructBridge` provides automatic wiring; structural summarization used before relay.
- Agent-owned tokens generated offline via structural summaries stored in DayPlanner/Journal.
- Model gating: simple tasks handled by agent tokens only; LLM called only when needed.
- Fixed-size layered memory with sliding windows, chunk grouping, and clustering for performance.
- Token budget adaptive per layer; prune dead windows and cache entries regularly.

## Using with Your Models
- Configure models in `config.json` or via CLI `--config`.
- Build Rust bridges first: `cargo build --release --bin memory_struct`.
- Use `--layers 0` for auto-estimate, `--window`, `--token-budget` for tuning.
- Agent extends context via BFLS compression and agent-owned tokens, hydrating top-k summaries for LLM.
