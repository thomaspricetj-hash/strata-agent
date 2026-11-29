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
