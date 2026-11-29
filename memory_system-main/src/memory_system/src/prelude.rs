//! SyntheticMind Memory System — Prelude
//!
//! Re-export commonly used structs, traits, and modules so external
//! AI agents can import everything with:
//!
//!     use memory_system::prelude::*;
//!

// Core
pub use crate::memory_system::core::{
    MemoryId,
    MemoryMeta,
    MemoryPayload,
    MemoryItem,
    ShortTermMemory,
    LongTermMemory,
    DeepStoreMemory,
    IndexMemory,
    LedgerMemory,
    GraphMemory,
    CompressionMemory,
};

// Activation
pub use crate::memory_system::activation::{
    HeatMap,
    ColdMap,
    ActivationOverlay,
};

// Workspaces
pub use crate::memory_system::workspaces::{
    Scratchpad,
    Journal,
    Diary,
    SummaryWorkspace,
    SkimmingWorkspace,
    DayPlanner,
};

// Optimization
pub use crate::memory_system::optimization::{
    ReuseEngine,
    DecayEngine,
    Glossary,
};

// Structure
pub use crate::memory_system::structure::{
    Chapter,
    Page,
    Bulletin,
    TableOfContents,
};

// Thinking
pub use crate::memory_system::thinking::{
    ThinkingEngine,
    ThinkingWeights,
    ReviewState,
    Decision,
};

// System-level types
pub use crate::memory_system::{
    MemorySystem,
    AgentContext,
    MemoryAwareAgent,
};

