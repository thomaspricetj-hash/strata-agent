use crate::core::MemoryItem;

/// Temporary working memory for active reasoning.
#[derive(Debug)]
pub struct Scratchpad {
    pub items: Vec<MemoryItem>,
}

impl Scratchpad {
    pub fn new() -> Self {
        Self { items: Vec::new() }
    }

    pub fn push(&mut self, item: MemoryItem) {
        self.items.push(item);
    }

    pub fn clear(&mut self) {
        self.items.clear();
    }

    pub fn list(&self) -> &[MemoryItem] {
        &self.items
    }
}
