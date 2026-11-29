use std::collections::HashMap;
use std::time::SystemTime;

use crate::core::{MemoryId, MemoryItem};
use crate::activation::ActivationOverlay;
use crate::optimization::{DecayEngine, ReuseEngine};

#[derive(Debug)]
pub struct LongTermMemory {
    items: HashMap<MemoryId, MemoryItem>,
    next_id: u64,
}

impl LongTermMemory {
    pub fn new() -> Self {
        Self {
            items: HashMap::new(),
            next_id: 1,
        }
    }

    fn alloc_id(&mut self) -> MemoryId {
        let id = MemoryId(self.next_id);
        self.next_id += 1;
        id
    }

    /// NEW: Required by tests and by API consistency.
    pub fn insert(&mut self, item: MemoryItem) {
        self.items.insert(item.meta.id, item);
    }

    pub fn add_from_stm(&mut self, mut item: MemoryItem) -> MemoryId {
        let id = self.alloc_id();
        item.meta.id = id;
        item.meta.strength = item.meta.strength.max(1.0);
        item.meta.last_accessed = SystemTime::now();
        self.items.insert(id, item);
        id
    }

    pub fn add_text(&mut self, text: String) -> MemoryId {
        let id = self.alloc_id();
        let item = MemoryItem::new_text(id, text);
        self.items.insert(id, item);
        id
    }

    pub fn get(&self, id: MemoryId) -> Option<&MemoryItem> {
        self.items.get(&id)
    }

    pub fn get_mut(&mut self, id: MemoryId) -> Option<&mut MemoryItem> {
        self.items.get_mut(&id)
    }

    pub fn remove(&mut self, id: MemoryId) -> Option<MemoryItem> {
        self.items.remove(&id)
    }

    pub fn on_access(
        &mut self,
        id: MemoryId,
        overlay: &mut ActivationOverlay,
        reuse: &ReuseEngine,
    ) {
        if let Some(item) = self.items.get_mut(&id) {
            item.meta.last_accessed = SystemTime::now();
            overlay.on_access(id);
            reuse.reinforce(item, overlay);
        }
    }

    pub fn apply_decay(
        &mut self,
        overlay: &ActivationOverlay,
        decay: &DecayEngine,
    ) {
        for item in self.items.values_mut() {
            decay.apply_decay(item, overlay, false);
        }
    }

    pub fn iter(&self) -> impl Iterator<Item = (&MemoryId, &MemoryItem)> {
        self.items.iter()
    }
}

