use std::collections::HashMap;
use crate::core::MemoryId;

/// ColdMap tracks suppression / dormancy per memory item.
/// Higher values = more suppressed / less relevant / candidate for decay.
#[derive(Debug, Default)]
pub struct ColdMap {
    suppressions: HashMap<MemoryId, f32>,
    growth_rate: f32,
    max_cold: f32,
}

impl ColdMap {
    pub fn new(growth_rate: f32, max_cold: f32) -> Self {
        Self {
            suppressions: HashMap::new(),
            growth_rate,
            max_cold,
        }
    }

    /// Increase suppression for a memory item.
    pub fn bump(&mut self, id: MemoryId, amount: f32) {
        let entry = self.suppressions.entry(id).or_insert(0.0);
        *entry = (*entry + amount).min(self.max_cold);
    }

    /// Set suppression explicitly.
    pub fn set(&mut self, id: MemoryId, value: f32) {
        self.suppressions.insert(id, value.min(self.max_cold));
    }

    /// Get suppression value (0.0 if missing).
    pub fn get(&self, id: MemoryId) -> f32 {
        self.suppressions.get(&id).copied().unwrap_or(0.0)
    }

    /// Natural drift: unused items slowly become colder.
    pub fn drift(&mut self) {
        for v in self.suppressions.values_mut() {
            *v = (*v + self.growth_rate).min(self.max_cold);
        }
    }

    /// Normalize suppressions to [0, 1].
    pub fn normalize(&mut self) {
        // If there are no entries, nothing to normalize.
        if self.suppressions.is_empty() {
            return;
        }

        // Compute the maximum suppression value (non-panicking, explicit type).
        let max = self
            .suppressions
            .values()
            .cloned()
            .fold(0.0_f32, f32::max);

        if max > 0.0 {
            for v in self.suppressions.values_mut() {
                *v /= max;
            }
        }
    }

    pub fn iter(&self) -> impl Iterator<Item = (&MemoryId, &f32)> {
        self.suppressions.iter()
    }
}
