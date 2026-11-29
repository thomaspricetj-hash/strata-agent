use crate::core::MemoryItem;

/// Workspace for auto-generated summaries.
#[derive(Debug)]
pub struct SummaryWorkspace {
    summaries: Vec<MemoryItem>,
}

impl SummaryWorkspace {
    pub fn new() -> Self {
        Self { summaries: Vec::new() }
    }

    pub fn add_summary(&mut self, item: MemoryItem) {
        self.summaries.push(item);
    }

    pub fn list(&self) -> &[MemoryItem] {
        &self.summaries
    }

    pub fn latest(&self) -> Option<&MemoryItem> {
        self.summaries.last()
    }
}
