# Documentation for agent.py

Module: D:\agent\strata_agent\agent.py

## Classes and Functions

### ASTAnalyzer

No docstring

### AgentConfig

AgentConfig(workspace: pathlib.Path, api_provider: str = 'claude', model: str = 'claude-3-5-sonnet', memory_file: pathlib.Path = WindowsPath('memory.json'))

### CodeEditor

No docstring

### EthicalMemoryAdapter

Adapter to integrate ethics scoring with Memory.

### EthicsPolicy

Static ethical policy with weighted rules.

### EthicsScorer

Score decisions with reward/punishment weighting.

### FileTools

No docstring

### GitTools

No docstring

### LLMClient

No docstring

### LayeredMemory

No docstring

### Memory

No docstring

### Path

PurePath subclass that can make system calls.

Path represents a filesystem path but unlike PurePath, also offers
methods to do system calls on path objects. Depending on your system,
instantiating a Path will return either a PosixPath or a WindowsPath
object. You can also instantiate a PosixPath or WindowsPath directly,
but cannot instantiate a WindowsPath on a POSIX system or vice versa.

### Planner

No docstring

### PluginManager

No docstring

### ProjectMap

Maps project structure into modules, dependencies and planning groups.
Used to gather thoughts and group planning by impact.

### RepoAnalyzer

No docstring

### ScratchpadManager

Multi-layered fixed-size scratchpad with cross-connect sliding windows.
Extends effective context window by growing in depth and reusing tokens.

### SearchTools

No docstring

### SelfCorrector

No docstring

### StrataAgent

No docstring

### TerminalTools

No docstring

### TestRunner

No docstring

### setup_logger

No docstring
