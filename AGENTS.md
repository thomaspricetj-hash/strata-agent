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
