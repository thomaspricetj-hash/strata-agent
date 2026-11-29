use crate::core::MemoryItem;

/// Chronological reasoning log.
#[derive(Debug)]
pub struct Journal {
    entries: Vec<MemoryItem>,
}

impl Journal {
    pub fn new() -> Self {
        Self { entries: Vec::new() }
    }

    pub fn record(&mut self, item: MemoryItem) {
        self.entries.push(item);
    }

    pub fn entries(&self) -> &[MemoryItem] {
        &self.entries
    }

    pub fn last(&self) -> Option<&MemoryItem> {
        self.entries.last()
    }
}
