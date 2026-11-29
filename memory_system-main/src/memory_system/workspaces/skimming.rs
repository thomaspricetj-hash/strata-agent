use crate::core::{MemoryItem, MemoryId};

/// Lightweight extraction workspace for fast scanning.
#[derive(Debug)]
pub struct SkimmingWorkspace {
    pub extracted: Vec<(MemoryId, MemoryItem)>,
}

impl SkimmingWorkspace {
    pub fn new() -> Self {
        Self { extracted: Vec::new() }
    }

    pub fn add(&mut self, id: MemoryId, item: MemoryItem) {
        self.extracted.push((id, item));
    }

    pub fn list(&self) -> &[(MemoryId, MemoryItem)] {
        &self.extracted
    }

    pub fn clear(&mut self) {
        self.extracted.clear();
    }
}
