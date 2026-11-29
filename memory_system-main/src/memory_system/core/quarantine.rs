use std::collections::HashMap;
use crate::core::{MemoryId, MemoryItem};

/// Quarantine: stores memory items that failed validation or repair.
/// These items are isolated from STM/LTM/DeepStore to prevent corruption spread.
#[derive(Debug)]
pub struct Quarantine {
    items: HashMap<MemoryId, MemoryItem>,
}

impl Quarantine {
    pub fn new() -> Self {
        Self {
            items: HashMap::new(),
        }
    }

    /// Add an item to quarantine.
    pub fn add(&mut self, item: MemoryItem) {
        self.items.insert(item.meta.id, item);
    }

    /// Check if an item is quarantined.
    pub fn contains(&self, id: MemoryId) -> bool {
        self.items.contains_key(&id)
    }

    /// Retrieve a quarantined item.
    pub fn get(&self, id: MemoryId) -> Option<&MemoryItem> {
        self.items.get(&id)
    }

    /// Retrieve a mutable quarantined item.
    pub fn get_mut(&mut self, id: MemoryId) -> Option<&mut MemoryItem> {
        self.items.get_mut(&id)
    }

    /// Remove an item from quarantine.
    pub fn remove(&mut self, id: MemoryId) -> Option<MemoryItem> {
        self.items.remove(&id)
    }

    /// List all quarantined item IDs.
    pub fn list_ids(&self) -> Vec<MemoryId> {
        self.items.keys().cloned().collect()
    }

    /// List all quarantined items.
    pub fn list_items(&self) -> Vec<&MemoryItem> {
        self.items.values().collect()
    }

    /// Count quarantined items.
    pub fn len(&self) -> usize {
        self.items.len()
    }

    pub fn is_empty(&self) -> bool {
        self.items.is_empty()
    }
}
