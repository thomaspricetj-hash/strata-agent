use std::collections::{VecDeque, HashMap};
use crate::MemorySystem;
use crate::core::MemoryId;

/// Fixed-size layered memory system with sliding window relay and per-layer structural thinking.
pub struct LayeredMemorySystem {
    pub layers: Vec<MemorySystem>,
    pub window_size: usize,
    pub token_budget: usize,
    windows: Vec<VecDeque<MemoryId>>,
    token_cache: HashMap<String, String>,
    dead_window_refs: HashMap<MemoryId, usize>,
}

impl LayeredMemorySystem {
    pub fn new(num_layers: usize, window_size: usize, token_budget: usize) -> Self {
        let layers = (0..num_layers).map(|_| MemorySystem::new()).collect();
        let windows = (0..num_layers.saturating_sub(1)).map(|_| VecDeque::with_capacity(window_size)).collect();
        Self {
            layers,
            window_size,
            token_budget,
            windows,
            token_cache: HashMap::new(),
            dead_window_refs: HashMap::new(),
        }
    }

    /// Relay a message up one layer with summarise-before-relay and token budget.
    pub fn relay_up(&mut self, layer_idx: usize, item_id: MemoryId, content: &str) -> Option<String> {
        if layer_idx + 1 >= self.layers.len() {
            return None;
        }
        // Token cache dedupe: reuse summary if content already seen
        let content_hash = format!("{}", content.len());
        if let Some(cached) = self.token_cache.get(&content_hash) {
            // Update ref count
            *self.dead_window_refs.entry(item_id).or_insert(0) += 1;
            return Some(cached.clone());
        }
        let layer = &mut self.layers[layer_idx];
        let mut sm = layer.structural_memory.write();
        // Adaptive token budget based on content length
        let adaptive_budget = if content.len() > 4000 {
            self.token_budget
        } else if content.len() > 1000 {
            self.token_budget * 3 / 4
        } else {
            self.token_budget / 2
        };
        sm.set_token_budget(adaptive_budget);
        let summary = sm.summarize_and_budget(item_id, content);
        // Simple cheap/simple heuristic
        let is_simple = content.to_lowercase().contains("lint") || content.to_lowercase().contains("format");
        if is_simple {
            sm.set_token_budget(self.token_budget / 2);
        }
        // Store in token cache for reuse
        self.token_cache.insert(content_hash, summary.clone());
        // Track refs for pruning
        *self.dead_window_refs.entry(item_id).or_insert(0) += 1;
        // Store in sliding window
        if layer_idx < self.windows.len() {
            let w = &mut self.windows[layer_idx];
            if w.len() >= self.window_size {
                if let Some(old) = w.pop_front() {
                    // decrement ref
                    if let Some(cnt) = self.dead_window_refs.get_mut(&old) {
                        *cnt = cnt.saturating_sub(1);
                    }
                }
            }
            w.push_back(item_id);
        }
        Some(summary)
    }

    /// Relay down: retrieve recent items from layer below.
    pub fn relay_down(&self, layer_idx: usize) -> Vec<MemoryId> {
        if layer_idx == 0 {
            return vec![];
        }
        let w = &self.windows[layer_idx - 1];
        w.iter().copied().collect()
    }

    /// Chunk/group items by simple hash clustering for performance.
    pub fn chunk_group(&self, _layer_idx: usize, items: &[MemoryId]) -> Vec<Vec<MemoryId>> {
        let mut groups: std::collections::HashMap<u8, Vec<MemoryId>> = std::collections::HashMap::new();
        for &id in items {
            let key = (id.0 % 256) as u8;
            groups.entry(key).or_default().push(id);
        }
        groups.into_values().collect()
    }

    pub fn num_layers(&self) -> usize {
        self.layers.len()
    }

    /// Prune dead window entries with zero refs and clean token cache.
    pub fn prune_dead(&mut self) {
        // Remove items with zero refs from tracking
        self.dead_window_refs.retain(|_, cnt| *cnt > 0);
        // Optional: cap token cache size to avoid blow-up
        if self.token_cache.len() > 10000 {
            let excess = self.token_cache.len() - 10000;
            for _ in 0..excess {
                if let Some(key) = self.token_cache.keys().next().cloned() {
                    self.token_cache.remove(&key);
                }
            }
        }
    }
}
