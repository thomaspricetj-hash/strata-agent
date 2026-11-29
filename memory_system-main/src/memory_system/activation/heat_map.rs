use std::collections::HashMap;
use crate::core::MemoryId;

/// HeatMap tracks activation strength per memory item.
/// Higher values = more relevant / recently used / strongly routed.
#[derive(Debug, Default)]
pub struct HeatMap {
    activations: HashMap<MemoryId, f32>,
    decay_rate: f32,
    max_heat: f32,
}

impl HeatMap {
    pub fn new(decay_rate: f32, max_heat: f32) -> Self {
        Self {
            activations: HashMap::new(),
            decay_rate,
            max_heat,
        }
    }

    /// Increase activation for a memory item.
    pub fn bump(&mut self, id: MemoryId, amount: f32) {
        let entry = self.activations.entry(id).or_insert(0.0);
        *entry = (*entry + amount).min(self.max_heat);
    }

    /// Set activation explicitly.
    pub fn set(&mut self, id: MemoryId, value: f32) {
        self.activations.insert(id, value.min(self.max_heat));
    }

    /// Get activation value (0.0 if missing).
    pub fn get(&self, id: MemoryId) -> f32 {
        self.activations.get(&id).copied().unwrap_or(0.0)
    }

    /// Apply decay to all activations.
    pub fn decay(&mut self) {
        self.activations.retain(|_, v| {
            *v *= 1.0 - self.decay_rate;
            *v > 0.001
        });
    }

    /// Normalize activations to [0, 1].
    pub fn normalize(&mut self) {
        if self.activations.is_empty() {
            return;
        }

        // Compute the maximum activation value.
        let max = self.activations.values().cloned().fold(0.0_f32, f32::max);

        if max > 0.0 {
            for v in self.activations.values_mut() {
                *v /= max;
            }
        }
    }

    pub fn iter(&self) -> impl Iterator<Item = (&MemoryId, &f32)> {
        self.activations.iter()
    }
}
