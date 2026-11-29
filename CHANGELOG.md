# Changelog

## 2026-11-29 - Production Release v1.2
### Added
- Futuristic dark theme with light professional alternative and custom JSON themes
- Wallpaper support for header banner with image drag-and-drop
- Drag-and-drop file opening via tkinterdnd2
- Skills tab with reusable tools management persisted to `skills_saved.json`
- RAM-aware context limits with overflow-to-disk for ScratchpadManager
- Live RAM usage bar and overflow warning
- Animated gear indicator while agent is thinking
- Settings dialog for theme, wallpaper, context limits
- Keyboard shortcuts: Ctrl+R Run, Ctrl+P Plan, Ctrl+S Save
- Auto-save config on exit
- Multi-chat windows, pause/resume/stop with progress checklist
- Tools Manager with GitHub install and agent-generated tools
- View Overflow Log and Export Chat

### Improved
- Structural memory & reasoning auto-wired, model gating for simple tasks
- Agent-owned tokens stored in DayPlanner/Journal
- Benchmark suite passes, Rust memory_system tests green

### 2026-11-29 - Skills Production Grade
- Upgraded skills_plugin.py to full production implementations for all 10 skill categories
- Skills auto-route with keyword detection in StrataAgent
- Updated README with 2026-11-29 Production Upgrade Summary

## 2026-11-29 - Orchestrator & Production Extensions
### Added
- MultiAgentOrchestrator integrated into StrataAgent.receive_task for automatic task decomposition and parallel sub-agent execution
- production_extensions.py with ToolFactory, TelemetryMetrics, SecurityCompliance, RAGIndex, SelfImprovement, HealthChecker
- 7 new production skills: create_tool_factory, telemetry_report, security_compliance_scan, multi_agent_orchestrate, rag_index_search, self_improve, health_check_agent
- Skill count increased to 38, all production grade with no stubs
- Automatic orchestration heuristic for complex tasks
- README updated with orchestrator integration and final hardening notes

### Improved
- Agent auto-uses skills via SkillIndex with sliding window lookup
- Orchestrator sits on top of layered agent for horizontal fan-out
