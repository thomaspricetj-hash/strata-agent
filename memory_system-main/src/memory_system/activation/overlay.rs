use std::collections::HashMap;

use crate::core::MemoryId;
use super::{HeatMap, ColdMap};

/// Combined view of heat + cold for contrast-based reasoning.
#[derive(Debug)]
pub struct ActivationOverlay {
    pub heat: HeatMap,
    pub cold: ColdMap,
}

#[derive(Debug, Clone)]
pub struct ActivationSnapshot {
    pub id: MemoryId,
    pub heat: f32,
    pub cold: f32,
    pub net: f32, // heat - cold
}

impl ActivationOverlay {
    pub fn new() -> Self {
        Self {
            heat: HeatMap::new(0.05, 10.0),
            cold: ColdMap::new(0.02, 10.0),
        }
    }

    /// Update activation based on usage.
    pub fn on_access(&mut self, id: MemoryId) {
        self.heat.bump(id, 1.0);
        // Access reduces cold slightly.
        let current_cold = self.cold.get(id);
        if current_cold > 0.0 {
            self.cold.set(id, (current_cold - 0.5).max(0.0));
        }
    }

    /// Mark an item as suppressed / low priority.
    pub fn suppress(&mut self, id: MemoryId) {
        self.cold.bump(id, 1.0);
    }

    /// Run decay/drift for both maps.
    pub fn tick(&mut self) {
        self.heat.decay();
        self.cold.drift();
    }

    /// Build a snapshot of all known activations.
    pub fn snapshot(&self) -> Vec<ActivationSnapshot> {
        let mut map: HashMap<MemoryId, (f32, f32)> = HashMap::new();

        for (id, h) in self.heat.iter() {
            map.entry(*id).or_insert((0.0, 0.0)).0 = *h;
        }
        for (id, c) in self.cold.iter() {
            map.entry(*id).or_insert((0.0, 0.0)).1 = *c;
        }

        map.into_iter()
            .map(|(id, (h, c))| ActivationSnapshot {
                id,
                heat: h,
                cold: c,
                net: h - c,
            })
            .collect()
    }

    /// Return items sorted by net activation (heat - cold), descending.
    pub fn ranked(&self) -> Vec<ActivationSnapshot> {
        let mut snaps = self.snapshot();
        snaps.sort_by(|a, b| b.net.partial_cmp(&a.net).unwrap_or(std::cmp::Ordering::Equal));
        snaps
    }

    /// Convenience: get net activation for a single item.
    pub fn net_for(&self, id: MemoryId) -> f32 {
        let h = self.heat.get(id);
        let c = self.cold.get(id);
        h - c
    }
}
