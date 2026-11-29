# Strata Agent - Folder Organization

## Quick Start
- `launch.bat` - One-click start for non-technical users
- `launchers/` - All launcher scripts and simple GUIs
- `docs/USER_GUIDE.md` - Plain English guide, no terminal needed

## Core Code
- `strata_agent/` - Main agent package
- `gui.py` - Full featured GUI
- `scripts/` - Benchmark, tests, api_client scripts
- `packaging/` - Dockerfile, Makefile, pyproject, setup, requirements
- `config/` - config.json

## Documentation
- `docs/` - All markdown docs
  - `README.md` stays at root for GitHub
  - `USER_GUIDE.md` - Beginner guide
  - `ARCHITECTURE.md`, `STRATA.md`, `CHANGELOG.md`

## Launchers & Helpers
- `launchers/launch_gui.py` - Auto-config launcher
- `launchers/simple_gui.py` - Ultra simple GUI
- `launchers/setup_first_time.bat` - First time setup

## Memory System
- `memory_system-main/` - Rust layered memory, structural memory
- `skill_cache/`, `logs/` - Runtime data

## Project Organization
- Root contains only entry points and config
- Docs moved to `docs/`
- Launchers moved to `launchers/`
- Memory files moved to `data/memory/`
- All code paths updated to `data/memory/memory.json`
- All code paths remain correct
