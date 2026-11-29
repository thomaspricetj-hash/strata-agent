//! Core memory subsystem for the SyntheticMind Memory System.

use serde::{Deserialize, Serialize};
use serde_json;
use std::time::{Duration, SystemTime, UNIX_EPOCH};

pub mod short_term;
pub mod long_term;
pub mod deep_store;
pub mod index;
pub mod ledger;
pub mod graph;
pub mod compression;
pub mod repair;
pub mod quarantine;
pub mod persistence;
pub mod structural_memory;

pub use short_term::ShortTermMemory;
pub use long_term::LongTermMemory;
pub use deep_store::DeepStoreMemory;
pub use index::IndexMemory;
pub use ledger::{LedgerMemory, LedgerEntry, TruthState};
pub use graph::{GraphMemory, GraphNode, GraphEdge};
pub use compression::CompressionMemory;
pub use repair::{RepairEngine, RepairReport};
pub use quarantine::Quarantine;

// NOTE: attributes are NOT allowed inside a `use { ... }` list.
// Move cfg-gated re-exports outside the grouped `pub use`.
pub use persistence::{
    PersistenceAdapter,
    DiskAdapter,
    AdapterFactory,
    AdapterKind,
};

#[cfg(feature = "persistence")]
pub use persistence::S3Adapter;

/// Helper module to (de)serialize `SystemTime` as seconds since UNIX_EPOCH.
mod serde_system_time {
    use super::*;
    use serde::{Deserializer, Serializer};

    pub fn serialize<S>(time: &SystemTime, serializer: S) -> Result<S::Ok, S::Error>
    where
        S: Serializer,
    {
        let dur = time
            .duration_since(UNIX_EPOCH)
            .map_err(serde::ser::Error::custom)?;
        serializer.serialize_u64(dur.as_secs())
    }

    pub fn deserialize<'de, D>(deserializer: D) -> Result<SystemTime, D::Error>
    where
        D: Deserializer<'de>,
    {
        let secs = u64::deserialize(deserializer)?;
        Ok(UNIX_EPOCH + Duration::from_secs(secs))
    }
}

/// Unique ID for memory items.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Hash, Serialize, Deserialize)]
pub struct MemoryId(pub u64);

/// Metadata shared across all memory layers.
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct MemoryMeta {
    pub id: MemoryId,
    #[serde(with = "serde_system_time")]
    pub created_at: SystemTime,
    #[serde(with = "serde_system_time")]
    pub last_accessed: SystemTime,
    pub strength: f32,
    pub tags: Vec<String>,
}

/// Payload for memory items.
#[derive(Debug, Clone, Serialize, Deserialize, PartialEq)]
pub enum MemoryPayload {
    Text(String),
    Bytes(Vec<u8>),
    Json(serde_json::Value),
}

/// Full memory item.
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct MemoryItem {
    pub meta: MemoryMeta,
    pub payload: MemoryPayload,
}

impl MemoryItem {
    pub fn new_text(id: MemoryId, text: String) -> Self {
        let now = SystemTime::now();
        Self {
            meta: MemoryMeta {
                id,
                created_at: now,
                last_accessed: now,
                strength: 1.0,
                tags: Vec::new(),
            },
            payload: MemoryPayload::Text(text),
        }
    }

    pub fn touch(&mut self) {
        self.meta.last_accessed = SystemTime::now();
        self.meta.strength += 0.1;
    }
}

