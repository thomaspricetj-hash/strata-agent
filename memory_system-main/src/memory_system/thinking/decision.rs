use crate::core::MemoryItem;

/// Final cognitive decision output.
#[derive(Debug, Clone)]
pub struct Decision {
    pub selected: Option<MemoryItem>,
    pub confidence: f32,
    pub rationale: String,
}

impl Decision {
    pub fn new(selected: Option<MemoryItem>, confidence: f32, rationale: String) -> Self {
        Self {
            selected,
            confidence,
            rationale,
        }
    }

    /// NEW: canonical no‑op decision constructor
    pub fn noop() -> Self {
        Self {
            selected: None,
            confidence: 0.0,
            rationale: "noop".into(),
        }
    }
}
