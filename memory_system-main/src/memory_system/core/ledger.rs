use std::collections::HashMap;

use crate::core::MemoryId;

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum TruthState {
    Unknown,
    True,
    False,
    Deprecated,
}

#[derive(Debug, Clone)]
pub struct LedgerEntry {
    pub id: MemoryId,
    pub state: TruthState,
    pub source: Option<String>,
    pub notes: Option<String>,
}

#[derive(Debug)]
pub struct LedgerMemory {
    entries: HashMap<MemoryId, LedgerEntry>,
}

impl LedgerMemory {
    pub fn new() -> Self {
        Self {
            entries: HashMap::new(),
        }
    }

    pub fn set_state(
        &mut self,
        id: MemoryId,
        state: TruthState,
        source: Option<String>,
        notes: Option<String>,
    ) {
        let entry = LedgerEntry { id, state, source, notes };
        self.entries.insert(id, entry);
    }

    /// NEW: update only the truth state
    pub fn update_state(&mut self, id: MemoryId, state: TruthState) {
        if let Some(entry) = self.entries.get_mut(&id) {
            entry.state = state;
        }
    }

    /// NEW: update notes
    pub fn set_notes(&mut self, id: MemoryId, notes: String) {
        if let Some(entry) = self.entries.get_mut(&id) {
            entry.notes = Some(notes);
        }
    }

    /// NEW: update source
    pub fn set_source(&mut self, id: MemoryId, source: String) {
        if let Some(entry) = self.entries.get_mut(&id) {
            entry.source = Some(source);
        }
    }

    pub fn get(&self, id: MemoryId) -> Option<&LedgerEntry> {
        self.entries.get(&id)
    }

    pub fn is_true(&self, id: MemoryId) -> bool {
        matches!(self.entries.get(&id).map(|e| e.state), Some(TruthState::True))
    }

    /// NEW: remove an entry
    pub fn remove(&mut self, id: MemoryId) -> Option<LedgerEntry> {
        self.entries.remove(&id)
    }

    /// NEW: iterate over all ledger entries
    pub fn iter(&self) -> impl Iterator<Item = (&MemoryId, &LedgerEntry)> {
        self.entries.iter()
    }
}
