// src/memory_system/optimization/decay.rs
//! Decay engine for memory items.

use std::time::{SystemTime, Duration};

use crate::memory_system::core::MemoryItem;
use crate::memory_system::activation::ActivationOverlay;

/// DecayEngine reduces memory strength over time.
#[derive(Debug)]
pub struct DecayEngine {
    last_run: SystemTime,
    /// decay rate per second (fractional strength lost per second)
    rate_per_second: f32,
}

impl DecayEngine {
    /// Create a new DecayEngine with a sensible default rate.
    pub fn new() -> Self {
        Self {
            last_run: SystemTime::now(),
            rate_per_second: 0.0001, // default: ~0.36% per hour
        }
    }

    /// Apply decay to a single MemoryItem based on elapsed time.
    /// Returns true if the item was changed.
    pub fn apply_decay_to_item(&self, item: &mut MemoryItem, elapsed: Duration) -> bool {
        let secs = elapsed.as_secs_f32();
        if secs <= 0.0 {
            return false;
        }

        // Compute multiplicative decay factor: new_strength = old * (1 - rate * secs)
        let decay_fraction = (self.rate_per_second * secs).min(1.0);
        let old = item.meta.strength;
        let new_strength = (old * (1.0 - decay_fraction)).max(0.0);
        if (new_strength - old).abs() > f32::EPSILON {
            item.meta.strength = new_strength;
            true
        } else {
            false
        }
    }

    /// Compatibility method used by other modules.
    /// Signature kept to match existing call sites:
    /// `decay.apply_decay(item, overlay, is_stm)`
    pub fn apply_decay(
        &self,
        item: &mut MemoryItem,
        _overlay: &ActivationOverlay,
        _is_stm: bool,
    ) {
        let now = SystemTime::now();
        let elapsed = now
            .duration_since(item.meta.last_accessed)
            .unwrap_or_else(|_| Duration::from_secs(0));

        let changed = self.apply_decay_to_item(item, elapsed);
        if changed {
            item.meta.last_accessed = now;
        }
    }

    /// Convenience: compute elapsed since last_run and update last_run.
    pub fn tick(&mut self) -> Duration {
        let now = SystemTime::now();
        let elapsed = now.duration_since(self.last_run).unwrap_or_else(|_| Duration::from_secs(0));
        self.last_run = now;
        elapsed
    }
}


