use std::collections::HashMap;

use crate::core::{MemoryId, MemoryItem};

/// Simple in-memory index; can be swapped for Tantivy later.
#[derive(Debug, Clone)]
pub struct IndexMemory {
    by_term: HashMap<String, Vec<MemoryId>>,
}

impl IndexMemory {
    pub fn new() -> Self {
        Self {
            by_term: HashMap::new(),
        }
    }

    /// Index a MemoryItem by text tokens and tags.
    pub fn index_item(&mut self, item: &MemoryItem) {
        if let crate::core::MemoryPayload::Text(ref text) = item.payload {
            for token in text.split_whitespace() {
                let key = token.to_lowercase();
                self.by_term.entry(key).or_default().push(item.meta.id);
            }
        }

        for tag in &item.meta.tags {
            let key = tag.to_lowercase();
            self.by_term.entry(key).or_default().push(item.meta.id);
        }
    }

    /// Search for memory IDs associated with a term.
    pub fn search(&self, term: &str) -> Vec<MemoryId> {
        let key = term.to_lowercase();
        self.by_term.get(&key).cloned().unwrap_or_default()
    }

    /// NEW: Clear the entire index (engineer‑grade API).
    pub fn clear(&mut self) {
        self.by_term.clear();
    }
}
