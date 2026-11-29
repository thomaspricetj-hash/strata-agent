use crate::core::{MemoryId, MemoryItem};
use crate::activation::ActivationOverlay;

/// Structured evaluation of memory relevance.
#[derive(Debug, Clone)]
pub struct ReviewState {
    pub ranked: Vec<(MemoryId, f32)>, // id + net activation
    pub top_items: Vec<MemoryItem>,
}

impl ReviewState {
    pub fn new() -> Self {
        Self {
            ranked: Vec::new(),
            top_items: Vec::new(),
        }
    }

    pub fn from_overlay(
        overlay: &ActivationOverlay,
        fetch: impl Fn(MemoryId) -> Option<MemoryItem>,
        limit: usize,
    ) -> Self {
        let mut ranked = overlay
            .ranked()
            .into_iter()
            .map(|snap| (snap.id, snap.net))
            .collect::<Vec<_>>();

        ranked.sort_by(|a, b| b.1.partial_cmp(&a.1).unwrap());

        let mut top_items = Vec::new();
        for (id, _) in ranked.iter().take(limit) {
            if let Some(item) = fetch(*id) {
                top_items.push(item);
            }
        }

        Self { ranked, top_items }
    }
}
