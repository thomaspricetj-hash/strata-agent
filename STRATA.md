# Agent Instructions

## Architecture
- Next.js App Router
- TypeScript
- PostgreSQL
- Prisma

## Coding Standards
- No any types
- Functional React components
- Tailwind only

## Commands
pnpm test
pnpm lint
pnpm build

## Rules
- Do not create duplicate API routes.
- Reuse existing UI components.
- Prefer server actions.

## Workflow
Read STRATA.md
↓
Analyze repository
↓
Create plan
↓
Edit files
↓
Run tests
↓
Fix failures
↓
Report results

## Strata Agent Usage with Models

### Model Selection
- Set `api_provider` and `model` in `config.json` or via CLI flags.
- Supports OpenAI, Anthropic, local models via compatible API.
- Auto-cheap model selection for sub-agents and adviser.

### Structural Memory & Layered Memory
- Agent uses `memory_system-main` Rust crate for structural memory, layered memory with sliding windows, journal/diary/day planner.
- Automatic wiring in `strata_agent/agent.py` via `MemoryStructBridge`.
- Model gating skips LLM for simple tasks; agent-owned tokens generated offline.

### Running with Models
```bash
python -m strata_agent.cli --task "Add feature" --workspace . --config config.json --layers 0 --window 5
```

### Token Budget & Context Extension
- Adaptive token budget per layer.
- Agent-owned tokens stored in DayPlanner/Journal, top-k hydrated for LLM.
- Effective context window extended ~26× via BFLS compression + agent tokens.

### Recent Changes
- Rust layered memory with fixed-size layers, sliding windows, chunk grouping.
- Journal/Diary/DayPlanner wired and used automatically.
- Agent-owned tokens, model gating, offline summaries.
