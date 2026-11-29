// src/memory_system/src/mod.rs
//! Compatibility shim for the nested `src/` folder.
//! This file exposes the small set of modules that live under
//! `memory_system/src/` (api, runtime, prelude) and re-exports the
//! core types from the parent `memory_system::core` module so code
//! that expects `memory_system::ShortTermMemory` etc continues to work.

pub mod api;
pub mod runtime;
pub mod prelude;

// Re-export core types from the parent module so callers that import
// through the nested `src` module still find the expected symbols.
pub use super::core::{
    ShortTermMemory,
    LongTermMemory,
    DeepStoreMemory,
    IndexMemory,
    LedgerMemory,
    GraphMemory,
    CompressionMemory,
};

// Optionally re-export other commonly used subsystems if needed:
// pub use super::activation::*;
// pub use super::optimization::*;
// pub use super::workspaces::*;
// pub use super::thinking::*;
