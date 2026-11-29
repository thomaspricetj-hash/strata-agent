pub mod core;
pub mod activation;
pub mod optimization;
pub mod structure;
pub mod workspaces;
pub mod thinking;
pub mod api;
pub mod runtime;
pub mod prelude;
pub mod memory_system;
pub use memory_system::*;

use parking_lot::RwLock;

use core::{
    ShortTermMemory,
    LongTermMemory,
    DeepStoreMemory,
    IndexMemory,
    LedgerMemory,
    GraphMemory,
    CompressionMemory,
};
use activation::ActivationOverlay;
use optimization::{DecayEngine, ReuseEngine, Glossary};
use workspaces::{Scratchpad, Journal, Diary, SummaryWorkspace, SkimmingWorkspace, DayPlanner};
use thinking::ThinkingEngine;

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

/// Central memory system wiring all subsystems together.
#[derive(Debug)]
pub struct MemorySystem {
    pub short_term: RwLock<ShortTermMemory>,
    pub long_term: RwLock<LongTermMemory>,
    pub deep_store: RwLock<DeepStoreMemory>,
    pub index: RwLock<IndexMemory>,
    pub ledger: RwLock<LedgerMemory>,
    pub graph: RwLock<GraphMemory>,
    pub compression: CompressionMemory,
    pub activation_overlay: RwLock<ActivationOverlay>,
    pub decay_engine: DecayEngine,
    pub reuse_engine: ReuseEngine,
    pub glossary: RwLock<Glossary>,
    pub scratchpad: RwLock<Scratchpad>,
    pub journal: RwLock<Journal>,
    pub diary: RwLock<Diary>,
    pub summary_ws: RwLock<SummaryWorkspace>,
    pub skimming_ws: RwLock<SkimmingWorkspace>,
    pub day_planner: RwLock<DayPlanner>,
    pub thinking_engine: RwLock<ThinkingEngine>,
}

impl MemorySystem {
    pub fn new() -> Self {
        let compression = CompressionMemory::new();

        Self {
            short_term: RwLock::new(ShortTermMemory::new()),
            long_term: RwLock::new(LongTermMemory::new()),
            deep_store: RwLock::new(DeepStoreMemory::new()),
            index: RwLock::new(IndexMemory::new()),
            ledger: RwLock::new(LedgerMemory::new()),
            graph: RwLock::new(GraphMemory::new()),
            compression,
            activation_overlay: RwLock::new(ActivationOverlay::new()),
            decay_engine: DecayEngine::new(),
            reuse_engine: ReuseEngine::new(),
            glossary: RwLock::new(Glossary::new()),
            scratchpad: RwLock::new(Scratchpad::new()),
            journal: RwLock::new(Journal::new()),
            diary: RwLock::new(Diary::new()),
            summary_ws: RwLock::new(SummaryWorkspace::new()),
            skimming_ws: RwLock::new(SkimmingWorkspace::new()),
            day_planner: RwLock::new(DayPlanner::new()),
            thinking_engine: RwLock::new(ThinkingEngine::new()),
        }
    }
}

/// Trait for external agents that want to use the memory system.
pub trait MemoryAwareAgent {
    fn think(&self, mem: &MemorySystem, ctx: &AgentContext) -> thinking::Decision;
}

