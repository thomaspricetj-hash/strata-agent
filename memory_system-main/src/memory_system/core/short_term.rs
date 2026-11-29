use std::collections::HashMap;
use crate::core::{MemoryId, MemoryItem};

/// Short-term memory store (simple HashMap-backed).
/// Public API intentionally minimal and ergonomic for other modules.
#[derive(Debug, Default)]
pub struct ShortTermMemory {
    items: HashMap<MemoryId, MemoryItem>,
}

impl ShortTermMemory {
    /// Create a new empty STM.
    pub fn new() -> Self {
        Self {
            items: HashMap::new(),
        }
    }

    /// Insert or replace an item.
    pub fn insert(&mut self, item: MemoryItem) {
        self.items.insert(item.meta.id, item);
    }

    /// Get an immutable reference to an item.
    pub fn get(&self, id: MemoryId) -> Option<&MemoryItem> {
        self.items.get(&id)
    }

    /// Get a mutable reference to an item.
    pub fn get_mut(&mut self, id: MemoryId) -> Option<&mut MemoryItem> {
        self.items.get_mut(&id)
    }

    /// Remove an item.
    pub fn remove(&mut self, id: MemoryId) -> Option<MemoryItem> {
        self.items.remove(&id)
    }

    /// Return the number of items.
    pub fn len(&self) -> usize {
        self.items.len()
    }

    /// Is empty.
    pub fn is_empty(&self) -> bool {
        self.items.is_empty()
    }

    /// Iterate immutably over items.
    pub fn iter(&self) -> impl Iterator<Item = (&MemoryId, &MemoryItem)> {
        self.items.iter()
    }

    /// Iterate mutably over items.
    pub fn iter_mut(&mut self) -> impl Iterator<Item = (&MemoryId, &mut MemoryItem)> {
        self.items.iter_mut()
    }
}
