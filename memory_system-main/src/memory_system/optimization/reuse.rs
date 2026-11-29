use crate::core::{MemoryId, MemoryItem};
use crate::activation::ActivationOverlay;

/// ReuseEngine strengthens memory based on repetition + activation.
/// - High heat = strong reinforcement
/// - High cold = weak reinforcement
/// - Net activation = heat - cold
#[derive(Debug)]
pub struct ReuseEngine {
    pub base_reinforce: f32,
    pub max_strength: f32,
}

impl ReuseEngine {
    pub fn new() -> Self {
        Self {
            base_reinforce: 0.10,
            max_strength: 10.0,
        }
    }

    /// Compute reinforcement factor based on activation overlay.
    fn compute_reinforce_factor(&self, overlay: &ActivationOverlay, id: MemoryId) -> f32 {
        let heat = overlay.heat.get(id);
        let cold = overlay.cold.get(id);
        let net = heat - cold;

        // net > 0 → stronger reinforcement
        // net < 0 → weaker reinforcement
        if net >= 0.0 {
            self.base_reinforce * (1.0 + net.min(5.0)) // up to 6x reinforcement
        } else {
            self.base_reinforce * (1.0 - (-net).min(0.9)) // down to 10% reinforcement
        }
    }

    /// Apply reinforcement to a memory item.
    pub fn reinforce(&self, item: &mut MemoryItem, overlay: &ActivationOverlay) {
        let factor = self.compute_reinforce_factor(overlay, item.meta.id);

        item.meta.strength += factor;
        if item.meta.strength > self.max_strength {
            item.meta.strength = self.max_strength;
        }
    }
}
