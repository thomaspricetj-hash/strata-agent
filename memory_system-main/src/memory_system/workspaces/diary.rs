use crate::core::MemoryItem;

/// Session-level personal notes.
#[derive(Debug)]
pub struct Diary {
    notes: Vec<MemoryItem>,
}

impl Diary {
    pub fn new() -> Self {
        Self { notes: Vec::new() }
    }

    pub fn add(&mut self, item: MemoryItem) {
        self.notes.push(item);
    }

    pub fn list(&self) -> &[MemoryItem] {
        &self.notes
    }
}
