// src/memory_system/src/api.rs
//! Small helper API functions that operate on the MemorySystem.

use crate::memory_system::core::{MemoryItem, MemoryId, ShortTermMemory};
use crate::memory_system::MemorySystem;

/// Add a text memory item to ShortTermMemory and return its id.
///
/// This function:
/// - acquires a write lock on STM,
/// - computes a next id from the current count,
/// - inserts the new MemoryItem via the public `insert` method.
pub fn add_stm_text(mem: &MemorySystem, text: String) -> MemoryId {
    // Acquire write guard
    let mut guard = mem.short_term.write();
    // Obtain a mutable reference to the underlying ShortTermMemory
    let stm: &mut ShortTermMemory = &mut *guard;

    // Compute next id from current number of items (safe and deterministic).
    let next = (stm.iter().count() as u64).saturating_add(1);
    let id = MemoryId(next);

    let item = MemoryItem::new_text(id, text);
    stm.insert(item);

    id
}

/// Get a clone of a memory item from STM by id.
/// Returns None if not found.
pub fn get_stm_item(mem: &MemorySystem, id: MemoryId) -> Option<MemoryItem> {
    let guard = mem.short_term.read();
    let stm: &ShortTermMemory = &*guard;
    stm.get(id).cloned()
}
