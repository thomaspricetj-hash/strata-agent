// Minimal runtime helpers for the memory system.

use crate::memory_system::{MemorySystem, AgentContext, MemoryAwareAgent};
use crate::memory_system::thinking::Decision;

/// Build a default MemorySystem instance.
pub fn build_memory_system() -> MemorySystem {
    MemorySystem::new()
}

/// Run a single agent step against the memory system.
/// Returns the agent's Decision produced by the ThinkingEngine.
pub fn run_agent_once<A: MemoryAwareAgent>(
    agent: &A,
    mem: &MemorySystem,
    input: &str,
) -> Decision {
    let ctx = AgentContext::new(input.to_string());
    agent.think(mem, &ctx)
}
