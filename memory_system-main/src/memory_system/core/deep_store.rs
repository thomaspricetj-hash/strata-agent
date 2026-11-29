// src/memory_system/core/deep_store.rs

use std::collections::HashMap;

use crate::core::{MemoryId, MemoryItem};
use crate::core::compression::CompressionMemory;
use serde_json;

/// DeepStoreMemory: compressed archive of low-activity items.
#[derive(Debug)]
pub struct DeepStoreMemory {
    items: HashMap<MemoryId, Vec<u8>>,
}

impl DeepStoreMemory {
    pub fn new() -> Self {
        Self {
            items: HashMap::new(),
        }
    }

    /// Archive a MemoryItem by serializing and compressing it.
    /// Relies on MemoryItem implementing serde::Serialize.
    pub fn archive(
        &mut self,
        item: MemoryItem,
        compressor: &CompressionMemory,
    ) {
        let id = item.meta.id;
        let bytes = serde_json::to_vec(&item).unwrap_or_default();
        let compressed = compressor.compress(bytes);
        self.items.insert(id, compressed);
    }

    /// NEW: Required by tests — explicit save API.
    pub fn save(
        &mut self,
        id: MemoryId,
        item: &MemoryItem,
        compressor: &CompressionMemory,
    ) -> anyhow::Result<()> {
        let raw = serde_json::to_vec(item)?;
        let compressed = compressor.compress(raw);
        self.items.insert(id, compressed);
        Ok(())
    }

    /// Restore a MemoryItem by decompressing and deserializing it.
    /// Returns None if the id is missing or deserialization fails.
    pub fn restore(
        &self,
        id: MemoryId,
        compressor: &CompressionMemory,
    ) -> Option<MemoryItem> {
        let data = self.items.get(&id)?;
        let decompressed = compressor.decompress(data.clone()).ok()?;
        serde_json::from_slice(&decompressed).ok()
    }

    /// NEW: Required by tests — explicit restore API with Result.
    pub fn restore_result(
        &self,
        id: MemoryId,
        compressor: &CompressionMemory,
    ) -> anyhow::Result<MemoryItem> {
        let data = self.items.get(&id)
            .ok_or_else(|| anyhow::anyhow!("DeepStore: ID {:?} not found", id))?;
        let decompressed = compressor.decompress(data.clone())?;
        let item: MemoryItem = serde_json::from_slice(&decompressed)?;
        Ok(item)
    }

    /// Remove archived bytes for an id and return them.
    pub fn remove(&mut self, id: MemoryId) -> Option<Vec<u8>> {
        self.items.remove(&id)
    }

    /// Public accessor to check whether an id exists in deep store.
    pub fn contains(&self, id: MemoryId) -> bool {
        self.items.contains_key(&id)
    }

    /// Iterate over stored ids (returns an owned Vec to avoid exposing internals).
    pub fn ids(&self) -> Vec<MemoryId> {
        self.items.keys().cloned().collect()
    }
}
