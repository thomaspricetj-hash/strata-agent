// src/memory_system/simple_agent.rs

use crate::memory_system::{MemoryAwareAgent, MemorySystem, AgentContext};
use crate::memory_system::thinking::Decision;

/// SimpleAgent:
/// A minimal agent implementation used for testing, integration,
/// and baseline reasoning inside the SyntheticMind memory system.
///
/// It does not perform real reasoning — it simply returns a neutral
/// Decision with zero confidence and no selected memory.
#[derive(Debug, Default)]
pub struct SimpleAgent;

impl MemoryAwareAgent for SimpleAgent {
    fn think(&self, _mem: &MemorySystem, _ctx: &AgentContext) -> Decision {
        Decision {
            selected: None,
            confidence: 0.0,
            rationale: "noop".into(),
        }
    }
}
