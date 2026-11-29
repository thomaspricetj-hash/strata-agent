use crate::core::MemoryId;

/// Raw cognitive signals extracted from agent input.
#[derive(Debug, Clone)]
pub struct ThinkingState {
    pub keywords: Vec<String>,
    pub related_ids: Vec<MemoryId>,
    pub urgency: f32,
    pub sentiment: f32,
}

impl ThinkingState {
    pub fn new() -> Self {
        Self {
            keywords: Vec::new(),
            related_ids: Vec::new(),
            urgency: 0.0,
            sentiment: 0.0,
        }
    }
}
