//! Top-level memory_system module
//!
//! Exposes subsystems and the public MemorySystem API used by submodules.

pub mod core;
pub mod activation;
pub mod optimization;
pub mod structure;
pub mod workspaces;
pub mod thinking;
pub mod simple_agent;
pub mod layered;
pub use simple_agent::SimpleAgent;

/// The project contains a nested `src/` directory inside `memory_system/`.
/// Expose it as a module and re-export the inner modules so existing
/// `use crate::memory_system::api` style imports continue to work.
pub mod src;

pub use core::*;
pub use activation::*;
pub use optimization::*;
pub use structure::*;
pub use workspaces::*;
pub use thinking::*;

// Re-export the nested modules and their contents for convenience.
pub use src::api;
pub use src::runtime;
pub use src::prelude;

pub use src::api::*;
pub use src::runtime::*;
// NOTE: removed `pub use src::prelude::*;` to avoid an unused-import warning.
// If you need the wildcard re-export, re-add it and ensure at least one symbol
// from the prelude is referenced in this module.

use parking_lot::RwLock;

/// Context passed from the outer agent/runtime into the memory system.
#[derive(Debug, Clone)]
pub struct AgentContext {
    pub input_text: String,
}

impl AgentContext {
    pub fn new(input_text: String) -> Self {
        Self { input_text }
    }
}

/// Trait for external agents that want to use the memory system.
pub trait MemoryAwareAgent {
    fn think(&self, mem: &MemorySystem, ctx: &AgentContext) -> thinking::Decision;
}

/// Central memory system wiring all subsystems together.
///
/// This is `pub` so submodules can import it as `crate::memory_system::MemorySystem`.
#[derive(Debug)]
pub struct MemorySystem {
    pub short_term: RwLock<core::ShortTermMemory>,
    pub long_term: RwLock<core::LongTermMemory>,
    pub deep_store: RwLock<core::DeepStoreMemory>,
    pub index: RwLock<core::IndexMemory>,
    pub ledger: RwLock<core::LedgerMemory>,
    pub graph: RwLock<core::GraphMemory>,
    pub compression: core::CompressionMemory,
    pub structural_memory: RwLock<core::structural_memory::StructuralMemory>,
    pub activation_overlay: RwLock<activation::ActivationOverlay>,
    pub decay_engine: optimization::DecayEngine,
    pub reuse_engine: optimization::ReuseEngine,
    pub glossary: RwLock<optimization::Glossary>,
    pub scratchpad: RwLock<workspaces::Scratchpad>,
    pub journal: RwLock<workspaces::Journal>,
    pub diary: RwLock<workspaces::Diary>,
    pub summary_ws: RwLock<workspaces::SummaryWorkspace>,
    pub skimming_ws: RwLock<workspaces::SkimmingWorkspace>,
    pub day_planner: RwLock<workspaces::DayPlanner>,
    pub thinking_engine: RwLock<thinking::ThinkingEngine>,
}

impl MemorySystem {
    /// Construct a new, default MemorySystem with all subsystems initialized.
    pub fn new() -> Self {
        Self {
            short_term: RwLock::new(core::ShortTermMemory::new()),
            long_term: RwLock::new(core::LongTermMemory::new()),
            deep_store: RwLock::new(core::DeepStoreMemory::new()),
            index: RwLock::new(core::IndexMemory::new()),
            ledger: RwLock::new(core::LedgerMemory::new()),
            graph: RwLock::new(core::GraphMemory::new()),
            compression: core::CompressionMemory::new(),
            structural_memory: RwLock::new(core::structural_memory::StructuralMemory::new(512)),
            activation_overlay: RwLock::new(activation::ActivationOverlay::new()),
            decay_engine: optimization::DecayEngine::new(),
            reuse_engine: optimization::ReuseEngine::new(),
            glossary: RwLock::new(optimization::Glossary::new()),
            scratchpad: RwLock::new(workspaces::Scratchpad::new()),
            journal: RwLock::new(workspaces::Journal::new()),
            diary: RwLock::new(workspaces::Diary::new()),
            summary_ws: RwLock::new(workspaces::SummaryWorkspace::new()),
            skimming_ws: RwLock::new(workspaces::SkimmingWorkspace::new()),
            day_planner: RwLock::new(workspaces::DayPlanner::new()),
            thinking_engine: RwLock::new(thinking::ThinkingEngine::new()),
        }
    }
}


